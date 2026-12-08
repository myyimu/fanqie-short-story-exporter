package com.myyimu.fanqiestory;

import android.content.Context;
import android.net.Uri;

import androidx.annotation.NonNull;
import androidx.core.content.FileProvider;
import androidx.work.Constraints;
import androidx.work.Data;
import androidx.work.ExistingWorkPolicy;
import androidx.work.NetworkType;
import androidx.work.OneTimeWorkRequest;
import androidx.work.Operation;
import androidx.work.WorkManager;
import androidx.work.Worker;
import androidx.work.WorkerParameters;

import com.chaquo.python.PyObject;
import com.chaquo.python.Python;

import java.io.File;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.UUID;

public final class SharedStoryDownload extends Worker {
    static final String TAG = "shared-story-download";
    static final String ERROR = "error";
    static final String COMPLETED_AT = "completedAt";
    private static final String URL = "url";
    private static final Object DOWNLOAD_LOCK = new Object();

    public SharedStoryDownload(@NonNull Context context, @NonNull WorkerParameters parameters) {
        super(context, parameters);
    }

    static Operation enqueue(Context context, String url) {
        String key = UUID.nameUUIDFromBytes(url.getBytes(StandardCharsets.UTF_8)).toString();
        OneTimeWorkRequest request = new OneTimeWorkRequest.Builder(SharedStoryDownload.class)
            .addTag(TAG)
            .setConstraints(new Constraints.Builder()
                .setRequiredNetworkType(NetworkType.CONNECTED).build())
            .setInputData(new Data.Builder().putString(URL, url).build())
            .build();
        return WorkManager.getInstance(context).enqueueUniqueWork(
            TAG + "-" + key, ExistingWorkPolicy.KEEP, request);
    }

    @NonNull
    @Override
    public Result doWork() {
        synchronized (DOWNLOAD_LOCK) {
            if (isStopped()) return Result.retry();
            return saveSharedPage();
        }
    }

    private Result saveSharedPage() {
        File temporary = null;
        Context context = getApplicationContext();
        try {
            File folder = new File(context.getFilesDir(), "background-stories");
            if (!folder.isDirectory() && !folder.mkdirs()) throw new IOException();
            temporary = File.createTempFile("story-", ".tmp", context.getFilesDir());
            String url = getInputData().getString(URL);
            List<PyObject> response = Python.getInstance()
                .getModule("fanqie_short_story.android")
                .callAttr("prepare_android_background_export", url, temporary.getAbsolutePath())
                .asList();
            String messageOrName = response.get(1).toString();
            if (!"ok".equals(response.get(0).toString())) return failure(messageOrName);
            if (isStopped()) return Result.retry();

            File saved = new File(folder, messageOrName);
            if (!temporary.renameTo(saved)) throw new IOException();
            Uri uri = FileProvider.getUriForFile(context, context.getPackageName() + ".files", saved);
            if (!new DownloadHistory(context).add(uri, messageOrName, "txt")) {
                return failure("保存下载记录失败");
            }
            return Result.success(new Data.Builder().putLong(COMPLETED_AT, System.currentTimeMillis()).build());
        } catch (IOException | RuntimeException error) {
            return failure("后台下载失败，请重新分享");
        } finally {
            if (temporary != null) temporary.delete();
        }
    }

    private Result failure(String message) {
        return Result.failure(new Data.Builder().putString(ERROR, message)
            .putLong(COMPLETED_AT, System.currentTimeMillis()).build());
    }
}

package com.myyimu.fanqiestory;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.widget.Toast;

import androidx.work.Operation;

import com.chaquo.python.Python;
import com.google.common.util.concurrent.ListenableFuture;

public final class ShareDownloadActivity extends Activity {
    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        Intent intent = getIntent();
        if (!Intent.ACTION_SEND.equals(intent.getAction()) || !"text/plain".equals(intent.getType())) {
            finish();
            return;
        }
        try {
            CharSequence text = intent.getCharSequenceExtra(Intent.EXTRA_TEXT);
            String url = text == null || text.length() > 16384 ? "" : Python.getInstance()
                .getModule("fanqie_short_story.android")
                .callAttr("android_background_share_url", text.toString()).toString();
            if (url.isEmpty()) {
                finishWithMessage("请分享一条番茄短故事链接");
                return;
            }
            ListenableFuture<Operation.State.SUCCESS> result =
                SharedStoryDownload.enqueue(this, url).getResult();
            result.addListener(() -> {
                try {
                    result.get();
                    finishWithMessage("已加入后台下载");
                } catch (InterruptedException error) {
                    Thread.currentThread().interrupt();
                    finishWithMessage("加入下载失败");
                } catch (Exception error) {
                    finishWithMessage("加入下载失败");
                }
            }, this::runOnUiThread);
        } catch (RuntimeException error) {
            finishWithMessage("无法读取分享内容");
        }
    }

    private void finishWithMessage(String message) {
        if (isDestroyed() || isFinishing()) return;
        Toast.makeText(this, message, Toast.LENGTH_SHORT).show();
        finish();
    }
}

package com.myyimu.fanqiestory;

import android.content.Context;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.content.pm.Signature;
import android.os.Build;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.DigestInputStream;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.Arrays;
import java.util.HashSet;
import java.util.Locale;

final class AppUpdate {
    private static final String REPOSITORY = "myyimu/fanqie-short-story-exporter";
    private static final String RELEASES_API =
        "https://api.github.com/repos/" + REPOSITORY + "/releases?per_page=20";
    private static final String DOWNLOAD_ROOT = "https://github.com/" + REPOSITORY + "/releases/download/";
    private static final int MAX_RELEASE_BYTES = 2 * 1024 * 1024;
    private static final long MAX_APK_BYTES = 128L * 1024 * 1024;

    static final class Release {
        final String version;
        final URL url;
        final String sha256;
        final long size;

        Release(String version, URL url, String sha256, long size) {
            this.version = version;
            this.url = url;
            this.sha256 = sha256;
            this.size = size;
        }
    }

    static Release check(Context context) throws IOException {
        if (!Arrays.asList(Build.SUPPORTED_ABIS).contains("arm64-v8a")) {
            throw new IOException("正式安装包仅支持 ARM64 设备");
        }
        try {
            String installed = context.getPackageManager().getPackageInfo(context.getPackageName(), 0).versionName;
            if (!isVersion(installed)) throw new IOException("无法识别当前版本");
            HttpURLConnection connection = open(new URL(RELEASES_API));
            JSONArray releases;
            try {
                if (connection.getResponseCode() != 200) throw new IOException("无法读取 GitHub 发布信息");
                try (InputStream input = connection.getInputStream();
                     ByteArrayOutputStream response = new ByteArrayOutputStream()) {
                    copy(input, response, MAX_RELEASE_BYTES);
                    releases = new JSONArray(response.toString(StandardCharsets.UTF_8.name()));
                }
            } finally {
                connection.disconnect();
            }
            return selectRelease(releases, installed);
        } catch (PackageManager.NameNotFoundException | JSONException error) {
            throw new IOException("无法读取版本信息", error);
        }
    }

    static Release selectRelease(JSONArray releases, String installed) throws IOException, JSONException {
        Release latest = null;
        for (int index = 0; index < releases.length(); index++) {
            JSONObject release = releases.getJSONObject(index);
            String tag = release.optString("tag_name");
            if (release.optBoolean("draft") || release.optBoolean("prerelease") || !tag.startsWith("v")) continue;
            String version = tag.substring(1);
            if (!isVersion(version) || compare(version, installed) <= 0
                || (latest != null && compare(version, latest.version) <= 0)) continue;

            String name = "Fanqie-Short-Story-Exporter-Android-" + version + "-signed.apk";
            String expected = DOWNLOAD_ROOT + tag + "/" + name;
            JSONArray assets = release.getJSONArray("assets");
            for (int position = 0; position < assets.length(); position++) {
                JSONObject asset = assets.getJSONObject(position);
                long size = asset.optLong("size");
                String digest = asset.optString("digest");
                if (name.equals(asset.optString("name"))
                    && expected.equals(asset.optString("browser_download_url"))
                    && "uploaded".equals(asset.optString("state"))
                    && size > 0 && size <= MAX_APK_BYTES
                    && digest.matches("sha256:[0-9a-fA-F]{64}")) {
                    latest = new Release(version, new URL(expected), digest.substring(7), size);
                    break;
                }
            }
        }
        return latest;
    }

    static File download(Context context, Release release) throws IOException {
        File folder = new File(context.getCacheDir(), "app-update");
        if (!folder.isDirectory() && !folder.mkdirs()) throw new IOException("无法准备更新目录");
        File temporary = File.createTempFile("update-", ".apk", context.getCacheDir());
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            HttpURLConnection connection = openAsset(release.url);
            long bytes;
            try (DigestInputStream input = new DigestInputStream(connection.getInputStream(), digest);
                 FileOutputStream output = new FileOutputStream(temporary)) {
                bytes = copy(input, output, release.size);
            } finally {
                connection.disconnect();
            }
            StringBuilder hash = new StringBuilder(64);
            for (byte value : digest.digest()) hash.append(String.format(Locale.ROOT, "%02x", value & 255));
            if (bytes != release.size || !release.sha256.equalsIgnoreCase(hash.toString())) {
                throw new IOException("更新包校验失败");
            }
            verifyApk(context, temporary, release.version);
            File apk = new File(folder, "update.apk");
            if (!temporary.renameTo(apk)) throw new IOException("无法保存更新包");
            return apk;
        } catch (NoSuchAlgorithmException error) {
            throw new IOException("无法校验更新包", error);
        } finally {
            temporary.delete();
        }
    }

    @SuppressWarnings("deprecation")
    private static void verifyApk(Context context, File apk, String version) throws IOException {
        PackageManager pm = context.getPackageManager();
        int flags = Build.VERSION.SDK_INT >= 28
            ? PackageManager.GET_SIGNING_CERTIFICATES : PackageManager.GET_SIGNATURES;
        try {
            PackageInfo current = pm.getPackageInfo(context.getPackageName(), flags);
            PackageInfo candidate = pm.getPackageArchiveInfo(apk.getAbsolutePath(), flags);
            if (candidate == null || !current.packageName.equals(candidate.packageName)
                || !version.equals(candidate.versionName) || versionCode(candidate) <= versionCode(current)) {
                throw new IOException("更新包的应用或版本不匹配");
            }
            Signature[] installed = signers(current);
            Signature[] downloaded = signers(candidate);
            if (installed == null || installed.length == 0 || downloaded == null
                || !new HashSet<>(Arrays.asList(installed)).equals(new HashSet<>(Arrays.asList(downloaded)))) {
                throw new IOException("签名不同，请从正式发布页获取匹配版本");
            }
        } catch (PackageManager.NameNotFoundException error) {
            throw new IOException("无法验证当前应用签名", error);
        }
    }

    @SuppressWarnings("deprecation")
    private static long versionCode(PackageInfo info) {
        return Build.VERSION.SDK_INT >= 28 ? info.getLongVersionCode() : info.versionCode;
    }

    @SuppressWarnings("deprecation")
    private static Signature[] signers(PackageInfo info) {
        if (Build.VERSION.SDK_INT < 28) return info.signatures;
        return info.signingInfo == null ? null : info.signingInfo.getApkContentsSigners();
    }

    private static boolean isVersion(String version) {
        return version != null && version.matches("[0-9]{1,6}\\.[0-9]{1,6}\\.[0-9]{1,6}");
    }

    private static int compare(String first, String second) {
        String[] left = first.split("\\.");
        String[] right = second.split("\\.");
        for (int index = 0; index < 3; index++) {
            int comparison = Integer.compare(Integer.parseInt(left[index]), Integer.parseInt(right[index]));
            if (comparison != 0) return comparison;
        }
        return 0;
    }

    private static HttpURLConnection open(URL url) throws IOException {
        HttpURLConnection connection = (HttpURLConnection) url.openConnection();
        connection.setInstanceFollowRedirects(false);
        connection.setConnectTimeout(15000);
        connection.setReadTimeout(15000);
        connection.setRequestProperty("Accept", "application/vnd.github+json");
        return connection;
    }

    private static HttpURLConnection openAsset(URL url) throws IOException {
        for (int redirect = 0; redirect <= 4; redirect++) {
            String host = url.getHost();
            if (!"https".equals(url.getProtocol()) || url.getPort() != -1 || url.getUserInfo() != null
                || !("github.com".equals(host) || "release-assets.githubusercontent.com".equals(host)
                || "objects.githubusercontent.com".equals(host))) {
                throw new IOException("更新下载地址不受支持");
            }
            HttpURLConnection connection = open(url);
            connection.setRequestProperty("Accept", "application/octet-stream");
            boolean downloading = false;
            try {
                int status = connection.getResponseCode();
                if (status == 200) {
                    downloading = true;
                    return connection;
                }
                String location = connection.getHeaderField("Location");
                if (status < 300 || status > 399 || location == null) break;
                url = new URL(url, location);
            } finally {
                if (!downloading) connection.disconnect();
            }
        }
        throw new IOException("无法下载更新包");
    }

    private static long copy(InputStream input, java.io.OutputStream output, long limit) throws IOException {
        long total = 0;
        byte[] buffer = new byte[32 * 1024];
        int count;
        while ((count = input.read(buffer)) != -1) {
            total += count;
            if (total > limit) throw new IOException("下载超过大小限制");
            output.write(buffer, 0, count);
        }
        return total;
    }
}

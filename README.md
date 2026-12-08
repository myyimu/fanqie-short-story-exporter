# Fanqie Short Story Exporter

[![最新版本](https://img.shields.io/github/v/release/myyimu/fanqie-short-story-exporter?label=release)](https://github.com/myyimu/fanqie-short-story-exporter/releases/latest)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![MIT License](https://img.shields.io/badge/license-MIT-6C7C59)](LICENSE)

**番茄短篇下载器**：将你有权访问的番茄小说短故事分享页内容保存为 TXT、Markdown 或 EPUB。无需登录账号；粘贴链接、选择格式、点击下载。支持本机浏览器界面和命令行。

![Fanqie Short Story Exporter 项目封面](docs/images/cover.png)

## 快速开始

### Windows 0.4.4：下载免安装版

1. [下载 Windows ZIP](https://github.com/myyimu/fanqie-short-story-exporter/releases/download/v0.4.4/FanqieShortStoryExporter-0.4.4-Windows.zip) 并解压。
2. 双击 `FanqieShortStoryExporter.exe`。程序会自动在浏览器中打开本机界面，无需另装 Python。
3. 用完后点击界面右上角的「退出」。当前 EXE 未做代码签名，运行前请核对下载来源。

### Android 0.4.4：安装正式版 APK

1. 从 [Android 0.4.4 发布页](https://github.com/myyimu/fanqie-short-story-exporter/releases/tag/v0.4.4) 下载 `Fanqie-Short-Story-Exporter-Android-0.4.4-signed.apk`。
2. 在手机上打开 APK 安装。该安装包支持 Android 7.0 及更新版本的 64 位 ARM 手机。

正式版使用固定发布签名，可覆盖安装此前相同签名的版本。调试版使用不同签名，切换到正式版时需要先卸载调试版。模拟器的 `x86_64` 调试包仍可从 GitHub Actions 的 **Build Android APK** 构建产物下载。

Android 与桌面版共用同一份页面文件。打开应用后可粘贴分享文案，也可在其他应用中使用「分享」发送给番茄短故事导出器。选择 TXT、Markdown 或 EPUB 后点击「下载故事」，再用系统文件选择器指定保存位置；保存后可从结果卡片打开保存位置。多篇仍限 10 条链接。

源码中的 Android 版还支持两项操作：

- 在系统分享菜单中选「加入后台下载」，即可返回原应用继续阅读。导出器按原分享页可见范围保存 TXT，可在「下载记录」查看。
- 点应用顶部的「检查更新」，有新版本时可下载 GitHub 正式签名 APK，再通过系统安装器确认覆盖安装。

单篇导出上限 32 MiB，离线图片总量上限 16 MiB；站点正文响应超过 4 MiB 时会停止导出。

Android 0.4.3 起可在「下载记录」阅读已保存的 TXT、Markdown 和 EPUB，也可打开 ZIP 并选择其中的故事、EPUB 或导出报告阅读。EPUB 支持目录、上一章／下一章、内嵌图片和跨重启阅读位置。可添加之前保存的文件；所有格式仍可交给其他应用打开。ZIP 是多篇或多格式导出时生成的合集，不会在应用内自动解压。[阅读功能与限制](docs/android-reading-roadmap.md)。

### 从源码运行

需要 Python 3.10 或更新版本。点击仓库的 **Code → Download ZIP** 下载源码并解压，在项目目录打开终端，运行：

```bash
python -m pip install -e .
fanqie-short-story-ui
```

浏览器会自动打开本机页面。如果没有打开，请访问终端显示的地址。默认地址是 `http://127.0.0.1:8765`；端口被占用时可运行 `fanqie-short-story-ui --port 0`。界面只监听本机。

要自己制作 Windows EXE，可在 PowerShell 中运行 `.\packaging\build_windows.ps1`；详见 [打包说明](packaging/README.md)。

## 界面预览

![桌面界面示例：选择 TXT、Markdown 或 EPUB](docs/images/desktop.png)

### Android 界面

以下截图来自 320 × 640 Android 模拟器，展示的是测试文件。

| 导出故事 | 下载记录 |
| :---: | :---: |
| ![Android 导出故事页面](docs/images/android-export.png) | ![Android 下载记录页面](docs/images/android-library.png) |

| EPUB 阅读 | ZIP 内容 |
| :---: | :---: |
| ![Android EPUB 章节阅读页面](docs/images/android-epub-reader.png) | ![Android ZIP 文件内容页面](docs/images/android-zip-contents.png) |

## 使用教程

1. 粘贴短故事分享链接或整段分享文案：`/t/.../` 短链接和完整分享页链接都可以；可一次粘贴多篇，最多识别 10 条链接。
2. 选择 TXT、Markdown、EPUB 和正文图片处理方式。界面默认只选 TXT。
3. 点击「下载故事」。单篇单格式且无需附带独立图片文件时直接下载；多格式、多篇，或 Markdown 选择「下载图片」时生成 ZIP。部分作品失败时，ZIP 中会有 `export-report.txt`。

TXT 会标记图片位置；Markdown 可保留在线图片地址。EPUB 默认也标记图片位置，选择「下载图片」后会内嵌图片。浏览器界面每篇最多下载 12 张正文图片。下载完成后可点「再次下载」，结束使用时点右上角「退出」。

从源码运行时，可用「发现短篇」按题材选作品，在单独的浏览器窗口查看番茄原页。分享或复制的是作品页地址。要导出，请从番茄 App 分享短故事，再把分享链接或文案交给导出器。

## 命令行

安装完成后，在终端运行：

```bash
fanqie-short-story - -o downloads
```

程序会等待你粘贴分享链接并按回车。用 `-` 从标准输入读取链接，可避免链接出现在命令历史和进程参数中。默认同时生成 TXT 和 Markdown，保存到 `downloads` 目录。

```bash
# 只保存 TXT
fanqie-short-story - -o downloads -f txt

# 保存 Markdown，并下载正文图片
fanqie-short-story - -o downloads -f md --images download

# 保存 EPUB，并内嵌正文图片
fanqie-short-story - -o downloads -f epub --images download
```

图片选项为 `remote`（默认）、`download`（下载图片）和 `skip`（不保留图片）。已有同名文件时，命令行会停止；确认覆盖时可加 `--force`。完整参数可运行 `fanqie-short-story --help` 查看。

## 使用范围与注意事项

- 浏览器可顺序处理最多 10 条手动粘贴的 `changdunovel.com` 短故事链接；命令行每次处理一条。下载时将请求中的 `percent` 设为 `100`；仅导出站点实际返回的内容，不保证每条链接都是全文。
- 无需登录或提供账号密码，不读取浏览器 Cookie，也不提供自动发现作品功能。
- 程序不会主动记录分享链接，导出文件也不包含原链接。粘贴时输入框会显示完整链接，请勿在截图中公开个人或设备标识。

## 免责声明

本项目为非官方工具，仅供学习与技术研究。无需登录仍可能受到平台限制；请确认自己有权保存内容，遵守[番茄小说《用户协议》](https://fanqienovel.com/protocal/agreement)等适用协议与版权规定，勿未经授权传播。

## 开发与许可

```bash
python -m unittest discover -s tests -v
```

项目采用 [MIT 许可证](LICENSE)。网络接口由平台维护，字段或访问方式可能变化；遇到错误时工具会停止，不会自动重试。

# GFStory for Android（离线存档）

把 [gudzpoz/gfStory](https://github.com/gudzpoz/gfStory) 的网页模拟器封成安卓 APK：剧情、立绘、音频全部打进包里，装完不联网也能读。

- 版本：v1.0.0（versionName 1.0 / versionCode 1，minSdk 24 / targetSdk 34）
- 体积：1,998,657,638 字节（1.86 GiB）
- SHA256：`54b4c68b8fd9192c735980a5dfa27c4ffaa08028ab12cd931f64c19534cb0ed9`
- 下载：[Release v1.0.0](https://github.com/ShiangLune/GFStory-for-Android/releases/tag/v1.0.0)，APK 不放仓库，走网盘链接

内容：剧情 4580 小节 / 282 章（按 NGA《云玩家补剧情指北》重排，6 个主线↔活动分支点），玩法提示 161 条折叠到章尾；图片 2839 张、BGM 与音效 557 条全内置。前两组数字对应 `apk/web/chapters.json` 与 `apk/web/playorder.json`，素材数量按构建时 `assets/` 目录统计。

## 目录

| 路径 | 说明 |
|---|---|
| `apk/` | 这个 fork 自己写的部分：壳、无 Gradle 构建脚本、离线清单生成器。构建与改动细节见 [apk/README.md](apk/README.md) |
| `apk/SHA256SUMS.txt` | 产物校验值、签名、权限与内容统计 |
| `DISCLAIMER.md` | 版权归属与使用限制 |
| `src/` `unpack/` `test/` 等 | 上游 gfStory 原样代码，未修改 |

## 测试情况

已在小米 17 上安装并通读，未在其他机型验证。

非官方存档，仅供个人离线阅读，详见 [DISCLAIMER.md](DISCLAIMER.md)。

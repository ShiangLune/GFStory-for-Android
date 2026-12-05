# GFStory（离线 Android 封装 · Fork 版）

> 基于 [gudzpoz/gfStory](https://github.com/gudzpoz/gfStory)（少女前线一代剧情模拟器）做的安卓离线封装。
> 上游是 Vue 网页模拟器；本 fork 只做**壳 + 离线态 + 阅读流**，剧情解析、立绘合成、音频播放全部沿用上游实现。

## 这是什么

一个 **1.81 GB 的单体 APK**（`GFStory.apk`），安装即玩，不联网、不回源、不需要额外资源包：

- 剧情脚本 2475 小节 / 224 章全部内置
- 立绘、背景、UI 图 2693 张 + BGM/音效 569 条全部内置（`assets/`，ZIP_STORED 直存）
- 首次启动直接进入「开局剧情 · 第 1 节」

## 特性

| 特性 | 说明 |
|---|---|
| 全离线 | WebView 内所有 `http://localhost/*` 请求由 `MainActivity` 从 `assets/web/` 读取，未命中才回退磁盘缓存，**没有任何回源逻辑** |
| 单包安装 | 资源全部打进 APK，装完直接玩，不需要外置资源目录，也不需要「所有文件访问」权限 |
| 横屏全屏 | `sensorLandscape` + `setDecorFitsSystemWindows(false)` + `LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES`，内容铺满到摄像头挖孔区域 |
| 桌面端 UI | 保留上游桌面版布局，不做手机端重排 |
| 指北顺序 | 按 NGA《云玩家补剧情指北》重排为 4434 段播放序列（`playorder.json`），主线与活动按推荐顺序穿插 |
| 分段提示 | 每段播完弹出「本段已结束 / 下一段：章节 · 小节 / 进度 n/N」，可进入下一段或留在本段 |
| 自动续播 | 开着「自动」时播完直接进下一段，并把「自动」和**速度**带到新一段（跨节保持） |
| 交界处分支 | 主线与活动剧情交界（8 个插入点）询问「进入活动剧情 / 跳过，回主线」；自动模式下默认走主线 |
| 结束判定 | 只认上游播完后显示的「故事结束」四个字，避免点「文本」查看全文时被误判为播完 |

## 目录结构

```
apk/
├── app/
│   ├── AndroidManifest.xml     # 横屏、全屏主题、无 Gradle
│   ├── res/                    # 图标 + 应用名（GFStory）
│   └── src/com/gfstory/offline/MainActivity.java
├── web/
│   ├── simulator.html          # 上游 simulator.html + 注入脚本（分段/续播/分支/速度）
│   └── playorder.json          # 4434 段指北播放序列（含 8 个分支点）
└── scripts/
    ├── build.sh                # aapt2 → javac → d8
    ├── pack.py                 # 把 assets/ 与 classes.dex 追加进 base.apk（ZIP_STORED）
    ├── sign.sh                 # apksigner（v1+v2）
    ├── gen_playorder2.py       # 生成 playorder.json（指北序 + 分支标注）
    ├── mkicon2.py              # 由 icon.jpg 生成 5 档 mipmap
    └── jsx.py                  # 抽出 simulator.html 内联脚本做 node --check
```

## 构建

不需要 Gradle，也不需要 Android Studio。整条链子可以在 arm64 Android 设备上跑：

1. **工具链**：`aapt2`（Android 12+ 自带的 `/apex/com.android.webapp/bin/aapt2` 即可）、OpenJDK 17、`d8.jar` / `apksigner.jar`（build-tools r34）、`android.jar`（platform-34）
2. **前端产物**：`assets/web/assets/*.js|css`（`StoryTeller-*.js`、`simulator-*.js` 等）来自上游 `gfstory.pages.dev` 的构建产物；本 fork 不重新打包 Vue
3. **剧情与资源**：`assets/web/stories/`、`assets/web/images/`、`assets/web/audio/` 从上游站点或上游 Actions 产物获取
4. **编译**：

```bash
cd apk
bash scripts/build.sh          # 产出 build/base.apk + build/dex/classes.dex
python3 scripts/pack.py        # 追加 assets/ 与 dex → build/full-unsigned.apk
bash scripts/sign.sh           # v1+v2 签名 → build/app-signed.apk
```

脚本里的绝对路径（`/root/work/...`）按自己环境改一下即可。

## 已知限制

- **章节菜单顺序仍是上游原生顺序**。指北序只作用于「播放序列」（即播完一段后去哪一段）；从菜单里点进去看到的还是上游的 `main` / `event` 分类。要改菜单得重写上游的章节选择界面（计划中）。
- 1.81 GB 体积卡着 GitHub Release 单文件 2 GB 上限，没有做 WebP 压缩。若要做小：立绘转 WebP 大约能省 40%+。
- 上游 UI 是桌面布局，横屏手机上文字偏小（和上游一致，非本 fork 引入）。

## 免责声明

见 [DISCLAIMER.md](./DISCLAIMER.md)。图片、音频、剧情文本版权归上海散爆网络科技有限公司所有；本仓库仅包含自己编写的壳与脚本，不主张任何上游资源权利。
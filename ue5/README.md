# Winter Post · Unreal Engine 5

长期主线，与 Web 版并行。方案、分工和里程碑见 [MIGRATION.md](MIGRATION.md)，与 Codex 同步的说明见 [CODEX-SYNC.md](CODEX-SYNC.md)。

![街景导出预览](previews/street-level.jpg)

## 目录

| 路径 | 内容 |
|---|---|
| `export/export-gltf.cjs` | 在 Node 里运行 `whitebox/index.html`，把程序生成的几何体导出为 glTF 2.0 |
| `export/export.test.cjs` | 导出回归测试：PR 15 账目、分组、配色、确定性 |
| `assets/` | 导出的 GLB、`lighting-presets.json`（三档时段）和 `manifest.json`（SHA256 与统计） |
| `previews/` | 用导出的 GLB 渲染的预览图，Chromium 加 SwiftShader，不是 UE 画面 |
| `unreal/WinterPost/` | UE 5.8 项目：`.uproject`、渲染设置、C++ 模块、编辑器 Python 脚本 |

## 重新导出

在仓库根目录运行，需要 Node 22+。PR 15 的精修件从 `origin/claude/oxford-detail` 读取，不需要切换分支。

```sh
npm install --no-save --package-lock=false three@0.160.0
git fetch origin claude/oxford-detail
node ue5/export/export-gltf.cjs            # 写入 ue5/assets
node --test ue5/export/export.test.cjs
```

可选：`npx gltf-validator ue5/assets/*.glb` 做 Khronos 校验（本次 0 错误、0 警告）。

## 在 UE5 里搭场景

1. 安装 Unreal Engine 5.8 或更新版本。macOS 需要 Xcode，Windows 需要 Visual Studio 2022 和 C++ 游戏开发组件。
2. 右键 `unreal/WinterPost/WinterPost.uproject`，选择生成项目文件（Windows 是 Generate Visual Studio project files，macOS 是 Generate Xcode project），然后双击打开并编译。
3. 编辑器打开后，选择 **Tools > Execute Python Script**，运行 `unreal/WinterPost/Scripts/setup_winter_post.py`。默认是夜景，在启动编辑器前设置环境变量 `WINTER_POST_PRESET=dusk` 或 `day` 可以换成其他时段。
4. 脚本会导入整街、树和行人，开启 Nanite，放好太阳、天空、雾、后期处理（Lumen）、树灯光晕和 12 盏路灯，保存为 `/Game/WinterPost/Maps/WinterPost_Street`。
5. 在关卡里放一个 `WinterPostLightingDirector`，把太阳、天光、雾和路灯拖进它的属性。在细节面板点 **Apply Day / Dusk / Night** 可以切换时段。放一个 `WinterPostTreeLights` 后，删掉导入的 `TreeLights` 文件夹。

Oxford 街角两个文件与整街的 (1,-1) 街角重叠，建议在一个新关卡里通过 **File > Import Into Level** 分别导入，再做前后对比。

> 状态：导出器和 GLB 已在云端验证。导入脚本和 C++ 还没有在真实 UE 里运行或编译过，M1 的第一项工作就是在本机跑通。

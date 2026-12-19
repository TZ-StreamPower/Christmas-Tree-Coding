# Winter Post · Unreal Engine 5 迁移方案

分支 `claude/project-thread-2pd06e`，基于 main `e563713`。本目录只新增文件，不改 main 上的 Web 版、`whitebox/`、`london/`，也不碰 Codex 和 Antigravity 的分支。

## 1. 决定

- 长期主线换成 **Unreal Engine 5（C++）**，目标版本 UE 5.8 或更新。
- **圣诞版照常用现在的 Web 版发布。** 12 月 24 日前 Web 版只修缺陷，不因迁移改代码。
- Python 不作为主语言，只用来写 UE 编辑器脚本和资产管线。也不从零写 C++ 加 Metal 渲染器。

### 为什么不是“换语言”而是“换引擎”

真实光影的上限由渲染技术决定，包括全局光照、光线追踪、PBR 材质、体积雾和抗锯齿。JS 与 C++ 的速度差距并不是瓶颈。PR 14 的 C++/Metal 对照也说明，换语言本身不会改变比例、拓扑和材质。

UE5 自带这几项：

| 需求 | Web 版现状 | UE5 对应 |
|---|---|---|
| 全局光照 | 半球光加着色器里画的暖光池 | Lumen（软件或硬件光追） |
| 大量真实灯光 | 12 盏路灯用发光近似 | 真实点光源，MegaLights（5.8 已可用于生产） |
| 模型精度 | 面数受手机 WebGL 限制 | Nanite，单角 1.5 万面到整街百万面都可以 |
| 阴影 | 一张 2048 阴影贴图 | 虚拟阴影贴图 |
| 照片级静帧 | 无 | Path Tracer，Movie Render Queue 出 4K |
| 雪与雾 | 点精灵，无体积 | Niagara 降雪，体积雾 |
| 逻辑 | JS | C++，蓝图只用于美术调参 |

## 2. 架构

```
whitebox/index.html（程序生成器，目前的“源”）
        │  ue5/export/export-gltf.cjs（Node，无浏览器）
        ▼
ue5/assets/*.glb + lighting-presets.json        ← 版本化，带 SHA256 清单
        │  Scripts/setup_winter_post.py（UE 编辑器 Python）
        ▼
UE5 项目 ue5/unreal/WinterPost
  ├─ Content/WinterPost/Imported   Interchange 导入的静态网格与材质实例（Nanite）
  ├─ Content/WinterPost/Maps       WinterPost_Street 关卡
  └─ Source/WinterPost（C++ 运行时模块）
       ├─ AWinterPostTreeLights        288 颗树灯，同一螺旋公式，点灯开关
       ├─ AWinterPostLightingDirector  白天、黄昏、夜晚三档，读同一份预设 JSON
       └─ 后续：行人、机位、点击交互、Niagara 降雪、出片
```

两条原则：

1. **同一原点，同一单位。** 所有 GLB 都是世界坐标，米制，Y 轴向上。全部导入到原点即可复原整条街。UE 的 Interchange 负责换算成厘米和 Z 轴向上：glTF `(x, y, z)` 对应 UE `(z, x, y) × 100`。导入脚本最后会检查树根是否在 `(0, 0, 48.5) cm`。
2. **资产源头分阶段交接。** M1 之前，Web 生成器仍是唯一的源，导出脚本每次重跑都得到相同字节（已验证）。从 M2 起，精修件直接在 UE 或 Blender 里做，`.uasset` 用 Git LFS 管理，Web 版不再追新。

## 3. 资产迁移路径

### 直接带过去（本 PR 已完成）

| 文件 | 内容 | 节点 | 三角面 | 大小 |
|---|---|---:|---:|---:|
| `WinterPost_Street.glb` | 整条街：建筑立面 Frontage、Oxford 四角、地标、街道与路灯 Streetscape、Antigravity 橱窗、路缘、Claude A4 街心小品、288 颗树灯 | 8,125 | 186,448 | 2.2 MB |
| `WinterPost_Tree.glb` | Spruce.glb，按街景重新着色，抬高 0.485 m 到花坛上 | 2 个网格 | 59,552 | 2.8 MB |
| `WinterPost_Walkers.glb` | 6 位行人，静止姿态，服装配色与街景一致 | 408 | 78,584 | 0.5 MB |
| `OxfordCorner_Base.glb` | Peter Robinson 街角基线 | 223 | 7,450 | 0.2 MB |
| `OxfordCorner_Detail.glb` | PR 15 精修件：侧窗进深、屋面构造、柱头栏杆、新艺术商铺 | 639 | 14,690 | 0.5 MB |

- 两个 Oxford 文件的构件数和面数与 PR 15 的账目完全一致（223/7,450 和 639/14,690）。
- 配色保持不变：材质名就是 Web 源码里的颜色键，例如 `WP_b69354` 是黄铜，颜色取 `finishStreet()` 调整后的线性值。比例保持不变：直接用世界矩阵，没有归一化或重新居中。
- 重复构件共用同一网格，只占 184 个网格，导入后天然适合实例化。
- 5 个文件全部通过 Khronos glTF Validator，0 错误、0 警告。

### 需要在 UE 里重做

| Web 效果 | 原因 | UE 做法 | 里程碑 |
|---|---|---|---|
| 路面砖和铺装的 Canvas 纹理 | 运行时程序贴图，不进 glTF | 材质函数或扫描贴图，世界坐标对齐 | M2 |
| 路灯暖光池、橱窗补光（`onBeforeCompile`） | 着色器近似 | 真实点光源（导入脚本已放 12 盏）和 MegaLights | M1 到 M2 |
| 时段自发光 | 随预设变化 | `lighting-presets.json` 中按材质名记录三档自发光，导入脚本和 C++ 共用 | M1 |
| 雪花 Points、镜头光晕 ShaderMaterial | 粒子和后期效果 | Niagara 降雪，Bloom 和镜头光晕 | M2 |
| 行人步态（非蒙皮节点动画） | glTF 只有刚体变换 | 骨骼网格、Control Rig 或 AnimBP，人群用 Mass 或实例化 | M3 |
| 招牌文字 | Canvas 文本 | 文字网格或贴花 | M2 |
| 11 个机位、剖切、点击放灯、分享链接 | Web 交互 | C++ 机位预设，点击交互；分享改为出片和打包程序 | M3 到 M4 |

## 4. 分工

UE 编辑器只能在 Tony 的电脑上运行（云端会话没有 GPU 和 UE）。Claude 和 Codex 负责写代码和脚本，在本机运行、截图和验收由 Tony 完成，或由在 Tony 本机运行的 Codex 完成。

| 负责人 | 12 月 24 日前 | 之后（UE5 主线） |
|---|---|---|
| **Tony** | 发布 Web 圣诞版，审批 | 安装 UE 5.8，运行导入脚本，美术方向和验收，合并 |
| **Codex** | 只做 Web 圣诞版的发布和缺陷修复 | UE C++ 运行时：时段切换、树灯、机位、交互、行人系统、打包和构建脚本。负责 `Source/` |
| **Claude** | 本 PR：方案、导出器、导入脚本、C++ 骨架 | 资产管线（导出器、导入、Nanite、材质映射），把 PR 15 级别的建模精修推广到整街，验收报告。负责 `ue5/export/`、`ue5/assets/`、`Scripts/` |
| **Antigravity**（可选） | 不变 | Niagara 降雪和视觉回归截图对比 |

规则沿用 AGENTS.md：各自开分支、开 Draft PR，不强推，不改别人的分支，由 Tony 合并。

## 5. 里程碑

| 里程碑 | 时间 | 内容 | 验收 |
|---|---|---|---|
| **M0 原型** | 12 月 19 日（本 PR） | 导出器、5 个 GLB、预设 JSON、导入脚本、C++ 骨架 | 校验通过，测试通过，导出结果可复现 |
| Web 圣诞版 | 12 月 20 日到 24 日 | 不做 UE 工作 | 按原计划发布 |
| **M1 能打开** | 1 月 5 日 | UE 5.8 编译 C++ 模块，脚本导入整街，三档时段，树灯开关 | 与 Web 同机位截图对比，轮廓、比例和配色一致 |
| **M2 光影与材质** | 1 月 19 日 | PBR 材质（石材、砖、铜屋面、玻璃），真实路灯和 MegaLights，Niagara 降雪，体积雾，Path Tracer 静帧 | 夜景和黄昏各 3 张 4K 静帧，经 Tony 审美确认 |
| **M3 角色与交互** | 2 月 9 日 | 邮差骨骼与步态，人群，11 个机位，点击放灯 | 60 fps（桌面 GPU，1440p），交互与 Web 对齐 |
| **M4 出片与发布** | 2 月 23 日 | Movie Render Queue 视频，Windows 和 macOS 打包，可选 Pixel Streaming 或从 UE 回导 glTF 给 Web 版 | 可分发的程序与视频 |

## 6. 风险

- **手机分享。** UE 程序不能像网页那样一个链接打开。手机端继续用 Web 版；UE 负责高质量出片和桌面版本。如果以后需要在手机上看 UE 画面，再评估 Pixel Streaming。
- **导入行为随版本变化。** 本 PR 的导入脚本和 C++ 没有在真实 UE 里运行过。脚本对每个可能因版本不同而失败的调用都有回退和日志，M1 的第一步就是在 Tony 电脑上跑通。
- **8,125 个节点会导入成 8,125 个 Actor。** 能用，但编辑器会慢一些。M1 再按类别合并或转为实例化静态网格（导入选项 `combine_static_meshes`，或用编辑器的 Merge Actors）。
- **仓库体积。** GLB 共 6 MB，可以直接提交。`.uasset` 和 `.umap` 从 M2 起改用 Git LFS。
- **许可。** 云杉来自 ProcThreeTree（见 `whitebox/TreeGen-LICENSE.txt`），继续随资产保留。

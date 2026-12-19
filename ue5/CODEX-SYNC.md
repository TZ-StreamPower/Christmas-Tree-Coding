# 与 Codex 同步（Tony 口吻，可直接复制）

```text
Codex，同步一下方向：

1. 决定：长期主线换成 Unreal Engine 5（C++），目标 UE 5.8+。不选 Python，也不从零写 C++/Metal 渲染器。
2. 原因：HTML/WebGL 的瓶颈在渲染技术，不在语言。我要的真实光影、建模精度和场景渲染，靠的是全局光照、光追、PBR、体积雾这些能力，UE5 自带（Lumen、Nanite、MegaLights、Path Tracer、Niagara）。你在 PR 14 做的 C++/Metal 对照也说明，单换语言不会改变模型和材质的上限。逻辑用 C++ 写，上限一样高。
3. 圣诞版不变：12 月 24 日照常用现在的 Web 版发布。24 日前你只做 Web 版的发布和缺陷修复，不用碰 UE。
4. Claude 已经开了 Draft PR #16（分支 claude/project-thread-2pd06e），内容都在 ue5/ 目录下：迁移方案 MIGRATION.md、glTF 导出器（在 Node 里直接运行 whitebox/index.html，整街、树、行人和 PR 15 的 Oxford 精修件都导出了，配色和比例不变）、UE 导入脚本，以及一个 C++ 模块骨架（树灯、时段切换）。导入脚本和 C++ 还没在真实 UE 里跑过。
5. 分工：
   - 你：圣诞后负责 UE C++ 运行时，包括时段切换、树灯、11 个机位、点击交互、行人系统、打包和构建，范围是 ue5/unreal/WinterPost/Source/。第一步是在我电脑上把这个模块编译通过（M1，1 月 5 日前），然后用和 Web 一样的机位截图做对比。
   - Claude：负责资产管线（导出器、导入脚本、Nanite、材质映射），以及把精修推广到整街，范围是 ue5/export/、ue5/assets/、Scripts/。
   - 我：装 UE、跑脚本、看效果、合并。
6. 规则照旧：各自开分支、开 Draft PR，不强推，不改对方的分支，由我合并。Web 版的 whitebox/ 和 london/ 继续由你维护，迁移期间不要为 UE 去改它们。如果导出器需要 Web 端配合，先在 PR 里提出来。

先读 ue5/MIGRATION.md，有不同意见直接在 PR 里提。
```

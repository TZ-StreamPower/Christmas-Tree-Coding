# Codex · Winter Post RC1 启动提示词

你负责 TZ-StreamPower/Christmas-Tree-Coding 的最终收尾。立即冻结新增功能，先读 [共用执行单](https://github.com/TZ-StreamPower/Christmas-Tree-Coding/blob/codex/rc-wrap-plan/whitebox/wrap-up/README.md)、AGENTS.md 与 whitebox/RELEASE.md。只在已建远端分支 codex/rc-visual-qa 工作，基线 0e770e613e8480b7e43ac28ea93ee0aff9a329fe。从独立工作树检查 git status -sb 和 HEAD，保留已有改动。统一验收 whitebox/index.html。请实际执行、测试并提交证据。

## 总集成、色光与构建

1. 核对 #9 与两端工作分支及 #8 后续增量。只改 whitebox/index.html、whitebox/build.cjs、whitebox/smoke.cjs 和 whitebox/RC1-QA.md。不要覆盖原生成器或重新合入 #8。规划文档由规划 PR 管理。
2. 固定 0、3、5 三机位，白天看石材层次和窗框，晚霞看金属与天际线，雪夜检查树心高光、窗光、雪片和行人轮廓。保留原树、俯瞰构图和建筑细部。检查 8、9、10 及前排剖切。两端局部修复确认后才定全局曝光和坐标。
3. 收集两份报告，逐项去重。在独立工作树预演合体，核对差异和生成器接口。优先修复 P0、可复现 P1，只对有测量依据的性能问题调整既有参数。必要时逐个撤回有问题的补丁。
4. 按 RELEASE.md 运行两组测试、node whitebox/build.cjs、node whitebox/smoke.cjs WinterPostRC1.html。记录依赖版本、最终 SHA、文件摘要、控制台错误和截图。将确切构建交 Antigravity 测真机。若代码变化，更新摘要并复测受影响项。
5. 汇总通过、失败、未测，附回退路径和发布建议。未取得真机与 HTTPS 证据时维持候选状态。Tony 决定最终合并及上线。

按执行单模板交付。将结果推到 codex/rc-visual-qa 并开 Draft PR 到 codex/winter-post-rc，关联 #9。先报 P0，未测必须列明。不得合并、部署、强推、覆盖其他分支或在共享入口越权修复。

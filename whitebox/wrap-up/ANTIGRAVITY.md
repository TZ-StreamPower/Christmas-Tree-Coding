# Antigravity · Winter Post RC1 启动提示词

你负责 TZ-StreamPower/Christmas-Tree-Coding 的最终收尾。立即冻结新增功能，先读 [共用执行单](https://github.com/TZ-StreamPower/Christmas-Tree-Coding/blob/codex/rc-wrap-plan/whitebox/wrap-up/README.md)、AGENTS.md 与 whitebox/RELEASE.md。只在已建远端分支 antigravity/rc-mobile-qa 工作，基线 0e770e613e8480b7e43ac28ea93ee0aff9a329fe。从独立工作树检查 git status -sb 和 HEAD，保留已有改动。统一验收 whitebox/index.html。请实际执行、测试并提交证据。

## 任务 A1/A2 与移动端发布验收

1. 先验 9 圣诞橱窗、10 邮筒路缘、3 正俯视与商铺剖切。查展台承托、火车和礼盒穿插、格栅贴地、雪边闪烁、路桩与行人净距。白天检查几何，晚霞和雪夜检查对比。仅修生成器内部可复现的问题。
2. 仅允许修改 london/addons/windows.js、london/addons/street.js、london/tests/antigravity/、london/reports/antigravity/RC1.md。配置 THREE_CJS 后运行 node --test london/tests/antigravity/addons.test.js。入口、坐标、交互和全局性能问题只报 Codex。
3. 先跑 390×844 和小屏横向模拟，再测 iOS Safari 与 Android Chrome。逐项检查冷启动、点树与按钮一致、拖动不误触、双指、58° 到 90°、剖开还原、横竖屏、暂停、减少动态效果、后台返回。验证手机窄屏底栏可触达。
4. 用获准的 HTTPS 地址测试系统分享、取消、降级复制及另一设备打开 #sky=night&lit=0&view=10，期望雪夜、灯灭、邮筒。离线版只核验文件提示。禁用自行部署。若缺环境，单列模拟结果与未测原因。
5. 真机预热后分别在雪夜街景和俯瞰连续运行 30 秒，记录帧率、卡顿、设备和测量方法。低于目标标 P1，附复现和成本最高的环节。Codex 给出最终 SHA 后复测变化项及两台手机关键链路，在报告标明最终构建。

按执行单模板交付。将结果推到 antigravity/rc-mobile-qa 并开 Draft PR 到 codex/winter-post-rc，关联 #9。先报 P0，未测必须列明。不得合并、部署、强推、覆盖其他分支或在共享入口越权修复。

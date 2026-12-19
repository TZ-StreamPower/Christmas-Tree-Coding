# Winter Post RC1 · 2026-12-19

统一验收 codex/winter-post-rc 的 whitebox/index.html。记录测试时附上 git rev-parse HEAD。05 的俯瞰、剖切、云杉及建筑为基线。此轮冻结新增模型与室内扩建。

| 来源 | 已纳入 | 责任边界 |
| --- | --- | --- |
| #7 d61431a | 05 街区 | Codex 独占入口、机位、坐标适配、打包和集成 |
| #6 aa33699，已通过 3cd6f88 合入 London | Antigravity 的 A1 橱窗、A2 路缘 | Antigravity 检查 A1/A2，提交独立报告 |
| #8 44b9967，Draft | Claude 的 A4 与测试，按文件引入 | Claude 检查 A4，提交独立报告 |

#7 与 #8 同向 codex/london-3d。不要重复引入 #8 的相同代码。合并前对照 #8 后续差异和报告。#3 面向旧移动版，独立验收。保留 #5 和 #1 原有发布链。Tony 决定主线合并及 Pages 上线。

## 并行验收指令

- Claude 从 RC 提交切 claude/rc-a4-qa。检查栗子车轮与台面、邮筒底座、长椅朝向和行人交叉，覆盖近景与剖切。只写 london/tests/claude/ 与 london/reports/claude/。若是生成器问题单独提交 kerbside.js 修复，坐标问题报 Codex。
- Antigravity 从同一提交切 antigravity/rc-mobile-qa。检查橱窗展台、排水格栅与雪边。用 iOS Safari、Android Chrome 检查点树、双指、旋屏、后台恢复、HTTPS 分享取消及接收端状态。记录机型、系统、浏览器、30 秒帧率和截图，缺设备标未测。只写 london/tests/antigravity/ 与 london/reports/antigravity/，生成器修复限 windows.js 和 street.js。
- 分别提 Draft PR 到 codex/winter-post-rc。禁止强推或代改他人分支。报告附提交、复现步骤、期望、实际及严重度。此文是任务说明，开工与完成以回报为准。

## 验收顺序

1. P0 阻断白屏、树缺失、手势失效、分享打不开或状态错误。HTTPS 分享保存预设机位、时段和灯光，不保存自由拖动位置。离线文件直接传文件。
2. P1 检查白天、晚霞、雪夜与 90° 俯瞰，修复穿插及明显掉帧。低帧先降粒子与像素比。实机目标持续 30 fps。P2 新室内与额外美术留到下一版。
3. Codex 汇总同一 SHA 的复测，交 Tony 审阅。发布前核对部署入口与接收链接。回退可直接使用 #7 基线。

## 复现

仓库根目录准备 three@0.160.0、esbuild、playwright-core 和兼容 Chromium。运行 node whitebox/build.cjs，再运行 node whitebox/smoke.cjs WinterPostRC1.html。生成文件不入库。单测设置 THREE_CJS 为 three/build/three.cjs 绝对路径，再执行 node --test london/tests/antigravity/addons.test.js london/tests/claude/kerbside.test.js。

本轮单测 5/5。Chromium 离线检查 860×660 近景及 390×844 竖屏，验证哈希恢复、灯光切换、三时段、剖切及离线分享提示。物理手机、线上系统分享和帧率未验收。

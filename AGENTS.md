# 手机圣诞树协作交接

基线 main 5487f69。两个工具共用 TZ-StreamPower。以下是协作约定，GitHub 无法按工具隔离同一账号的写权限。

| 负责人 | 工作分支 | 可写范围 | 交付 |
| --- | --- | --- | --- |
| Tony | main | 最终审批、合并与 Pages 发布 | 确认线上分享可用 |
| Codex | codex/mobile-tree | index.html、交接文档、交互回归测试 | 实现、修复与集成 |
| Antigravity | antigravity/mobile-qa | src/antigravity/、docs/mobile-qa/、tests/mobile-qa/ | 星光与降雪模块、演示、自动化测试和手机验收 |

## Antigravity 开始工作

用自己的工作目录，先运行 git status -sb、git remote -v、git rev-parse HEAD。确认 origin 指向 TZ-StreamPower/Christmas-Tree-Coding，分支为 antigravity/mobile-qa。通过 GitHub 登录 TZ-StreamPower 后用 git push --dry-run origin HEAD:antigravity/mobile-qa 核对访问。不要传递令牌。工作区有意外修改时先保留并报告。

只向自己的分支普通推送。开 Draft PR 到 codex/mobile-tree，记录测试 SHA、系统版本、浏览器、屏幕尺寸、步骤、预期和实际表现。遇到范围外缺陷，在报告中给出复现和建议，由 Codex 修改。变更分工先在 PR 留下 Tony 的确认。双方都不强推、不改对方分支、不自行发布，不提交含私人信息的分享截图。集成分支合并后，新任务从最新 main 另开分支。

## 必测场景

1. 本地运行静态页面检查触控。系统分享要在手机可访问的 HTTPS 测试页验证。区分模拟器和实机，未测试写明原因。
2. iOS Safari、Android Chrome 和微信内置浏览器分别检查竖屏、横屏、安全区、音量、静音、后台切回。首次点按只开机。
3. 点树八次触发庆祝，横滑转树不加灯。连续点 40 次最多保留 32 盏。检查减少动态效果设置、重播清空和原有音乐。
4. Share 调用系统面板，取消不复制。没有面板则复制，剪贴板失败可手动复制。好友打开含 #lights 的链接后点开机，核对灯位。片段只保存坐标，旋转、颜色和声音设置不随链接传递。
5. 发布前由 Tony 检查 Pages 已部署目标提交，分别用两台手机互发一次，确认聊天应用没有截断链接。旧版页面不会恢复灯位。

## Tony 已授权的 Antigravity 编码任务 · [#2](https://github.com/TZ-StreamPower/Christmas-Tree-Coding/issues/2)

由 Antigravity 在 `antigravity/mobile-qa` 编码，向 `codex/mobile-tree` 提一个 Draft PR，关联 #1。按以下顺序分三个提交。先读 AGENTS.md。即使推送认证不可用，也先在独立工作区完成代码、测试和本地提交，保留 SHA。

- [ ] **P0 · 点灯连锁星光** 在 `src/antigravity/sparks.js` 实现 window.TreeSparks.create()，返回 emit({x,y,count}), draw(ctx,dt,reduceMotion), reset()。每次点击产生 6–10 个 ASCII 光点，每第 8 次从树顶 (540,200) 喷出金色星雨。坐标为 1080×1320 场景，调用方已处理 DPR 与偏移，dt 单位秒。最多 96 个粒子，2.4 秒内消散，减少动态效果时仅短暂静态亮星。保存并还原画布状态，重播后无残留。
- [ ] **P1 · 摇一摇下雪** 在 `src/antigravity/snow.js` 实现 window.TreeSnow.create()，返回 trigger(), draw(ctx,dt,reduceMotion), reset(), enableShake(), dispose()。手动触发始终可用，enableShake 仅由用户点按钮调用，返回 Promise<boolean>。支持 iOS 显式授权、Android 无需弹窗的路径、拒绝和无传感器降级。摇动冷却 2 秒，雪花最多 80 片，5 秒内结束，减少动态效果时禁用飘动。重复启用不重复监听，dispose 移除监听。传感器数据仅在本地即时处理。
- [ ] **P1 · 自动化测试与演示** 在 `tests/mobile-qa/` 提供独立 demo.html 与可重复运行的测试。演示使用模拟树、点灯、手动降雪和单独的摇动授权按钮。覆盖第 8 次、连续 40 次、重播、减少动态效果、拒绝授权、重复启用与清理。将运行命令和实际结果写入 `docs/mobile-qa/`，标明模拟与真机差异。

两个模块都是原生 JS 普通脚本，不引入依赖，不自行创建动画循环。Codex 独占 index.html 和发布页面集成，负责替换原有庆祝动画、接入主循环及按钮。不要改动音乐、分享协议或部署配置。验收时附各提交 SHA 和未测项。

# 手机圣诞树协作交接

基线 main 5487f69。两个工具共用 TZ-StreamPower。以下是协作约定，GitHub 无法按工具隔离同一账号的写权限。

| 负责人 | 工作分支 | 可写范围 | 交付 |
| --- | --- | --- | --- |
| Tony | main | 最终审批、合并与 Pages 发布 | 确认线上分享可用 |
| Codex | codex/mobile-tree | index.html、交接文档、交互回归测试 | 实现、修复与集成 |
| Antigravity | antigravity/mobile-qa | docs/mobile-qa/、tests/mobile-qa/ | 手机验收报告、可复现测试、交互建议 |

## Antigravity 开始工作

用自己的工作目录，先运行 git status -sb、git remote -v、git rev-parse HEAD。确认 origin 指向 TZ-StreamPower/Christmas-Tree-Coding，分支为 antigravity/mobile-qa。通过 GitHub 登录 TZ-StreamPower 后用 git push --dry-run origin HEAD:antigravity/mobile-qa 核对访问。不要传递令牌。工作区有意外修改时先保留并报告。

只向自己的分支普通推送。开 Draft PR 到 codex/mobile-tree，记录测试 SHA、系统版本、浏览器、屏幕尺寸、步骤、预期和实际表现。遇到范围外缺陷，在报告中给出复现和建议，由 Codex 修改。变更分工先在 PR 留下 Tony 的确认。双方都不强推、不改对方分支、不自行发布，不提交含私人信息的分享截图。集成分支合并后，新任务从最新 main 另开分支。

## 必测场景

1. 本地运行静态页面检查触控。系统分享要在手机可访问的 HTTPS 测试页验证。区分模拟器和实机，未测试写明原因。
2. iOS Safari、Android Chrome 和微信内置浏览器分别检查竖屏、横屏、安全区、音量、静音、后台切回。首次点按只开机。
3. 点树八次触发庆祝，横滑转树不加灯。连续点 40 次最多保留 32 盏。检查减少动态效果设置、重播清空和原有音乐。
4. Share 调用系统面板，取消不复制。没有面板则复制，剪贴板失败可手动复制。好友打开含 #lights 的链接后点开机，核对灯位。片段只保存坐标，旋转、颜色和声音设置不随链接传递。
5. 发布前由 Tony 检查 Pages 已部署目标提交，分别用两台手机互发一次，确认聊天应用没有截断链接。旧版页面不会恢复灯位。

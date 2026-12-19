# Claude · Winter Post RC1 启动提示词

你负责 TZ-StreamPower/Christmas-Tree-Coding 的最终收尾。立即冻结新增功能，先读 [共用执行单](https://github.com/TZ-StreamPower/Christmas-Tree-Coding/blob/codex/rc-wrap-plan/whitebox/wrap-up/README.md)、AGENTS.md 与 whitebox/RELEASE.md。只在已建远端分支 claude/rc-a4-qa 工作，基线 0e770e613e8480b7e43ac28ea93ee0aff9a329fe。从独立工作树检查 git status -sb 和 HEAD，保留已有改动。统一验收 whitebox/index.html。请实际执行、测试并提交证据。

## 任务 A4 · 街角小品视觉与几何

1. 复用 #8 已纳入的 kerbside.js。对照 8 栗子车、10 邮筒和 3 正俯视，先拍白天基线，再核对晚霞与雪夜。检查车轮接地、支腿、遮篷厚度、把手与人行道、邮筒底座及投信口、长椅坐面和靠背。恢复行人播放检查交叉。
2. 保留邮筒红为视觉焦点。比较推车墨绿与店面、黄铜与窗框、木座与石铺的明度。仅在对象自身有问题时修正局部材质、比例或法线。对照背光和亮面，勿用自发光抵消全局曝光。不要添模型、标识、灯或贴图。
3. 仅允许修改 london/addons/kerbside.js、london/tests/claude/、london/reports/claude/RC1.md。若是路缘高度、展台位置、行人路径或全局曝光问题，报告给 Codex，附机位和偏差，保留原点。
4. 按 RELEASE.md 配置 THREE_CJS，运行 node --test london/tests/claude/kerbside.test.js。记录修复前后实例数、绘制批次和资源释放结果。无局部缺陷交检查报告即可。

按执行单模板交付。将结果推到 claude/rc-a4-qa 并开 Draft PR 到 codex/winter-post-rc，关联 #9。先报 P0，未测必须列明。不得合并、部署、强推、覆盖其他分支或在共享入口越权修复。

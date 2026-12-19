# Claude · Oxford Circus 建筑细化启动卡

在 TZ-StreamPower/Christmas-Tree-Coding 的 claude/oxford-detail 分支工作。先读 compare/README.md，确认工作树无冲突。沿用同一基线与三角面数据，先运行 node extract.cjs、node inspect.cjs。仅允许写 compare/claude/。不要改 main、whitebox、london、基线样本、灯光、相机、着色器或 Codex 的测试。

目标是验证相同渲染条件下建模细化的收益。给 compare/claude/detail.cjs 导出 module.exports = function(T,street) { ... }。这里 street 已有 oxford(1,-1) 的世界坐标构件，Y 向上，1 单位为 1 米。只改这份样本。不得读外网、硬编码图片或创建新循环。使用普通 Mesh、position、normal、material.color；对照提取器不读贴图、实例色或文字。

1. 先解决侧面 x≈11.97 / 13.01、z≈−3.965 的六扇贴面窗。做窗套、内退、窗台下口与侧向分格。避免只在平面上加金线。保留楼层标高、弧墙半径与原开间。
2. 铜屋顶顺坡压缝、老虎窗收边、檐口滴水、柱头与阳台栏杆要有构造逻辑。底层花饰用新艺术风格曲线，保持墨绿、暖石、旧金。避免穿插、悬空或重叠闪烁。
3. 建议本轮总量不超过 15000 三角面。记录基线和增量，超出时说明视觉收益。不要把新增面数当作完成标准。
4. 在 compare 目录执行 node extract.cjs --detail 和 node inspect.cjs detail。对照 corner-flat、corner-shade、detail-flat、detail-shade。用 web.html?asset=detail 验证相同机位。不可用的设备标注未测。保存必要的差异证据与报告在 compare/claude/，不要提交 bin、依赖或编译产物。
5. 分开提交几何和验收报告，开 Draft PR 指向 codex/render-parity，回报 SHA、角度一致性、面数、体积、问题与残余风险。不要合并或发布。仅 Codex 负责集成。

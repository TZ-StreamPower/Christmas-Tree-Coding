# London 3D · Antigravity 开工指令 · Issue #4 / PR #5

> 你负责伦敦街景的写实橱窗与街道小型资产。先执行 git status -sb、git remote -v、git rev-parse HEAD。只在 antigravity/london-windows 工作。先完成 A1，立即普通推送并开 Draft PR 到 codex/london-3d，然后逐项提交 A2、A3 与测试。无需等待 Codex。认证失败就保留本地 commit 并报告 SHA。不要在旧 mobile-qa 工作树编码。

本文件是本次 London 分支的专项授权，根 AGENTS.md 的手机项目目录范围仅适用于原手机任务。共用 TZ-StreamPower，禁止强推、合并、部署或直接修改其他分支。

## 接口与工单

只写 london/addons/windows.js、london/addons/street.js、london/tests/antigravity/ 和 london/reports/antigravity/。Three.js r160 普通脚本，Y 向上，1 单位为 1 米。调用 create(THREE) 返回 THREE.Group，世界坐标，非异步；dispose 只清理自有资源。不得创建灯光、渲染器或独立循环。
 
1. A1 · window.LondonWindows.create(THREE)。沿用 #4，在 x=±11.36、z=0、±8 的六个橱窗布置玩具火车、礼盒、松树。底高 0.5，最高 1.98，单窗宽 1.8，深 0.3，面向中轴。先制作一套带轮缘、轮轴、漆面和铜件的火车，确认比例后复用。全部橱窗合计 ≤12 次绘制、1 万三角形。
2. A2 · window.LondonStreet.create(THREE)。铸铁护柱、排水格栅、路缘积雪，沿 x=±4.72，z=±2、±6、±10。避开灯柱、电话亭和车道。底面 y=0.05，路缘顶 y=0.112。≤8 次绘制、6000 三角形。
3. A3 · 独立测试和报告。记录三个时段各一张近景、390×844 远景、实际三角形与绘制次数、资源释放结果、提交 SHA。用独立测试页模拟主场景，不能改主入口。真机与模拟器分开记录。

## 全场资产标准

视觉参考只用于真实尺度、物理材质和环境叙事。原创建模，禁止提取游戏内容。硬边做毫米级倒角，磨损集中在抓握与碰撞处，积雪仅留在朝上表面，潮湿区域粗糙度降低。彩漆是非金属，裸铜才有高金属度。避免纯黑、纯白、自发光代替材质。共享几何与材质，重复物件实例化。优先程序化，贴图不超过 1024，记录来源与授权。不要引入联网依赖。

Codex 负责树、房屋外壳、巴士、电话亭、路面、照明、天气、交互、导出、集成与性能回归。Tony 最终批准发布。每个可运行阶段推送并更新 PR，报告已测项、限制与下一个提交。
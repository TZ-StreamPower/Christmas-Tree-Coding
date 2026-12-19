# Winter Post RC2 · 集成验收 / 2026-12-19

状态为候选，尚未上线。代码 1f2ef35c1b3392cda586b8275fbafa5fa1dc35d0。基线 #9 0e770e6，依次承接 [Claude #11](https://github.com/TZ-StreamPower/Christmas-Tree-Coding/pull/11#issuecomment-7858469895) 的 97736a1、54f1738、8121aad，保留三张对照图。Codex 自有差异从 8121aad 开始。请勿重复摘取 A4。Antigravity 的 rc-mobile-qa 核对时仍在 0e770e6，未修改该分支。

## 本轮变化

- 在保留原树几何、剖切和相机轨迹的前提下，为街区副本上色。保留 05 云杉检查视图和人物绑定。立面窗格按开间区分明暗，细化灯罩、街面、路灯暖光和三时段天色。地面与泛光为实时近似效果。
- 复用原有动画层级，街景中按形状合批，并按视锥筛去不可见人物。940×710、DPR 1、白天 58°、静止帧，Three renderer.info.render 从 628 次绘制 / 457444 三角形降至 257 / 325184。该指标不代表手机帧率，也不含预热代价。
- 修正切换机位后的尺寸同步、误触、窄屏布局和前景雪片上限。栗子车石台与铺地齐平，未改 A4 源文件与平面锚点。

## 复现

使用 Node、three 0.160.0、esbuild、playwright-core 与本地 Chromium。THREE_CJS 指向 three/build/three.cjs 绝对路径。从仓库根目录执行以下命令。仅在允许且已隔离遥测的测试环境运行浏览器步骤。

```sh
node --test london/tests/antigravity/addons.test.js london/tests/claude/kerbside.test.js
node whitebox/build.cjs
node whitebox/smoke.cjs WinterPostRC2.html --inspect
```

--inspect 会额外生成静态 WinterPostRC2.glb，使用独立探针，交付 HTML 无探针。仅导出建筑、街具、装饰和树等静态对象，不含行人、动态雪、镜头泛光与交互。实例展开为共享几何节点，A1/A2 无 UV 的部件按纹理绿色通道均值烘入粗糙度，有 UV 的部件重打包金属粗糙度贴图。实时着色器效果需在 HTML 查看。

| 项目 | 结论与边界 |
|---|---|
| 单测 | 通过 8/8，含 Claude 三项几何回归 |
| GLB | 通过。8127 个导出节点。重载后 A1 372、A2 156、A4 157，全部一致。Khronos glTF Validator 0 错误 / 0 警告，信息项 UNUSED_OBJECT、IMAGE_NPOT_DIMENSIONS |
| 行人 | 6 人各自完整穿街，按 30 Hz 步态采样可见几何包围盒，不计脚底阴影。纵向重叠时对 A4 逐件取横向最小净距，依序 1.369、0.170、1.287、0.325、1.378、0.192 m。与中心线估算口径不同。未做近景全程逐帧目检 |
| 离线 Chromium | 已输出通过。390×844、844×390、320×568 画布与页面尺寸，58° 复位、90°、剖切、拖回起点防误触、触屏点树、时段、哈希恢复和文件分享提示 |
| 视觉 | 已检查日间俯瞰、雪夜树与橱窗、晚霞街角和 A4 近景。最后发现雪片靠近相机变大，限制为 5 设备像素并柔化边缘，最终雪夜截图复验待补 |
| 仍阻塞 | 自动审批拦截涉及未授权 Visual Studio 遥测的 30 秒性能命令和后续截图回归，未完成性能签收。未测物理 iOS Safari、Android Chrome、真实 HTTPS 分享与接收 |

## 产物 SHA-256

- WinterPostRC2.html · A3C5A9F4542D6DA4168F043E179D88F697BB5C1770D4A7582276430C94932AF2
- WinterPostRC2.glb · 9713640597EFAC3BEFABCCBC89C1F6262FC438BDB7726C5A102E195D7999FE1F

## 下一步

Antigravity 继续自己的 A1/A2 检查，无需重复 A4 导出。用上述构建核对近景雪片、真实手机触控及后台恢复、30 秒持续帧率和 HTTPS 接收。若有新增代码，Codex 重新构建并更新摘要。Tony 决定上线。退回 8121aad 可保留 Claude 的修复，退回 0e770e6 可复原 RC1。

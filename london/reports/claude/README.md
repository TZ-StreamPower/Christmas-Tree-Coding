# A4 · LondonKerbside 验证记录

资产：`london/addons/kerbside.js`，`window.LondonKerbside.create(THREE)` 返回世界坐标 `THREE.Group`，接口与 A1、A2 一致（Three.js r160 普通脚本，Y 向上，1 单位 = 1 米，自带 `dispose()`，不建灯光、渲染器、定时器或循环，无贴图、无文字或徽记）。

| 物件 | 位置 (x, z) | 朝向 |
| --- | --- | --- |
| 圆柱邮筒 ×2 | (-3.4, 8.6)、(3.4, -13.5) | 投信口朝人行方向 |
| 烤栗子推车 ×1 | (-2.6, -14.6) | 长轴沿街 |
| 铸铁木条长椅 ×2 | (2.9, 10.5)、(2.6, -18.6) | 面向街心岛中线 |

全部放在街心岛雪面 (y = 0.04, |x| < 4.4)，避开树、礼盒、电话亭 (±3.8)、灯柱 (±4.55) 与护柱 (±4.72)。

## 集成方式（由 Codex 决定是否采用）

```html
<script src="addons/kerbside.js"></script>
```
```js
const addons=[LondonWindows.create(T),LondonStreet.create(T),LondonKerbside.create(T)];
```
`pagehide` 里已有的 `a.dispose()` 循环即可释放。静态阴影图需在加入后 `R.shadowMap.needsUpdate=true`（`light()` 已经这样做）。

## 实测（Chrome for Testing 158，SwiftShader 软件渲染，Ubuntu 24.04）

`CHROME=$(which google-chrome) python3 london/tests/claude/render_verify.py`

- 单独渲染 A4：**10 次绘制，7672 三角形**（预算 ≤10 / ≤8000），与 `userData.budget` 一致。
- `dispose()` 后 GPU 几何从 49 降到 44（A4 自有 5 个几何），子节点清空，重复调用无报错；无新增纹理。
- 页面无 JS 错误。截图：`barrow-*`、`pillar-bench-*` 三时段近景，`overview-night.png`，`wide-390x844-night.png`。

`node --test london/tests/claude/kerbside.test.js`：预算、无灯光/循环/网络、落地高度、与既有物件的避让距离、dispose 幂等。

## 未测

无手机真机与 GPU 帧率数据；未跑 `export.cjs` GLB 导出（需 Codex 集成后一起导出）。

# London 3D · Antigravity 写实资产验收报告（A1–A3 / Issue #4 / PR #5）

本报告记录 `antigravity/london-windows` 分支下 **A1 橱窗陈列（`LondonWindows`）**、**A2 街道资产（`LondonStreet`）** 与 **A3 独立测试（`harness.html` + 自动化脚本）** 的实测渲染数据、资源释放校验、三时段近景与 `390×844` 远景截图，以及模拟器与真机测试范围区分。

## 1. 提交 SHA 与职责核对

- **基线提交（`codex/london-3d` 分叉点）**：`1170e8f892af97cc0414a3d047743c62dbebb185`
- **A1 · `london/addons/windows.js`**：`5a4f4f53cffad349b156c6efe0bd04900dbcec45`
- **A2 · `london/addons/street.js`**：`bd3edbe7e8bd597aa4687a7f8e1b0677a7b1837a`
- **A1/A2 视觉走查修正（消除橱窗火车与礼盒 Z 向重叠、校准夜间铸铁反照率）**：`1e32a4932862fb72220f71a687c30bb56301438e`
- **A3 · `london/tests/antigravity/` 与 `london/reports/antigravity/`**：本报告所在提交
- **文件职责边界**：仅修改 `london/addons/windows.js`、`london/addons/street.js`、`london/tests/antigravity/` 与 `london/reports/antigravity/`；未触碰 `london/index.html`、`london/export.cjs`、灯光、渲染器或原有手机分支。

## 2. 实际三角形、绘制次数与空间边界（Three.js r160）

通过 `node --test london/tests/antigravity/addons.test.js` 与 `python3 london/tests/antigravity/render_verify.py`（Playwright Chromium `159.0.8154.6` + SwiftShader WebGL2，`renderer.info.render` 主相机统计，未计入静态阴影预计算）实测结果一致：

| 模块 | 实际绘制次数（Draw Calls） | 预算上限 | 实际三角形数（Triangles） | 预算上限 | 空间边界与避让实测 |
| --- | --- | --- | --- | --- | --- |
| **A1 · `LondonWindows`**（6 橱窗） | **9** | `≤ 12` | **9,684** | `≤ 10,000` | `x = ±11.36`（深 `≤ 0.30m` 零越界），`z = 0, ±8`（宽 `≤ 1.80m` 零越界），`y ∈ [0.5000, 1.9440]`（`≤ 1.98m`），全部朝向中轴道路 |
| **A2 · `LondonStreet`**（12 站位） | **6** | `≤ 8` | **5,340** | `≤ 6,000` | 沿 `x = ±4.72`、`z = ±2, ±6, ±10`，底面 `y = 0.0500`，护柱与路缘积雪落于 `y = 0.1120`，`|x| ≤ 4.9700`（未侵入 `|x| ≥ 5.0` 车道），与全部灯柱和电话亭零碰撞 |
| **A1 + A2 合计** | **15** | `≤ 20` | **15,024** | `≤ 16,000` | 同步返回世界坐标 `THREE.Group`，无灯光、无渲染器、无独立循环 |

### 写实材质与贴图合规清单

- **倒角与造型**：火车车厢/车顶/底盘、礼盒与排水格栅外框均使用 44 三角面毫米级倒角盒；火车车轮使用显式轮缘 `LatheGeometry` + 实心轮轴；护柱使用维多利亚车削轮廓 + 撞击处裸铜磨损环。
- **物理材质区分**：彩漆、礼品纸、木底座与松枝为非金属（`metalness: 0.0–0.04`）；裸铜与铸铁为高金属度（`metalness: 0.80–0.88`）；积雪仅覆盖朝上表面（上半球面）且非纯白（`0xdde7f0` / `0xcfdbe6`，`roughness: 0.92`）；排水格栅潮湿区粗糙度降低（`roughness: 0.18–0.25`）。
- **贴图来源与授权**：全部使用模块内部程序化生成的 `64×64` `THREE.DataTexture` 粗糙度微颗粒贴图（远小于 1024 上限），零外部贴图、零联网依赖、原创 MIT/项目自有代码。

## 3. GPU 资源释放验证（`dispose()`）

在独立测试页 `london/tests/antigravity/harness.html` 中调用 `windowsGroup.dispose()` 与 `streetGroup.dispose()`（并重复调用验证幂等性）后，通过 `renderer.info.memory` 实测：

| 指标 | `dispose()` 前 | `dispose()` 后 | 释放量 | 结论 |
| --- | --- | --- | --- | --- |
| `renderer.info.memory.geometries` | `26` | `14`（测试壳自有） | **-12**（A1 7 个 + A2 5 个） | **PASS（零几何泄漏，未误删宿主资源）** |
| `renderer.info.memory.textures` | `7` | `1`（阴影贴图） | **-6**（A1 3 张 + A2 3 张程序化贴图） | **PASS（零贴图泄漏，未误删宿主资源）** |
| `windowsGroup.children.length` | `9` | `0` | `-9` | **PASS（幂等）** |
| `streetGroup.children.length` | `6` | `0` | `-6` | **PASS（幂等）** |

## 4. 三时段近景与 390×844 远景渲染截图

> 所有截图均在独立模拟测试页 `london/tests/antigravity/harness.html`（无主入口修改）中通过 Playwright Chromium SwiftShader WebGL2 离线渲染生成。

### 4.1 圣诞雪夜近景（Night · `900×600`）
![圣诞雪夜橱窗近景](closeup-night.png)

### 4.2 傍晚晚霞近景（Sunset · `900×600`）
![傍晚晚霞橱窗近景](closeup-sunset.png)

### 4.3 冬日白昼近景（Daylight · `900×600`）
![冬日白昼橱窗近景](closeup-daylight.png)

### 4.4 街道护柱、排水格栅与路缘积雪近景（Night · `900×600`）
![街道护柱与排水格栅近景](street-closeup-night.png)

### 4.5 移动端竖屏远景（`390×844` · Night）
![390x844 街道远景](wide-390x844-night.png)

## 5. 可重复运行命令

```bash
# 1. Node.js 几何预算、空间边界、避让、PBR 材质与 dispose 单元测试
node --test london/tests/antigravity/addons.test.js

# 2. Playwright WebGL2 离线渲染验收与截图生成（自动使用本地 Three.js r160，无外网请求）
python3 london/tests/antigravity/render_verify.py
```

## 6. 模拟器与真机测试区分

- **模拟器已测（本报告覆盖）**：
  - Ubuntu 24.04.5 LTS，Node.js `v22.23.5`（`2/2 PASS`）。
  - Playwright `Chromium 159.0.8154.6` + SwiftShader WebGL2 软件渲染，`900×600` 桌面近景三时段 + `390×844`（`DPR 2, is_mobile=true, has_touch=true`）模拟移动端竖屏远景；零控制台报错、零页面报错。
- **物理真机未测（原因与后续建议）**：
  - 当前云端沙盒无物理 iPhone / Android 设备，未在真机 GPU 上测得实机帧率、热节流与主场景高光环境贴图（IBL）下的金属反射观感。
  - 待 Codex 将 `LondonWindows` 与 `LondonStreet` 集成进 `london/index.html` 主场景并合并后，建议在 iOS Safari 与 Android Chrome 真机补充主场景合体后的帧率与视觉抽查。

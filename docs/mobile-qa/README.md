# 移动端 QA 自动化测试与验收报告（Issue #2 / PR #1）

本报告记录 `antigravity/mobile-qa` 分支对星光（`TreeSparks`）、摇动降雪（`TreeSnow`）、独立演示页（`tests/mobile-qa/demo.html`）以及基线 `index.html`（只读验收）的自动化测试命令、实际结果、模拟与真机差异及集成建议。

## 1. 测试基线与提交信息

- **协作基线（`codex/mobile-tree`）**：`c3e09405da7e1d5352c7a330e69dc9d57e030f0b`
- **P0 · 点灯连锁星光（`src/antigravity/sparks.js`）**：`f0f8c2ac03c5794e1921386a4670be2db0df62dc`
- **P1 · 摇一摇下雪（`src/antigravity/snow.js`）**：`d2a1b2a28ede73d4cfffd146ba651ce39eff15e9`
- **职责边界核对**：仅写入 `src/antigravity/`、`tests/mobile-qa/`、`docs/mobile-qa/`；未修改 `index.html`、音乐合成、分享协议或部署配置。

## 2. 测试环境

| 项目 | 版本 / 参数 |
| --- | --- |
| 操作系统 | Ubuntu 24.04.5 LTS (`Linux 6.18.65 x86_64`) |
| Node.js 运行时 | `v22.23.5`（内置 `node:test`，零第三方依赖） |
| 浏览器引擎 1（iOS Safari 模拟） | Playwright `WebKit 27.2` · `390×844`（竖屏）/ `844×390`（横屏）· `DPR 3` · `hasTouch=true` |
| 浏览器引擎 2（Android Chrome 模拟） | Playwright `Chromium 159.0.8154.6` · `412×915`（竖屏）/ `915×412`（横屏）· `DPR 2.625` · `hasTouch=true` |
| 浏览器引擎 3（微信内置浏览器模拟） | Playwright `Chromium 159.0.8154.6`（`MicroMessenger/8.0.54` UA）· `390×844` / `844×390` · `DPR 3` · `hasTouch=true` |

## 3. 可重复运行命令与实际输出

### 3.1 模块契约与边界单元测试（零依赖 Node）

```bash
node --test tests/mobile-qa/modules.test.js
```

实际结果（`9/9 PASS`）：

```text
# tests 9
# pass 9
# fail 0
# duration_ms 155.14
```

覆盖项：
1. `TreeSparks.create()` 返回 `{ emit, draw, reset }`，无内部定时器或 `requestAnimationFrame`。
2. 每次点击在点击处生成 `6–10` 个可打印 ASCII 光点，严格 `ctx.save()` / `ctx.restore()` 还原画布状态。
3. 每第 8 次点击（含隐式计数与显式 `count` 参数）额外从树顶 `(540, 200)` 喷出 32 颗金色 ASCII 星雨。
4. 连续快速点击 40 次总粒子数严格 `<= 96`，且在 `2.4s` 内全部消散归零。
5. `reduceMotion = true` 时仅绘制短暂静态亮星（帧间坐标零位移、`< 0.8s` 消散），`reset()` 重播后零残留。
6. `TreeSnow.create()` 返回 `{ trigger, draw, reset, enableShake, dispose }`，手动 `trigger()` 始终可用，雪花上限 `<= 80` 片，`5.0s` 内完全结束。
7. `reduceMotion = true` 时禁用雪花垂直下落与水平飘动（帧间 `dx = 0, dy = 0`）。
8. `enableShake()` 支持 iOS `DeviceMotionEvent.requestPermission()` 授权（`'granted'` -> `true`）、拒绝/异常（`'denied'` / `NotAllowedError` -> `false`）、Android 无弹窗路径（`true`）与无传感器/非安全上下文降级（`false`）。
9. 摇动触发 `2000ms` 冷却防抖；并发及重复调用 `enableShake()` 仅注册一次 `devicemotion` 监听；`dispose()` 完整移除监听并清空状态；传感器数据仅用瞬时标量本地计算，无持久化或网络传输。

### 3.2 移动端多引擎浏览器 E2E 与 `AGENTS.md` 必测场景回归

```bash
python3 tests/mobile-qa/browser_e2e.py
```

本地手动打开独立演示页命令：

```bash
python3 -m http.server 8000
# 浏览器访问 http://127.0.0.1:8000/tests/mobile-qa/demo.html
```

实际结果（`23/23 PASS`，涵盖 WebKit 27.2 与 Chromium 159.0.8154.6）：

| 测试对象 | 步骤 | 预期表现 | 实际表现 |
| --- | --- | --- | --- |
| `demo.html`（WebKit & Chromium） | 横向拖动模拟树画布，再单次点按树身 | 横滑仅旋转树身不加灯；单点挂 1 盏灯并产生 6–10 个 ASCII 星光 | `PASS`（横滑 `lights=0`，单点 `6..10` 个星光） |
| `demo.html`（WebKit & Chromium） | 累计点按至第 8 次、继续连续点按至第 40 次，再推进 `2.4s` | 第 8 次在 `(540,200)` 触发金色星雨；40 次保留最近 32 盏灯、粒子峰值 `<= 96`、`2.4s` 清零 | `PASS`（第 8 次 `38..42` 绘制、40 次 `lights=32`、峰值 `96`、`2.4s` 后 `0`） |
| `demo.html`（WebKit & Chromium） | 点击独立“启用摇一摇”按钮两次、注入摇动、`1.5s` 内再摇、`2.1s` 后再摇、点击“重播”与“清理监听” | 仅绑定 1 个监听；`1.5s` 内冷却拦截、`2.1s` 恢复触发；重播零残留；`dispose` 后监听数为 `0` | `PASS`（`listeners: 1 -> 0`，冷却 `2s` 生效，重播零残留） |
| `demo.html`（WebKit & Chromium） | 开启 `prefers-reduced-motion: reduce` 并模拟拒绝授权、Android 无弹窗与无传感器 | 减少动态效果自动同步且粒子静止；拒绝/无传感器返回 `false` 且手动降雪（80 片，`5s` 结束）仍可用 | `PASS`（`denied=false, android=true, noSensor=false`，手动降雪正常） |
| `index.html`（iOS Safari / Android Chrome / 微信模拟） | 页面加载后首次点按画布；检查竖屏与横屏控件尺寸及布局 | 首次点按仅开机（`lights=0`），按钮高度 `>= 44px`；横屏矮视口 `#play` 自动切换右侧纵向排列 | `PASS`（开机 `lights=0`，按钮高 `44px`，横屏 `flexDirection=column`） |
| `index.html`（三端模拟） | 横滑转树、点按 8 次、连续点按 40 次、切换静音/音量、模拟切后台再切回、点击 Replay | 横滑不加灯；第 8 次显示 `★ Merry Christmas!`；40 次保留 32 盏；切后台时间轴顺延暂停；重播全部清空 | `PASS`（`40 -> 32` 盏，`t0` 顺延补偿，重播复位 `0/8`） |
| `index.html`（三端模拟） | 依次验证原生 `navigator.share`、用户取消（`AbortError`）、无面板复制剪贴板、剪贴板失败弹窗，以及好友打开 `#lights=` 链接开机 | 取消原生分享不写剪贴板；降级依次复制/弹窗；`#lights=` 开机恢复精确坐标且不含旋转、颜色、声音设置 | `PASS`（32 组坐标精确编码与恢复，无额外状态泄漏） |

## 4. 模拟器与真机差异及未测项说明

以下能力在自动化环境中通过浏览器引擎模拟与接口注入完成验证，**尚未在物理手机与线上 HTTPS 页面实测**（原因：当前执行环境为远程无头 Linux 云端沙盒，无物理 iPhone / Android 设备及蜂窝/微信客户端连接）：

1. **物理加速度计与 iOS 系统授权弹窗（真机待测）**：
   - 模拟测试通过覆写 `window.DeviceMotionEvent.requestPermission` 与派发合成 `devicemotion` 事件验证了状态机、阈值与 2 秒冷却。
   - 真机差异：iOS Safari 仅在 **HTTPS 安全上下文** 且由真实用户手势触发时弹出系统“动作与方向访问”对话框；同一站点会话拒绝后再次请求会被 Safari 直接静默返回 `'denied'`，需引导用户手动降雪或重开页面；不同机型陀螺仪/重力滤波存在细微噪声差异。
2. **系统级原生分享面板与双机微信互发（真机待测 · `AGENTS.md` 必测场景 #1, #4, #5）**：
   - 模拟测试通过注入 `navigator.share` / `AbortError` / `navigator.clipboard` 验证了调用分支。
   - 真机差异：系统分享面板需在手机可访问的 HTTPS 测试页调起；微信内置浏览器通常无 `navigator.share` 且部分机型剪贴板权限受限，将走复制或 `prompt` 手动复制分支；发布前需由 Tony 在 GitHub Pages 部署后用两台真机互发确认聊天软件不截断 `#lights=` 片段。
3. **iOS 物理静音拨片与音频中断恢复（真机待测 · `AGENTS.md` 必测场景 #2）**：
   - Web Audio API 在 iOS Safari 下受机身物理静音键控制（静音拨片开启时即使页面 `Sound on` 亦无声，属 iOS 系统规范）；来电或锁屏唤醒可能触发 WebKit 特有的 `AudioContext.state === 'interrupted'` 状态。

## 5. 交接给 Codex 的集成说明与范围外观察（只读，未改 `index.html`）

### 5.1 `TreeSparks` 与 `TreeSnow` 接入接口

```html
<script src="src/antigravity/sparks.js"></script>
<script src="src/antigravity/snow.js"></script>
```

- `const sparks = window.TreeSparks.create();`
  - 点灯时调用：`sparks.emit({ x, y, count: taps });`（`count` 传入累计点灯次数 `taps`，每第 8 次自动在 `(540, 200)` 叠加金色星雨）。
  - 主循环已设置 `ctx.setTransform(DPR, 0, 0, DPR, 0, DY * DPR)` 的场景坐标系内调用：`sparks.draw(ctx, dt, reduce.matches);`（`dt` 单位秒）。
  - `resetGift()` / `replay()` 中调用：`sparks.reset();`。
- `const snow = window.TreeSnow.create();`
  - 手动下雪按钮：`snow.trigger();`。
  - 独立摇一摇授权按钮：`const enabled = await snow.enableShake();`。
  - 主循环场景坐标系内调用：`snow.draw(ctx, dt, reduce.matches);`。
  - 重播清空当前雪花：`snow.reset();`；组件卸载或停用摇动监听：`snow.dispose();`。

### 5.2 `index.html` 范围外观察与改进建议（供 Codex 集成时参考）

1. **`#lights=` 链接开机恢复时的庆祝动画时机**（`index.html` 第 892–900、959–966 行）：
   - **现象**：`powerOn()` 在设置 `running = true` 前循环调用 `light(x, y)` 恢复 URL 中的灯位。若好友打开恰好含 8/16/24/32 盏灯的分享链接，开机瞬间（1984 黑白启动阶段 `t = 0`）会立即触发庆祝特效。
   - **建议**：Codex 在将原有 `burst` 替换为 `sparks.emit({ x, y, count: taps })` 时，可在 `light(x, y)` 中判断 `if (running) sparks.emit({ x, y, count: taps });`，使 URL 初始恢复仅静默挂灯并同步 `taps` 计数，用户后续真实点按再触发连锁星光与第 8 次树顶金色星雨。
2. **iOS Safari 锁屏/来电切回后的 Web Audio 恢复**（`index.html` 第 896、985–988 行）：
   - **现象**：iOS Safari 从锁屏或语音通话切回时，`visibilitychange` 非用户手势回调中的 `Snd.ctx.resume()` 可能无法解除 `'interrupted'` 状态，随后点树时 `Snd.ctx.state === 'running'` 为假导致八音盒音符静默。
   - **建议**：在用户点树手势 `light(x, y)` 内若 `Snd.on && Snd.ctx && Snd.ctx.state !== 'running'`，可顺带调用一次 `Snd.ctx.resume()` 借用户触控手势唤醒音频上下文。

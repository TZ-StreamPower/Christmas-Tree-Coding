# Winter Post · 是否值得切换渲染管线

基线 main e563713。保留线上代码。本轮限定 Peter Robinson 单角，实验不改 whitebox 或 london。首选保留 Web 分享，先解决模型与美术问题。只有同设备数据说明渲染路径无法满足目标，才考虑原生第二客户端。

## 诊断

- whitebox/index.html 的 WebGLRenderer 已使用 GPU 接口。sun.shadow.autoUpdate=false，切换光照、剖切或加载树时更新。路面灯池和泛光属于着色器近似。未见全景环境贴图。不同阴影更新、反射、曝光、采样与编码路径会改变成本。
- oxford() 的三层侧窗主要由平面玻璃盒构成，主立面柱廊和铜屋面有独立结构，侧窗缺窗套、凹口与滴水。贴面和轮廓需要直接改资产。人物在 poseCrowd() 路径复用简化球体，换语言不会改变比例、拓扑、皮肤权重和步态。
- 可复用 GLB 静态街景、几何生成规则、材质色板、镜头、灯光和角色参考。原生端需适配或重做程序材质、粒子、动画混合、剖切、触控、文件导出及分享。现有静态 GLB 不携带上述交互。Apple Metal 与 Android 图形后端分开评估。

## 复现

在干净工作树的仓库根目录执行。Node 22+，three 固定 r160。所有生成物留在本地。

```sh
npm install --no-save --package-lock=false three@0.160.0 pngjs@7
cd compare
node extract.cjs
node inspect.cjs
node review.cjs
python3 -m http.server 8035 --bind 127.0.0.1
```

提取自 oxford(1,-1)，在合批前取得世界坐标，223 个构件，7450 三角形，804600 字节。corner.bin 为小端 float32，非索引，每顶点 9 个数，位置 xyz、法线 xyz、线性 RGB。基线 SHA256 d09fdac4443220e25e2533e18ae192d265fb936a7471b7c4dac094ad465051a6。提取器使用仓库内测试桩，省略招牌文字、纹理和周边建筑，不能处理任意不可信脚本。

### 先看光影

打开 Oxford-Compare.html。两个 PNG 都用 Node CPU 离线光栅化。左边为方向光，右边增加软阴影采样、冷暖变化及屏幕空间遮蔽近似。固定网格与机位。该组合只展示艺术方向，不比较语言速度，也不是正式页面截图。已生成并检查两张图，已做 HTML 内脚本语法检查。

### 再测后端

浏览器打开 http://127.0.0.1:8035/web.html 。另一个终端在同一台 Mac 的 compare 目录运行以下原生程序。它是 C++17 / Objective-C++ 外壳加 Metal 着色器，需要 macOS SDK 和 Metal GPU。

```sh
xcrun clang++ -std=c++17 -O3 -fobjc-arc native.mm -framework Foundation -framework Metal -o corner
./corner corner.bin
```

控制变量为同一个 corner.bin、720×1080、同一正交相机、无 MSAA、单次绘制、线性漫反射及相同 gamma。WebGL2 路径直接绑定顶点以移除 Three.js 场景图成本。原生输出 metal.ppm。先核对轮廓、材质和投影，再记录数字。单角未包含整街 CPU 更新、粒子、透明贴图、视频编码及 4K 导出。不能推断完整游戏或创作 token 效率。

每端预热 30 帧，收集 300 次 CPU 提交至等待完成的耗时。Web 使用 gl.finish，Metal 使用 waitUntilCompleted。Web 有浏览器调度与默认帧缓冲开销，原生离屏。计时不含屏幕显示、网络、初始化和编码。记录同机、同电源策略、同温度、前台、各三轮交替运行的中位数与 p95。精度不足或浏览器量化至零时不算倍数。Windows 当前没有 Metal，两个 GPU 项都未计时。端到端导出若要比较，固定帧数、分辨率、读回和同一编码预设，另开记录。

| 路径 | 输入 | 当前状态 |
|---|---|---|
| JS CPU 左右光影 | corner.bin | 通过，供视觉诊断 |
| WebGL2 | corner.bin | 源码就绪，未实测 |
| C++ / Metal | corner.bin | 源码就绪，未编译运行 |
| Claude 细化 | detail.bin | 待提交 |

## 决策与收尾

Codex 负责提取器、对照脚本、相机、两端渲染、结果汇总。Claude 只改 claude 子目录，见 CLAUDE.md。仅本轮样本解冻。收到后 Codex 用相同两端跑 detail.bin，区分几何增益和渲染增益。比较创作效率须使用同一模型、输入、时限、工具、token 计量和独立评分人，不能直接拿两名开发者交付作对照。

手机 URL 分享为主要交付。先在相同构图下评审轮廓、节点细节、材质层次和可读性，确认真机 30 fps 目标与 33.3 ms 帧预算。若只剩离线高质量出片需求，保留网页，另接 Blender 或原生出片。没有性能证据前不替换生产客户端。

参考 [WebGL](https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API)、[Metal C++](https://developer.apple.com/metal/cpp/)、[Android Vulkan](https://developer.android.com/games/develop/vulkan/overview)。

## 第二轮 · Codex 与 Claude 合体验收

沿用上面的依赖，在 compare 下运行。Codex 维护提取、光照、后端与验收。Claude 仅维护 claude/ 下的立面构件，接口见 CLAUDE.md。共同起点 a64f8a6。先检查 Claude 分支差异及依赖，再在实验分支合入通过审阅的文件。保持 main、树、相机及线上分享不变。

```sh
node studio.cjs
node reference.cjs corner
c++ -O2 -std=c++17 raster.cpp -o raster
./raster corner.bin cpu.ppm
node reference.cjs corner cpu.ppm
```

打开 Oxford-Studio.html。拖动分隔线比较基础光与五种设置。finish.cjs 沿用固定正交投影，按颜色推断材质，近似石材分缝、铜屋面、窗帘和室内光。雪夜只研究灯色。没有接入粒子或室内几何。这组 CPU 图像用于选美术方向，不能作为 GPU 性能或画质证据。

审阅并接入 Claude 模块后执行 node studio.cjs --detail。此时左右切换为同一光照下的原版与精雕版。缺少模块或模型哈希未变化会失败，失败时勿使用先前的 HTML。对照检查屋顶剪影、窗套厚度、侧窗重复、首层进深、遮挡与新增面数。另跑 node reference.cjs detail，后端改用 detail.bin 和 web.html?asset=detail。保留两套独立输出。

WebGL 页面完成采样后下载 web.ppm 到本目录，Metal 程序生成 metal.ppm。执行 node reference.cjs corner cpu.ppm web.ppm metal.ppm。每帧独立对比 JS 参考，RGB 平均绝对误差不超过 1.5，任一通道误差大于 8 的像素不超过 1%。同设备同设置记录时间，下载和读回不计入绘制采样。比较通过只代表基础着色一致。

本轮本地记录为基线覆盖 297276 像素，参考自身误差 0，空白帧被拒绝。五张图和滑杆通过 Node 脚本测试。C++、浏览器 GPU 读回、Metal 和实机帧率仍需独立实测。

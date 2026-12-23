# London Realism

写实重建 Oxford Street、Regent Street 与 Oxford Circus。独立于仓库中其余 HTML 作品，不复用其模型、主题或美术，只继承建筑研究。

![Oxford Circus](renders/day/hero.jpg)

Blender 5.3.1（`bpy`）程序化建模，Cycles 路径追踪，只用 CPU。每栋楼按真实轮廓落位，立面逐开间生成。

## 分区

|分区|内容|
|---|---|
|`circus`|Oxford Circus 四座弧形转角楼、地铁站、路口与半径 310 m 内的街区|
|`quadrant`|Regent Street 弧形段 The Quadrant|
|`selfridges`|Oxford Street 西段与 Selfridges|

三个分区各自成场景，没有连成一条可以走通的街。

## 哪些是真实数据，哪些是推定

|项目|依据|
|---|---|
|建筑轮廓、道路中心线、街道设施|地图数据，Overture Maps 2026-12-16.0 / OpenStreetMap|
|地标立面的层高、开间、构件|从照片量取，见下表|
|其余建筑的立面|按街道选取的通用样式，**不是该楼的真实外观**。层数取自地图，缺失时估计|
|店名、橱窗、室内、行人、车流|虚构或通用陈设|
|建筑背面、院落、屋顶设备|推定|

2771 栋建筑里只有 78 栋带地图高度。模型只在伦敦时装学院的板楼（60 m 与 73 m）上直接采用，并用照片核对过；其余建筑没有用它们作输入。地标高度用 `src/height_checks.py` 对照照片检验：

|地标|模型|照片反算|
|---|---|---|
|Oxford Circus 转角楼，柱头顶|16.65 m|16.4–18.8 m|
|The Quadrant，墙顶线脚|19.1 m|18.2–20.0 m|
|Selfridges，柱头顶|16.1 m|约 15–17 m，随开间假设变动|

Selfridges 模型女儿墙高 20.75 m，地图数据记为 18.2 m，两者没有完全对上。

## 运行

需要 Python 3.13 和约 15 GB 内存。一次只渲染一个场景，三个同时加载会耗尽内存。

```bash
pip install bpy==5.3.1 numpy scipy shapely mapbox_earcut opencv-python-headless pillow pyproj pyarrow
```

```bash
python src/fetch_textures.py
```

```bash
src/render_all.sh python /tmp/london
```

单个镜头：

```bash
python src/scene.py hero --zone circus --w 1920 --h 1080 --spp 40 --rot 60
```

雨后黄昏的材质在建模时写入，要用 `--wet .8 --dusk 1` 重新生成场景，不能只换天空。镜头列表在 `src/scene.py` 的 `SHOTS`。

把建好的场景打包成可以单独打开的 `.blend`（贴图、天空和机位都在文件里，用 Blender 5.3 或更新版本打开，拖动时间轴切换机位）：

```bash
python src/pack_scene.py /tmp/london/circus.blend london-circus.blend circus
```

Windows 上不想手动操作 Blender 时，把 `windows/` 里的两个文件和 `london-*.blend` 放在同一个文件夹，双击 `render_all_views.bat`，会渲染全部机位到 `renders/`。

## 浏览器漫游版

`web/viewer/` 是可以在电脑和手机浏览器里走动的版本，三个分区各有白天和黄昏两种光线。渲染器用原生 WebGL2 写成，第三方代码只有 meshoptimizer 的解码器（MIT）；颜色、环境光和室内灯光从 Blender 场景烘焙而来。

- 拖动转视角，点地面走过去，W A S D 或方向键走动，Shift 加速，滚轮或双指变焦。
- 它是实时画面，没有 Cycles 的完整光线追踪，画质低于 `renders/` 里的终稿。
- 行人和车辆会动。行人是纯白抽象小人：32 种体型和衣形，每人只有头、躯干、四肢几个切面体块（`web/m1_movers.py` 的 `figure`），骨骼取自 `assets/people_rig.npz`。每人 16 根骨骼，步态按标准关节角曲线计算，脚步由走过的距离驱动，着地的脚平均滑动约 0.05 m/s。车辆靠左行驶、跟车、刹车亮灯，遇到行人或镜头会停下。
- 牛津圆环的红绿灯 80 秒一轮：摄政街放行、牛津街放行、全向行人过街（含对角线）。信号配时是按常见做法设定的，不是实测值；
- 小汽车和出租车会转弯：牛津圆环六个方向，另有公爵街、奥查德街、北奥德利街、萨克维尔街和玻璃屋街的进出口。转弯前打转向灯、减速，让对向车和行人，再并入车流。哪些方向允许转弯没有逐条核对现实的交通管制。公交车只直行。
- 对向车道的间距在窄处约为 2.6–2.8 m，两辆公交车会车时车身不重叠。
- 空格键或“更多”菜单可以暂停。系统设置了“减少动态效果”时，默认是暂停状态。

数据包约 77 MB，不放在仓库里，用三个 `.blend` 重建（需要 Node 22，以及装有 bpy、embreex、scipy、shapely、opencv 的 Python；内存 16 GB）：

```bash
mkdir -p /tmp/web && (cd /tmp/web && npm i meshoptimizer@1.3.0) && PY=python3 web/build.sh /tmp/london /tmp/web web/viewer/data
```

然后在 `web/viewer/` 下启动任意静态文件服务器打开 `index.html`。

## 目录

- `geo/` 地图数据。米制，原点在 Oxford Circus 中心，x 向东，y 向北。由 `src/fetch_geo.py` 生成。
- `references/research/` 从提交 `d61431a` 继承的建筑研究。
- `references/L-series/` L01–L11 原图。
- `references/streetview/` 补充的 52 张街景照片，附坐标、作者与授权。
- `references/CREDITS.md` 全部照片署名。
- `assets/people.npz` 行人网格，`assets/people_rig.npz` 带骨骼的行人，都由 `src/humans.py` 生成。
- `renders/` 渲染结果。
- `web/` 浏览器漫游版的构建脚本和查看器。

## 授权

- 地图数据：© OpenStreetMap 贡献者，[ODbL](https://opendatacommons.org/licenses/odbl/)，经 Overture Maps 发布。
- 贴图与天空：[Poly Haven](https://polyhaven.com)，CC0。
- 行人：基于 [MakeHuman](https://github.com/makehumancommunity/makehuman) 的 CC0 网格重新着装和摆姿势。
- 参考照片：CC BY、CC BY-SA 或公有领域，逐张列于 `references/CREDITS.md`。没有用作贴图。

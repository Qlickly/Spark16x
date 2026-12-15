# Spark16x 工具说明

以下命令从技能自身目录运行。实际作品的输入输出放入自己的工作区。用 Python、Pillow、NumPy 和 SciPy 离线工作，初次运行见 [独立上手](start.md)。`proof.py` 和 `compare.py` 默认独立运行。给 `proof.py` 显式传入 `--crosscheck-grid` 才会额外调用本地同级的 `pixel-art/tools/grid.py` 交叉核对文本矩阵，仅在该渲染器已安装且可信时使用。`--preview 16` 可同时导出无辅助标记的 16 倍图，支持 1 至 64 的整数倍率。

## 制作循环

从[动画课](motion.md)选择固定区、动势、节奏。先用自己的文本点阵或 PNG 作为基准。制作另一种速度时复制 JSON，只改时间。以下命令在技能目录执行，工作文件使用新目录。

```sh
python -I -B -X utf8 tools/animate.py examples/loops/vial_spark.json --out work/v7/vial
python -I -B -X utf8 tools/animate.py examples/loops/flame.json --scale 16 --out work/v7/flame
python -I -B -X utf8 tools/animate.py examples/loops/water.json --scale 5 --tile --out work/v7/water
python -I -B -X utf8 tools/animate.py examples/loops/burst.json --out work/v7/burst
python -I -B -X utf8 tools/animate.py examples/loops/relay_pulse.json --out work/v7/relay
python -I -B -X utf8 tools/animate.py examples/loops/crystal_glint.json --out work/v7/crystal
python -I -B -X utf8 tools/animate.py examples/loops/greenhouse.json --out work/v7/garden
python -I -B -X utf8 tools/collection.py --strip work/v7/vial/vial_spark.png
```

### 写可编辑动画

- `frames` 是存储格数组，顺序决定竖条里的位置。每格可填相对 JSON 的 `.txt` 或 16×16 PNG 路径。也可用 `base` 指定一张[原生文本点阵](../examples/night_vial.txt)，每格填若干 `[x,y,"色号串"]`。色号串从左上角为 (0,0) 的指定位置向右写，句点擦除，`[]` 直接使用底稿。**每格都从同一份底稿起算**。一帧内同一格写两次会报错。全透明帧可以表达断电、停顿、粒子消失。
- `mask` 可选，用于对照 `base` 约束每个存储格，包括未播放的格。实心可改，透明保护，掩码至少保留一处固定与一处可改。见 [育苗罩](../examples/loops/greenhouse.json)。源稿外层仅使用 `base`、`mask`、`frames`、`animation`。交付时保留 JSON 和所有相关底稿、掩码、单帧路径。
- `animation` 为写入 `.png.mcmeta` 的动画对象。`frametime` 默认 1，`frames` 省略或为空时按从上到下播放。显式序列中的数字为从 0 开始的存储格编号，`{"index":2,"time":5}` 表示该步用第 2 号格、停 5 tick。例 `{"frametime":2,"frames":[0,1,{"index":2,"time":5},1]}` 合计 11 tick。硬边稿默认关闭 `interpolate`。开启时保留标记，GIF 和审图仅显示作者绘制的步骤，混色需在目标客户端查看。
- 输出采用输入源稿名。`.png` 和 `.png.mcmeta` 同目录同名配套使用。`.gif` 循环预览按每 tick 50 ms 计，最近邻放大，`--scale 1` 看原尺寸，`--tile` 只将 GIF 铺成 3×3。先验证透明、颜色与时间再写出。相邻同画面可在 GIF 合并，元数据保留每一步。工具适合短循环，2 至 512 个存储格、最多 512 步、硬边透明、至多 255 种播放可见色。缩小倍率可降低预览开销。已有输出请换目录。
- `_proof.png` 按播放顺序显示每一步。左上是步骤号、`#` 存储格编号和持续 tick，右侧为深浅底 1×，下方黄格表示与下一步的差异，末格 `WRAP` 与第一步比较。先检查锚点是否移动，再看两端速度、色簇和负形。
- `_check.json` 中 `timeline` 为完整 `[索引,时长]`，`states` 为去重后的可见画面数，`unused` 为闲置索引，`transitions` 最后一项是环回。`holds` 记录与后一步画面相同的步骤下标，从 0 起，含首尾。单步长时间停留直接读 `timeline`。`peak_alpha_change` 统计有无覆盖的切换格数。高数值需要结合题材，爆闪可以故意跳变，慢呼吸要查亮区是否跳位。

## 原生源稿

UTF-8 文本。每个调色板键为一个非空白字符，颜色为六位 RGB，尾部可附备注。单独一行 `---` 后恰好 16 行，每行 16 个符号。`.` 为透明格。参考 [红烧盖饭源稿](../examples/braised_rice.txt)。

```sh
python -I -B -X utf8 tools/proof.py examples/braised_rice.txt --kind food --out work/rice/v01
```

输入也可以是原生 16×16 单帧 PNG。输出同名 PNG、`_proof.png` 审图和 `_check.json` 记录。不同版本分目录，已有成品受到覆盖保护。坐标从左上角 (0,0) 向右、向下增加，行列范围含首尾。原始文件尺寸、点阵宽度、符号、半透明、空白、指定色数及锁定轮廓不符会终止导出。审图结果的几何偏差先定位，再结合造型判断。

### 从剪影转到三阶和成稿

复制入选源稿到两个新文件，逐行替换前景字符，保留句点的位置和数量。给第一份配三阶，第二份从已通过的三阶副本继续上色。两次都以最初的剪影做 `--lock`。报告 `[x,y]` 时，在 `---` 下一行从 y=0 开始计数，每行第一个字符是 x=0。先对照同一行首尾和所有内部空隙。行长错误先修宽度，位置报错单独对照对应格，最后还要在小图上判断明暗和材料。示例见 [留声机和蓝釉壶](start.md)。

### 把编辑范围写成逐格约束

局部返工使用 `--edit-only 原稿 掩码`。先按委托画掩码并保留它，再做修改。与原稿同坐标的 16×16 掩码里，实色表示可改，透明表示保护。颜色本身任意，黑色也算实色。空白、全实心和半透明掩码会被拒绝。`--body` 只是形体检查的选区。

- 只换灯芯颜色、保留外形和孔洞时，同时用 `--lock 原稿`。两项分别核对轮廓和编辑范围。允许叶片在选区内长出时，保留 `--edit-only`，按需要去掉 `--lock`。
- 透明格下隐藏的 RGB 略过。指定 `--bg` 时，物品按同一背景色区分前景，掩码仍按透明度解释。平铺图的背景参与纹理检查。
- 越界会在写文件前列出 `[x,y]`。只修改原稿某处时，先复制调色板字符再改颜色，避免同一字符在别处也变色。`_check.json` 的 `edit_only` 给出可改格数、实际变化格数及增删改色坐标。变化为零时还要确认委托要求的效果确实出现。

```sh
python -I -B -X utf8 tools/proof.py examples/garden/bloom.txt --edit-only examples/garden/sprout.txt examples/garden/growth_mask.txt --lock examples/garden/dome_wide.txt --form --out work/garden/bloom
```

## 按题材选检查

- `--kind item` 默认物品。`--kind food` 食物，采用同一工具，额外走食物审图步骤。`--kind tile` 方块，审图中间改为 3×3 平铺。左右、上下跨边差异与内部相邻列或行差异中位数并列，用来选检查位置。固定砖缝可能有意明显，周期性必须看图。
- `--axis 7.5 0 7.5 15` 纵向镜像。斜轴例 `--axis 11 3 7 8`。传两个不同的网格点，可含半格。轴线为红线，橙框标出镜像位置缺少对应前景的格。斜线反射四舍到最近格会有栅格误差，核对两端形状与分量，再决定哪些格要改。
- `--rows 7 12` 限制结构检查的行。`--body body.txt` 以独立透明掩码限定主体，例如只画果体或伞布。掩码是预期占位，青框会标出实际图中缺失的格。只有掩码内实际存在的格参与镜像和长边分析。掩码须与图标同画布同坐标，在设计阶段先独立画出检查区域，再和成稿比较。
- `--rails 0 10 5 7` 用于沿 X 单调延伸且上下外轮廓平行的物体。对第 0 至 10 列，取上边缘的 y 与右移 5 列后的下边缘 y，预期差 7 格。`offset_errors` 为实际差值减预期差值，缺列用 null。红框标出有偏差的下边缘。两边一起弯曲时差值依旧可能恒定，仍要看直线步长。
- `--lock shape.txt` 上色时锁定已经选定的完整剪影。一格差异也返回具体位置。主体外添加火花等效果时保留无特效底稿，单独检查装饰前后差异。
- `--bg 2B211B` 合成指定纯色并导出 RGB，按色差计算前景，背景色应专用。平铺模式视背景为材质一部分。`--max-colors 8` 仅在用户指定时使用，RGB 包含背景色，透明版忽略透明色。
- `islands8` 按八邻域统计可见区域面积，`groups4` 按四邻域统计区域个数。`enclosed_clear_xy` 列出封闭的透明点，`single_color_xy` 标出八邻域里没有同色邻居的位置。先检查高反差的点，留住必要的果籽、铆钉或反光。`bounds` 为含右、下末端格的实际前景范围。

## 比稿与形体诊断

`compare.py` 接受 2 至 4 份 PNG 或源稿。按参数顺序标 A、B、C、D。图板隐藏文件名，列出深浅背景原尺寸、轮廓、简化明暗、镜像和原色。单色草图在左栏统一以深色和浅色墨展示，避免草稿本身的颜色影响选择。右侧原色栏和源文件保持原色。不同稿件的剪影比较基于相同画布坐标。图板上的 `Ink` 是前景格数，`4-way` 与 `8-way` 是两种邻接规则下的连通块数，`Gap cells` 是封闭透明格总数。八邻域多块时以暖色提示，先辨明是附件悬空还是刻意分离的粒子。若四邻域多块、八邻域一块，检查仅靠格角相接处是否站得住。JSON 中 `islands8` 列出各块面积，`enclosed_clear_xy` 提供孔内坐标。`shape_delta_vs_a` 记录和 A 不同的格数。裁掉空白后形状相同的稿子会标注平移，平移和纯换色只适合比较构图与配色。命令行会打印标签与文件的对应表，别用文件名暗示选稿结果。实底物品给 `--bg` 指定一致的背景颜色。纯图案或半透明帧另走专用流程。

```sh
python -I -B -X utf8 tools/compare.py examples/dawn_helm.txt examples/form/dawn_helm.txt --out work/helmet.png
python -I -B -X utf8 tools/proof.py examples/form/wayfarer_bag.txt --axis 7.5 1 7.5 13 --form --out work/bag
```

### 成套和状态图一起看

`--lineup` 按传入顺序并排放 2 至 9 张，每张保持原始边距和位置。先看深浅底 1× 和 2×，再看 4× 原色、灰度与剪影。灰度使用同一换算，保留不同物品的亮度差。单色稿也按原色展示，末行统一剪影。图板模拟同尺寸相邻物品，游戏内渲染另行记录。与匿名选稿、差异和改格上限分开调用。

```sh
python -I -B -X utf8 tools/compare.py examples/garden/packet_paper.txt examples/garden/can_plain.txt examples/garden/sprout.txt examples/garden/bud.txt examples/garden/bloom.txt --lineup --out work/garden/set.png
python -I -B -X utf8 tools/collection.py --find "园艺种子袋、洒水壶和玻璃育苗罩" --all-matches
```

### 先选稿，再检查改了哪几格

`--blind 对应表.json` 把 2 至 4 稿打乱，裁掉图板的诊断栏，终端只输出字母。先看缩略图，记下首选和具体误读，再单独打开对应表。对应表保留传入的路径，同名文件可来自不同目录。对外展示只给图板。随机顺序有时与输入相同。复盘保留这次的图板和对应表。

`--diff` 按输入顺序逐张对照 A。右栏绿格为新增、红格为删除、黄格为改色。`changes` 按 `added`、`removed`、`recolored` 分别给出从零开始的 `[x,y]`，`changed_vs_a` 是三者总和。透明处隐藏的 RGB 略过。`--max-changes N` 同时开启差异显示，每稿相对 A 最多改 N 格，越界时终止输出。挪动一个孤点通常计两格。匿名与差异检查分开执行。全局换色或大形返工直接用 `--diff`，保留指定剪影另用 `proof.py --lock`。

```sh
python -I -B -X utf8 tools/compare.py examples/polish/horn.txt examples/form/brass_gramophone.txt --blind work/tune/key.json --out work/tune/blind.png
python -I -B -X utf8 tools/compare.py examples/polish/horn.txt examples/form/brass_gramophone.txt --max-changes 4 --out work/tune/delta.png
```

### 形体图

`proof.py --form` 额外输出 `_form.png` 和 JSON 中的 `form`。`whole` 统计全部前景，使用 `--body` 或 `--rows` 且选区不同时附 `body`。辅助图从左至右依次看以下位置。

1. **剪影厚度**。浅色为主体，棕色为中心点周围 3×3 都实心的格。`solid_core` 是这些格的数量，`core_pct` 为相对该前景的比例。`widths` 给每行最左到最右的外跨度，`row_ink` 是实际占用格数，`widest_solid_run` 是最长连续几行完全填满该图最宽一行的宽度。`box_fill_pct` 是占外接框的面积百分比。
2. **位置和反差**。十字标画布中心，红圈为前景面积中心，蓝圈为对深底、黄圈为对浅底的灰度反差中心。反差为零时记为 null。它们用来找可能的主次偏移。RGB 成品在假想换底时用 `--bg` 指定的色键分离主体。实际成品底色保持用户要求。
3. **三阶和镜像**。三阶图按前景灰度范围等分暗中亮，纯色映射到中间调。它只是复查视图，画师仍要亲自设计明暗稿。翻转图只供观察。下方分别在浅、深、灰底展示 1×、2×、4×，先看最小图。
4. **斜放结构**。`--spine X1 Y1 X2 Y2` 自动开启形体图，只测截面。对称物用 `--axis ... --form` 同时检查镜像和截面。两种轴选一种，在目标部位内选择两个不同点。沿指定线段的 10%、30%、50%、70%、90% 处做垂线，青线显示其与实心方格的交段。`span` 是总跨度，`gap` 是内部留白，`mid_offset` 是两端中点相对指定轴的有向偏移。`sides` 是轴线到负、正侧的延伸长度，正向取 (dy,−dx)。没有交点时 `sides` 和 `mid_offset` 为 null。穿过像素角点的零长度切触不计，沿公共边重合区间只算一次。
5. **两条直边**。联合 `--rails ... --form`，在 `rail_chords` 查看各边到自己首尾连线的最大垂距 `max_distance` 与位置 `peak_xy`。紫红方块仅定位，半格左右的台阶变化可能很正常。缺列时距离为 null。平行且同弯也能通过旧的相对间距检查，因此还需观察单边轨迹。

参考 [造型与平衡课](form.md) 判读。诊断数据不自动移动、缩放或改写原稿。

## 在本地复查同类样本

```sh
python -I -B -X utf8 tools/study.py "$APPDATA/.minecraft/versions/1.21.11/1.21.11.jar" --pack vanilla --group fruit --sheet work/study/fruit.png
```

也可给本地对应模组 JAR 路径，选择 `--pack fd` 或 `--pack kc` 和 `--group single`、`cut` 或 `dish`。省略组名时读取该包所有已选组。加 `--sheet` 可在本地生成一张包含原尺寸、轮廓和放大图的学习图板，移除此参数只输出统计。原版与第三方图板留在本地研究目录。样本列表来自 [sets.json](sets.json)。脚本只读本地 ZIP 中指定的 PNG，打印尺寸、可见面积、颜色数量、前三色占比和分组中位数。不会运行模组。指定文件不存在时依据现有笔记继续绘制，标明采用哪个样本组，不宣称已读取实际文件。

## 物品图录与每帧 16 格研究

在技能目录运行。`collection.py` 不带参数列出所有组名。`--find "描述"` 从 [检索词与画法](routes.json) 按外形、材质、功能分别列出至多两条画法。`--find` 加 `--all-matches` 可展开全部命中的词，包括同一行里分别出现的多个特征，适合套装和混合材料。先看长词，相同长度按描述中的位置排列。例如「青铜壶，铜把手」保留两处材料，但单独的「青铜」只匹配一次。工具会跳过「透明底」、部分带「色」的配色词和以「不要」「去掉」等开头的短句。排除项尽量用逗号单独隔开，复杂句先人工提取需要画的特征，保留委托原话另查限制与配色。未命中的维度显示空列表，按[陌生物品演练](start.md)换成可见形状再试。可直接查完整中文组名或代号。把返回的一个组名作为位置参数会离线打印主例、版本、测量值、对照题。加 `--sheet` 后才会打开本机研究缓存，或使用 `--jars` 指向完整原版模组 JAR 所在目录。该模式按图录文件名定位，整包核对 SHA-512，逐项核对可见像素及时间轴指纹。已输出的图板重看即可，换名保存新图。图板为本地学习用途，打包时排除第三方像素图和缓存。

```sh
python -I -B -X utf8 tools/collection.py --find "发光玻璃八音盒"
python -I -B -X utf8 tools/collection.py instruments
python -I -B -X utf8 tools/collection.py hook
python -I -B -X utf8 tools/collection.py edge --sheet work/study/edge.png
python -I -B -X utf8 tools/collection.py state-mana --sheet work/study/states.png
python -I -B -X utf8 tools/collection.py motion-timing --sheet work/study/timing.png
python -I -B -X utf8 tools/collection.py --strip work/glimmer.png --sheet work/study/glimmer.png
```

`--strip` 读一条自制竖向 16×N PNG 和同目录的 `.png.mcmeta`。返回完整的 `[帧号, 时长]` 顺序。图板最多展示 8 个按播放步骤均匀取样的图块，旁边附原尺寸和时间标签。它不模拟材质插值。逐帧绘画仍然先把每一张源稿交给 `proof.py`。`collection.py` 与 `study.py` 都是本地读图工具，前者读此次跨模组图录，后者读原版与两套食物样本。

## 交付前人工选择

打开审图。比较左侧彩色、单色剪影或平铺、灰度和右侧浅深背景的 1× / 2× / 4×。灰度只辅助判断层次。先在最小图说出「我看到什么、是什么材质、第一眼停在哪里」，再看大图查像素。审图上的辅助线、标题和背景仅供检查。导出的 PNG 由源稿直接渲染并回读核对，保留原稿以便复改。

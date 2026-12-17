# Spark16x 工具说明

以下命令从技能自身目录运行。实际作品的输入输出放入自己的工作区。用 Python、Pillow、NumPy 和 SciPy 离线工作，初次运行见 [独立上手](start.md)。`proof.py` 和 `compare.py` 默认独立运行。给 `proof.py` 显式传入 `--crosscheck-grid` 才会额外调用本地同级的 `pixel-art/tools/grid.py` 交叉核对文本矩阵，仅在该渲染器已安装且可信时使用。`--preview 16` 可同时导出无辅助标记的 16 倍图，支持 1 至 64 的整数倍率。

## 看图反馈

每轮面向用户的预览先展示，再调用当前环境可用的用户提问工具。在 NarraFork 用 `AskUserQuestion`，若环境提供 `request_user_input` 等其他交互工具，使用相同的提问顺序。提问工具由助手调用，离线 Python 脚本负责生成预览和检查图。

- 第一问收集本轮决定，选项包括「保留这版」「局部修改」「重画」「暂留待审」。题面引用刚展示的编号，允许补充文字。整组只问一次。
- 用户选择修改后，根据已有反馈补问缺失的具体改法。例如「15-2 麦克风，你想改握柄厚度、加强网罩，还是两处一起改？请补充要保留的部分。」允许用户选择多处或用自己的话描述。遇到多张图，按编号收集，可填「15-2 加宽握柄，保留网罩。17-1 拉开镜框，保持外形。」
- 已明确的意见立即落实。保留先前稿，改完只重问改动过的编号。若用户选择保留或暂留，按其选择结束这一轮。等待回复期间只推进独立工作，保持待审状态。用户明确要求跳过时直接交付。

## 表盘和针轴

```sh
python -I -B -X utf8 tools/proof.py examples/form/wrist_offset.txt --dial wrist --out work/rejected
python -I -B -X utf8 tools/proof.py examples/form/wrist.txt --dial wrist --recenter --form --out work/recheck
python -I -B -X utf8 tools/atlas.py --workflow 手表 折叠日晷 "机械蝴蝶怀表"
```

第一条是应当被拦下的反例。坐标从 0 起算，(x,y) 从左上向右下。正视、浅盘深针、单格针宽且沿横竖或 45° 的成稿：`wrist` 检查整只直带圆表（不带侧冠），`clock` 单查双针盘，`single` 查单针盘。给任意文件名显式指定模式；`wrist`、`手表`、`腕表`、`闹钟`、`秒表`、`布谷鸟钟` 等题名及 `_v2` 式后缀自动触发。`recognize.py start` 与 `check` 按题材卡复查，匿名文件也生效。`critique.py` 同样按题名分流，批量时每件分别检查；可用 `--dial wrist` 把同款匿名变体放一起，先保留带编号的图板和 JSON，再报告需返工的编号及具体原因。其他设计（偏心仪表、数字表、斜视或多色盘）用独立题名和定制 keep 分层复查；分层稿用 `--dial other`。先查实际设计范围，避免把本练习的比例套到所有钟表上。

助手主动执行：逐行核对外壳四端、内盘与表带；填回针下的盘底求盘心，再从连通的针段求交点，查两针长短和边缘留白。单独偏针时加 `--recenter` 自动移针，保留输入，记录原轴与位移，复测并回读新 PNG；实际移针时还会输出 `_centered.txt`，自动比对可见像素与轮廓。盘形有问题、底色复杂或分区含混就停止导出，用半稿重建对应层后复跑。执行 `--edit-only` 和锁形时仍对纠正后的结果查保护区。分色、透视或造型无法自动判断时由助手读原大双底、灰度与分区图，记录判断依据。

`--workflow` 为每一件列出复查点、同类候选及缺卡检索词，普通题名查询也给出分流。脚本离线运行，联网查证由调用技能的助手接手，见[从题名到自检](items.md#从题名到自检)。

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

### 斜向半稿与连接

```sh
python -I -B -X utf8 tools/proof.py examples/form/loupe_half.txt --mirror-half left --axis 0 15 15 0 --require-diagonal --joined --out work/loupe-shape
python -I -B -X utf8 tools/proof.py examples/form/loupe.txt --lock work/loupe-shape/loupe_half_shape.txt --axis 0 15 15 0 --require-diagonal --joined --form --out work/loupe-color
python -I -B -X utf8 tools/critique.py examples/form/swirl.txt examples/form/mic.txt --axis-line 0 15 15 0 --require-diagonal --joined --out work/handles.png
```

`--require-diagonal` 检查经过格心的 45 度轴。轴由画布内两点指定，支持两个斜向和错开画布中心的轴。`left` 指每一行里轴线左边及轴上的格子，交换轴的两个端点后仍用同一半边。`--joined` 要求所选主体逐格共边相连，能发现镜像正确但握柄与头部只碰角的稿件。只给装饰留出例外时，预先画 `--body` 主体掩码，合稿时再看接缝。其他角度用 `--axis` 或 `--spine` 看近似截面，正视竖轴仍用 `--require-symmetry`。

报告 `symmetry.first` 表示第一道截面编号，`spans` 是依次占格的数量，含中间的空段。左下到右上时编号为 `x−y`，另一斜向为 `x+y`。每格对应一条完整横截线，带孔部位只计实色。看图流程的清单可为单件指定 `"symmetric":{"diagonal":[0,15,15,0],"joined":true}`，在开轮前及复核时按同一条线检查。见[斜柄对照](form.md#斜柄从哪里接上去)。

### 保留关键内形

`--lock` 固定剪影和开口。若指定的线或折面在上色后容易糊掉，可加 `--keep-edges`。在同尺寸的透明点阵上标出亮的一侧和暗的一侧，只画要保留的几段交界。支持源稿与 PNG。比如[伞骨图](../examples/form/silk_edges.txt)中 `(6,2)` 要亮于 `(6,3)`。两格一起改色也可以保持这个关系。

```sh
python -I -B -X utf8 tools/proof.py examples/form/silk_parasol.txt --lock examples/form/silk_values.txt --keep-edges examples/form/silk_edges.txt --form --out work/silk
python -I -B -X utf8 tools/proof.py examples/form/cloud_plume.txt --lock examples/form/plume_values.txt --keep-edges examples/form/plume_edges.txt --form --out work/plume
```

- 标记图上，只有横竖相邻、都可见且灰度不同的一对格子会产生约束。检查斜线时，在每个要保留的斜阶旁放一格对照色。空白、同灰度和只接角的格子跳过。整张图至少要有一对有效标记。
- 先用同一张标记图核对三阶稿，随后核对色稿。在目标图缺格、灰度合并或明暗反转时，导出前报出第一对坐标。若有意反光翻转或专靠色相区分，留空该处，改用原大彩色图判断。
- 通过后看 `_check.json` 的 `edges`。`pairs` 为检查的相邻格对数，`min_gap` 是这些格对中最小的灰度差（0 至 255），`weakest_xy` 指出相应位置。回到原大图找这些位置，差一档也可能看不清。最后按[造型课](form.md#先在剪影里留出内形)复查整条线的走向和两端。

### 孔位和交界复查

```sh
python -I -B -X utf8 tools/proof.py examples/form/round_specs.txt --aperture pair --require-symmetry --out work/specs
python -I -B -X utf8 tools/proof.py examples/form/lifebuoy.txt --aperture center --rim 2 --out work/ring
python -I -B -X utf8 tools/proof.py examples/form/juice_jug.txt --aperture right --keep-edges examples/form/juice_edges.txt --min-gap 24 --form --out work/jug
```

- `--aperture` 用于有实际透孔且主体靠共边连成一件的款式。`pair` 以所选主体的外框中线逐格比较两个透孔，`center` 取唯一最大孔与外框比中心并查四向台阶，`left/right` 要求单孔完全在指定一侧。被测孔至少容下 2×2 净空。玻璃实填、斜视或故意错位时先按构图分层，避免误套正视规则。
- `recognize.py start` 自动沿用题材卡给出的 `aperture`，在看图前挡下结构错误，`check` 读回本轮的约定。清单也可以给匿名稿写 `"aperture":"center","rim":2`。正视换成斜视、单窗或填实玻璃时，根据 `scope` 改用适合该款的规则，或写 `"aperture":false` 并在 `keep` 中指定人工检查的可见关系。
- `--rim N` 以四邻格路径测从孔边到另一处透明格之间最薄的实色格数，画布外也算背景。另附的绳隙会限制可用厚度。报告 `aperture.openings` 给出孔心、面积、最薄处和对应坐标。可用 `--body` 去掉附件，整件接回后再看一次。`--rows` 切开孔时会失去闭合，范围须覆盖完整孔壁。
- `--min-gap N` 配合 `--keep-edges`，按指定相邻格检查灰度差下限，范围 1–255，省略沿用只保方向的原判定。先在三阶稿决定保留哪条边，按小图选一个适合该稿的下限。24 是冷水壶练习约定，其他题另定。色稿过弱时优先拉开这两层，保留周围同色块。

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
- `--mirror-half left --axis 7.5 0 7.5 15` 从[扣头左半稿](../examples/form/clasp_half.txt)这样的输入生成单色剪影及可编辑的 `_shape.txt`。半稿仍为 16×16，右侧留透明。`right` 反向起稿。整格轴的中间列只画一次。先单独画对称主体，再接附件。保留原稿，镜像只复制占格。将独立主体的色稿用 `--lock` 对照生成的剪影，光影照常画。
- `--require-outline` 仅在有意偏置封闭内孔时使用。它临时填平封闭孔，保留通向画布外侧的开放缺口，检查结果在 `outline`。`axis` 仍记录原始占格的差异，图像保持原样。成对扣孔用下方的完整检查。
- `--require-symmetry` 对正面竖直、轮廓与内孔均应镜像的物品执行严格检查。配 `--axis 7.5 0 7.5 15` 固定轴。省略 `--axis` 时取非空行中最常见的外缘中点，次数相同取上方先出现的轴。任一格缺少镜像就停止导出，提示偏移行与实测中点、未配对位置。配 `--body` 时先查主体缺格。高光、图案和印面色带另看。要先看诊断图，可单用 `--axis`。见[印章复测](form.md#正视器物逐行查共轴)。
- `--rows 7 12` 限制结构检查的行。`--body body.txt` 以独立透明掩码限定主体，例如只画果体或伞布。掩码是预期占位，青框会标出实际图中缺失的格。只有掩码内实际存在的格参与镜像和长边分析。掩码须与图标同画布同坐标，在设计阶段先独立画出检查区域，再和成稿比较。
- `--rails 0 10 5 7` 用于沿 X 单调延伸且上下外轮廓平行的物体。对第 0 至 10 列，取上边缘的 y 与右移 5 列后的下边缘 y，预期差 7 格。`offset_errors` 为实际差值减预期差值，缺列用 null。红框标出有偏差的下边缘。两边一起弯曲时差值依旧可能恒定，仍要看直线步长。
- `--lock shape.txt` 上色时锁定已经选定的完整剪影。一格差异也返回具体位置。主体外添加火花等效果时保留无特效底稿，单独检查装饰前后差异。
- `--bg 2B211B` 合成指定纯色并导出 RGB，按色差计算前景，背景色应专用。平铺模式视背景为材质一部分。`--max-colors 8` 仅在用户指定时使用，RGB 包含背景色，透明版忽略透明色。
- `islands8` 按八邻域统计可见区域面积，`groups4` 按四邻域统计区域个数。`enclosed_clear_xy` 列出封闭的透明点，`single_color_xy` 标出八邻域里没有同色邻居的位置。先检查高反差的点，留住必要的果籽、铆钉或反光。`bounds` 为含右、下末端格的实际前景范围。

## 素材审核与检索

`atlas.py` 默认读 [拓展索引](atlas.json.gz) 和 [逐图批注](reviews.json)。原有 83 组是专题课程。拓展库是另一批按图像结构组织的候选，可能与课程交叉，数量分开报。原生样本只在本机观察。可发布部分为来源信息、测量与批注；具体许可按对应发布者的版本核查。

```sh
python -I -B -X utf8 tools/atlas.py
python -I -B -X utf8 tools/atlas.py 圆润 --limit 4
python -I -B -X utf8 tools/atlas.py 玻璃 --grade 精选
python -I -B -X utf8 tools/atlas.py 玻璃 --grade 专项
python -I -B -X utf8 tools/atlas.py 鱼 --grade 反例
python -I -B -X utf8 tools/atlas.py 水果 --hue 橙 --grade 待审
python -I -B -X utf8 tools/atlas.py --group 12
```

**先按问题选参考**。查主题词、审图标签或英文路径词。精选空缺先拆为可见特征，或返回原专题课。`--group` 是按题材粗分、角度、体量和形状多样性排序的自动对照组，按条看分级。常见题材词如 `圆润`、`金属`、`饮品`、`玻璃`、`手帕`、`冷光`。未审核的名称标签可能错配：鱼汤不是游鱼的轮廓参考。`--hue` 只看画面中数量最多的两个粗色族；玻璃壁可能比液体占更多格。离线测量不含原图；本机配有相符缓存时加 `--sheet work/learn/round.png`。`--cache` 接受学习缓存或与索引一致的本地 JAR 目录；默认在用户目录 `.narrafork/spark16x-atlas`。源图校验后才生成图板，禁止将他人的像素移入点阵或随技能发布。

**计数口径**。八轮抓取的 200 个有效来源包中，193 个贡献了入索引的样本。输入为预筛后的 23,051 条 16×16 透明底、硬边、静态物品记录。继续排除辅助层、编号状态、低覆盖和少于三色的图。裁掉透明边、忽略透明 RGB 后按实际像素去重，再按颜色首次出现的顺序编码，合并点阵布局相同的换色稿；同一轮廓最多留八份。最终 9,763 条、6,821 种轮廓、1,201 组八图对照。每组至少四种轮廓，组间不复用同一条记录，余项仍能单独检索。预筛和配额只服务这个拓展索引，极简图、纯色剪影、特效帧和方块可以在专门课程中研究。

### 题材卡与同物样本分开检索

```sh
python -I -B -X utf8 tools/atlas.py --coverage
python -I -B -X utf8 tools/atlas.py --scene 书桌
python -I -B -X utf8 tools/atlas.py --coverage 苹果 Apple 苹果切片 星云苹果原型杯
python -I -B -X utf8 tools/atlas.py --families
python -I -B -X utf8 tools/atlas.py --subjects
python -I -B -X utf8 tools/atlas.py --contrast 长尾夹 腰带扣 日字扣
python -I -B -X utf8 tools/atlas.py --contrast 珍珠 玻璃弹珠 木球
python -I -B -X utf8 tools/atlas.py --contrast 苹果 苹果切片 橙片
python -I -B -X utf8 tools/atlas.py --contrast 花盆 花槽 吊盆 盆栽仙人掌
python -I -B -X utf8 tools/atlas.py --contrast 上弦月 满月 日环食 日全食
python -I -B -X utf8 tools/atlas.py --contrast 穿门试剂 隐身试剂 变形试剂
python -I -B -X utf8 tools/atlas.py --contrast 小号 长号 圆号 大号
python -I -B -X utf8 tools/atlas.py --contrast time_stealer_pocket_watch time_stealer_gift_watch dying_watch
python -I -B -X utf8 tools/atlas.py --subjects 玉器
python -I -B -X utf8 tools/atlas.py --subjects 泡棉耳塞
python -I -B -X utf8 tools/collection.py --find "神乐铃、注连绳和御币，不要团扇" --all-matches
```

`--scene 书桌` 跨分类列出同一场景的物件、对应正名和辨形要点。`--coverage` 逐项核对[场景清单](scenes.json)，全局统计按查询词去重；加一串名称可核对自己的委托清单，带空格的英文用引号括起。匹配完整正名或已登记别名，英文字母忽略大小写。上例中四个词命中三个，合并为两张卡；即使「星云苹果原型杯」里有「苹果」，完整名称仍列入待补。覆盖数只描述所查清单，样稿和实物参照分别看对应字段。

`--families` 列出每类的题材数。`--contrast` 接受 2 至 8 种题材，按输入顺序列出辨形要点、起稿方法、复查项和常见误读，别名合并。适合直接比对不同类别的近形物，如 `--contrast 手帕 信封 钱夹`。这些查询只读本地题材卡，和图板、分级检索分开使用。

带 `study` 的题材卡会在 `--contrast` 里给出「练习稿」路径。用 `python -I -B -X utf8 tools/critique.py examples/materials/pearl.txt examples/materials/marble.txt examples/materials/wooden_ball.txt --distinct-layouts --out work/balls.png` 可直接比较[同形球面](items.md#给同组物品分配各自的辨认特征)。这些是作者自评练习。`reference` 标明局部观察来源。查到已登记的英文别名时，精选按完整文件名或审图标签匹配，例如 `apple` 查整果，`apple_juice` 查饮品。查不到同物时，「仅借局部」优先列出与卡上来源和标签相符的精选样本。审图记录中 `local_only` 列出的标签只用于局部借鉴。例如查「书签」可借整本书上伸出页沿的红签，查 `guide_book` 仍可直接定位这本书。

查项目贴图时先取去掉扩展名的文件名，例如 `flashlight_on`。同一外形的亮灭版可共用一张卡。结构或状态标志改变时，分别检查 `tablet` 与 `tablet_unread`。跨状态对照时先写应该固定的区域，再对比变化的位置。检索别名用于找卡，盲认接受的答案由复核清单单独指定。

`--subjects` 按类别浏览。省略词条列出目录，传分类、名称或别名可并排看该组的辨认要点。确认款式后，去掉 `--subjects` 查看单张卡的依据、画法与退回条件。长描述用 `--find`，`题材提示` 按原文顺序给出名称、辨别和复查项。相同位置优先使用完整名称，别名合并。默认最多两张，套装用 `--all-matches`。排除词沿用拆题规则，复查时仍要对照原委托。

`python -I -B -X utf8 tools/atlas.py 洋伞` 会单列题材卡、可用基线、来源与重画动作。`exercise` 指向包内练习的交界标记、三阶稿和色稿。`baseline` 单列已有同题参照。精选为空时，`仅借局部` 提供限定的借鉴关系，`专项与反例` 列出值得核查的对象。没有精确样本就保留空缺，不能把推荐局部计为命中。`--grade 专项` 查实际局部例；`--grade 反例` 查误读。题材卡已登记的别名会补查该题材的明确审核标签，例如“归羽”可查到标为“羽毛”的样本。要查整个大类时用“羽毛与翅片”。项目专名查到的通用参考仍须按具体款式取舍。图板只绘制指定分级的真实样本。以耳塞为例，简化的两粒塞子对通用造型可能合适，在定制耳模题下只能用来说明误读。`--blind` 仍只显示匿名数量。

### 一张素材怎样获得推荐

1. **入库资格**：能追到原作者发布包、版本及资源名；验证包和图像摘要；分开整件、叠层、动画及平铺。残缺、损坏、占位、孤立叠层进入排除。先筛来源与完整性，后看美感。
2. **遮名测试**：同组四到八件打乱顺序，先在深浅底各看一次 1×，记下具体名词或用途、最先认出的部位、最可能误读。再打开名称，有冲突先查实际语义。认识样本时标为自评。视觉复核要看图，来源名气、下载量、颜色数均不作审美结论。
3. **结构**：去色、纯轮廓、镜像，观察应圆处、接点、对称与负形。卡面、符号等靠内形识别时改看大色块。小图认不出，只有打开原名才能解释的，退出正例。
4. **光和色**：确认第一焦点落在主体。盖住装饰、次亮和非必要的高彩度区域，观察形体是否塌掉。能否指出本色、投影或遮挡、材质特有的反射？若不同材料都读成同一种塑料，退回明暗或做专项。
5. **可迁移性**：写下一条在新对象上能执行的动作，及一条撤回条件。至少另取一件同类物品验证。单例的颜色、占格和轮廓不外推为全局门槛。批注只代表记录者的判断；用户明确退稿优先于历史推荐。

| 分级 | 录入依据 | 用途 |
|---|---|---|
| 精选 | 通过身份、结构、明暗材质、双底可读性检查；能指出可迁移的动作和复查方式 | 默认创作查询。只借处理关系 |
| 专项 | 局部做法清楚，整件有明显局限 | 只借记录里点名的局部 |
| 反例 | 在本次目标尺寸或题意下有可复现的误读，写明具体症状和修正动作 | 与新稿做失败对照，禁止当主参考 |
| 排除 | 非独立物件、信息缺失或不适用 | 退出创作检索与原始组展示，显式指定才复查 |
| 待审 | 仅通过程序初筛，或视觉结论有争议 | 只用来继续审图。未命中精选时保持空缺 |

扩库时用 `python -I -B -X utf8 tools/atlas.py --group 12 --sheet work/audit/12.png --blind work/audit/12.json` 在本地生成随机匿名板。先看最左侧，记录字母对应的第一眼判断和疑问，最后打开单独的对应表核对。批评只针对当前尺寸和练习目标；同一物品的基础层可在叠层练习里另审。已落入排除的项目不参加组图。对照组里没有合适的就整组跳过，禁止按比例保送。

每条登记 `name`、`digest`、`grade`、`tags`、`observation`、`recheck`。登记用索引的完整资源名和内容摘要，冲突、重复、缺少理由、精选缺标签时中止加载。批次更换索引后重新核实，避免把旧评价继承给同名新图。`screened` 为进入索引器的预筛记录，`retained` 含各审核等级；`待审` 包含已看过但未下结论的样本。

### 只看一种材质

`critique.py --surface 分区.txt` 在图板右边追加该区域的浅底、深底放大图。先画范围，实格圈出**整块材质可能出现的位置**，比如镜片全域。选区独立于 `--body` 和 `--rows`，复查结构时仍按主体走。透明留白在这里有意义，连一格反光都没有的空窗也能和成稿对比。每板使用同一个选区，适合原位改稿。下面的半稿只配细柄透孔练习。复现宽框成稿时用 [A6 放大镜的三阶稿和专属选区](materials.md#镜片与金属框)。

```sh
python -I -B -X utf8 tools/proof.py examples/materials/rim_half.txt --mirror-half left --axis 0 15 15 0 --require-diagonal --joined --out work/surface
python -I -B -X utf8 tools/proof.py examples/materials/lens_half.txt --mirror-half left --axis 0 15 15 0 --require-diagonal --joined --out work/surface
python -I -B -X utf8 tools/critique.py examples/form/loupe.txt --surface work/surface/rim_half_shape.txt --body examples/form/loupe.txt --axis-line 0 15 15 0 --require-diagonal --joined --out work/surface/rim.png
python -I -B -X utf8 tools/critique.py examples/form/loupe.txt --surface work/surface/lens_half_shape.txt --out work/surface/glass.png
```

同名 JSON 的 `items[].surface` 给出选区面积 `cells`、透底 `clear`、实格 `visible`、可见色数 `colors` 与区内八邻域无同色邻居的坐标 `isolated`。`alternating_runs` 标出横、竖、两条 45° 方向上连续四格以上的 ABAB 两色交替，记录首尾坐标；遇到透明格、选区边界或第三色即停。定位后查这段是同一条光滑边、跨面、编织纹还是刻意抖色。弯曲的碎线与多色跳变仍需看图。只作提示，保留真实的短闪、刻纹及必要的对比。见[镜片与金属框](materials.md#镜片与金属框)。

### 查退稿与同质化

```sh
python -I -B -X utf8 tools/critique.py examples/form/helm_open.txt examples/form/helm_narrow.txt --distinct-shapes --out work/look/shape.png
python -I -B -X utf8 tools/critique.py examples/materials/glass.txt examples/materials/frost.txt --distinct-layouts --out work/look/light.png
python -I -B -X utf8 tools/critique.py examples/form/helm_open.txt --axis 7.5 --round top --out work/look/cap.png
```

`critique.py` 每板 1 至 12 张，先看最左的原尺寸，再看剪影、灰度、三阶、原色与亮簇。`--distinct-shapes` 在两张新造型只有平移、换色或同形时拒收；`--distinct-layouts` 在两个材质方案是同图或颜色一一替换时拒收。保留图板和同名 JSON 供返工。仅局部改色、套装同模与固定状态按需求跳过对应的差异门槛。单个像素改动足以改变布局编码，仍需肉眼说明两稿改变了哪一处结构。

- `critique.py 稿一.txt 稿二.txt --axis 7.5 --rows 0 5 --require-symmetry --out 新目录/扣头.png` 在选稿前逐张检查同一竖轴。按实际主体修改行号。未配对的格子有红框，JSON 的 `blocked_symmetry` 列出应返工的字母，命令返回非零退出码。复查整件时去掉 `--rows`。已预定的主体范围和同一竖轴贯穿各轮。
- `--round top|bottom|left|right|all` 显示端部尖化提示。`profile` 给出四端向内五条扫描线的外跨度与变化量。以 `--body` 和 `--rows` 排除附件后再判断，`--axis` 查整格或半格竖轴，`--axis-line` 查[斜轴两侧的体量与反差](#斜轴的体量与视觉重量)，透视用 `proof.py --spine` 看截面。单件掩码和轴只用于同一构图。
- `low_span` 表示灰度极差小，`scattered` 提醒留意没有同色邻居的点，`split_focus` 标出相近面积的亮簇，`competing_hues` 提醒检查多组高彩度大色块，`separated` 提醒检查离体结构。JSON 含实际范围与坐标，图上橙框是亮簇，红框为缺少镜像的实格。单色、双眼、星点、故意尖端等按用途复核。所有阈值都是排查线索，数值通过后仍须完成遮名辨认。

**扣面亮光**。选区有封闭孔时，`critique.py` 在每件的 `colour.highlights` 记录最亮格及其八邻域连通组数。第 01 题的 `--check` 在 `亮部观察` 中输出同一组数据。`peak_under_holes_xy` 列出紧贴孔底的最亮格。`peak_gap` 为最高灰度减去所有孔正下方第一排实格的灰度中位数，缺少反差或孔下样本时留空。只在相同构图下比较，按[纽扣三稿](finish.md#奶油色扣面的白斑)看 1× 和灰度。其他物件的孔下未必是本色面。

### 分题练习与盲评

直接运行第一条看全部题面，或按题号单独取题。原生 16×16、透明底硬边，作答次序按题面。每张同时交点阵和单帧 PNG，例如 `06-1.txt`、`06-1.png`、`06-2.txt`、`06-2.png` 放在同一稿件目录。题面、允许修改的区域和色表给创作者，复核项等首读记录完成后再看。

```sh
python -I -B -X utf8 tools/practice.py
python -I -B -X utf8 tools/practice.py 06
python -I -B -X utf8 tools/practice.py 06 --check work/answers
python -I -B -X utf8 tools/practice.py 06 --check work/answers --blind work/round06
```

- `14–17` 四道斜向练习共用一条格心轴，外形按半稿镜像，光影单独画。`14` 先查孔数，再填平孔比较外轮廓。乒乓球拍要保留短柄。用拍肩到柄尾的横向投影检查长度，另看握把有没有挤掉拍肩。`15` 分开看白色糖棒和麦克风渐收的柄，用话筒自身的网头与颈箍判断握柄是否过粗。`16` 对比深色铅芯、浅色木楔与扁刷头，试画用[交界稿](../examples/form/brush_edges.txt)复查[金属箍三阶稿](../examples/form/brush_values.txt)。`17` 只改灯面，镜头中心要比暗态亮，并达到区域最高亮度。检查暗态时沿镜片四周逐格比较内圈，右边也要分开。握柄在深、浅两底分别查第 10–12 行的两侧反差，避免只有高光线还看得见。截面位置、投影长度和反差下限仅对应这组 16 格练习。普通创作按物件、视角与光源重新选取。识别形制和材质另做原大自评，再按[看图反馈](#看图反馈)收集意见。
- `10` 双框与双窗：双孔镜像、共边连通、最小净空、剪影差异。`11` 对比甜甜圈和救生圈：主孔居中、壁厚、孔数与主孔面积顺序。`12` 为玻璃果汁壶核对侧把；液面水平和透明感由看图者判断。`13` 对照灯塔双态：先看固定范围，再测中心两列是否逐格增亮、增亮区是否连通。`10–13` 与原题共用 `--check`、`--blind`、`--rubric`。
- `01` 检查两个独立透孔、圆片与双孔共轴，孔内按上下左右相连。另列亮部观察供看图复核。`03` 检查限定色表，`03`、`04` 比较去掉透明边距后的剪影。位置平移仍算同形。`04-1` 按正视印章逐行查共轴。`08`、`09` 在揭题前各写两处辨认依据。第 09 题只回答“胸针”或“别针”会丢掉雨的含义。
- `05` 两份稿件各自与给定幼苗底稿比较。`06`、`07` 的第一稿自行配色，两稿都锁住样板。第二稿相对第一稿只改实色掩码区。`07` 要让指定区域的平均灰度升高。所有题都查原大尺寸、硬边透明度、源稿与 PNG 对应、同题重复画面。
- `--blind` 建立新一轮，沿用下节的 `reveal` 和 `check`。只给审图者匿名图板与空白回答，先记实际读到的对象或状态。题面涉及花苞、掉漆、亮灭等状态时，回答写状态名。`--rubric` 单独列出每张图的检查项，示例为 `python -I -B -X utf8 tools/practice.py 06 --rubric`。
- 记录三件事。第一眼认对几张，逐项有画面依据的特征占几项，哪几张需要返工。首读、结构、材质分别看。改动区正确只说明固定区域得到保留。首读对了仍要检查指定形制和细节。保留首轮结果，改稿另开一轮。

### 原大盲认与细节回归

对同一批次里最易误读的几件先开一轮，特别是用户点名、有 32×32 或 64×64 原作、有较好的既有稿、看完放大图才觉得像的题。用 `tools/recognize.py` 将第一眼记录和揭题后的核查分开。下例是清单格式，路径相对于清单所在目录。每轮 1 至 12 张；只有 `draft`、`name` 和有效的 `keep` 必需。`source` 用原图，`baseline` 用已选定或同题较好的一版，二者都可省略；示例中基线是包内练习稿。传作同题基线时仍需确认它符合委托视角。

```json
[
  {"name":"洋伞", "aliases":["伞","遮阳伞"], "draft":"trial.txt", "source":"umbrella64.png", "baseline":"best.txt",
   "keep":["金色骨线从冠顶分别落到瓣尖", "相邻瓣之间有凹口", "弯柄与伞下有背景穿过"]}
]
```

```sh
python -I -B -X utf8 tools/recognize.py start work/brief.json work/r01
python -I -B -X utf8 tools/recognize.py reveal work/r01
python -I -B -X utf8 tools/recognize.py check work/r01
```

三条命令之间要实际看图、填写记录，禁止一次连跑。新轮次默认按作者自评保存。只有确实由未见题面、稿名与参考的独立审图者填写首读时，才在 `start` 或 `practice.py --blind` 上加 `--independent`。标记由操作者声明。打乱顺序后，作者仍按自评记录。

**开轮前固定主体范围**。清单中 `"symmetric":true` 查整件剪影和孔洞，自动取最常见的行中点。若有预定轴，填 `"symmetric":{"axis_x":7.5}`。对[银杏样稿](../examples/form/ginkgo.txt)用 `"symmetric":{"axis_x":7.5,"rows":[0,9]}` 查叶片及缺刻，弯柄和定向明暗保留。行号从零开始，含两端。按各自稿件预先确定范围。轴和行号随对应表保存，匿名图保持原貌。

加入 `"combined":true` 可要求双线索。松果提灯、贝壳夜灯和雨滴胸针的卡片已默认启用。印章、胸针和贝壳纽扣还会对照该题已退回的具体样本，挡住直接重用、横向翻转、整体平移或一一换色。小幅重排仍需原大判断。

**组合题的首读**。看 `blind.png`，先填 `guess` 和 `cue`。再在 `second` 写另一处独立线索，`alternative` 写最像的另一件物品，`clear` 写两处线索在原大是否均能辨认的布尔值。若看不清就填“未知”并将 `clear` 设为 `false`。空白或重复线索会停在揭题前，明确的歧义会判返工。示例为“上方有缺口的壳瓣”“暖光被前唇遮住一角”“也像花朵”。这三句应来自实际观察。

1. **开画前定题**。`draft` 和 `baseline` 接受 16 格文本或单帧 PNG，`source` 另支持最长边 256 以内的单帧 PNG。无 `keep` 时按[题材卡](subjects.json)的名称或别名精确匹配。根据委托删改不适用的默认条件，特别是题面要求完全原创时。`aliases` 只填事先认可的同义回答，不含容易混淆的邻居。拒绝的旧稿不作质量基线。
2. **start** 打乱顺序，只先看 `blind.png` 两种背景下的 1× / 2×，不打开 `key.json`。在 `answers.json` 的 `guess` 填一个实际读出的名词，在 `cue` 填最先看到的形状。认不出就写“未知”和误读部位。画过或看过题面时明确标作自评，外部评审只发送图板和空白答案。对应表含本地路径，留在本地。
3. **reveal** 先按 `initial.json` 核对开轮时的匿名图板和对应表。缺少开轮记录或图板、对应表有变动时另开一轮。原始记录完整时生成 `compare.png`。依次看原作、基线、当轮稿、灰度。缺省项用横线标记；放大对照保持各自的原格，禁止把原图缩到 16 格再当对照。在 `review.json` 的每一项写 `visible: true/false` 及 `evidence`（位置、关系或缺失部位）。有基线还要填写 `regressed` 和具体得失。已提交首读不再修改；图像变化另开一轮。
4. **check** 复验输入文件、图板、首读、特征列表。首读与预设名词不符、关键项缺失或相比基线退步，返回“返工”和非零退出码；缺证据也会停止。新轮次分别返回“自评已记录”或“独立复核已记录”。未标来源的旧轮次保留“复核已记录”。遇到题材卡登记的退稿布局，重查旧轮也会返回返工，原始回答仍保留。审稿结论结合实际看图和用户反馈判断。

### 斜轴的体量与视觉重量

```sh
python -I -B -X utf8 tools/critique.py examples/form/hanna_umbrella.txt --body examples/form/canopy_mask.txt --axis-line 13 2 7 8 --out work/look/canopy.png
```

`--axis-line` 和竖轴 `--axis` 二选一。`colour.balance` 记录有符号的面积中心偏距、浅底和暗底的反差偏距，单位为格；法向是 `(dy, -dx)` 的单位向量。调换端点符号会反转。背景与所有前景等亮时该底为 `null`。`max_tone_shift` 是两种背景相对面积中心偏距的最大变化，达到 0.75 格时提示 `tone_shift`。遮柄记录一次、合回去再看一次。此提示用来定位，不规定左右等亮；`asymmetry` 看反射后没有对应格的位置，两者各自独立。图板的红线是轴向，红框是缺对格。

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

在技能目录运行。`collection.py` 不带参数列出所有组名。`--find "描述"` 合并[通用画法](routes.json)和[题材卡](subjects.json)的具体外形，按外形、材质、功能分别列出至多两条画法。题材卡的 `groups` 指出借鉴课程，`reference` 指出具体样本。用图例学局部时先看 `basis` 中的样本范围。图例的名称、占格和出处可查，构图与色彩按当前委托另选。`--find` 加 `--all-matches` 可展开全部命中的词，包括同一行里分别出现的多个特征，适合套装和混合材料。先看长词，相同长度按描述中的位置排列。例如「青铜壶，铜把手」保留两处材料，但单独的「青铜」只匹配一次。工具会跳过「透明底」、部分带「色」的配色词和以「不要」「去掉」等开头的短句。排除项尽量用逗号单独隔开，复杂句先人工提取需要画的特征，保留委托原话另查限制与配色。未命中的维度显示空列表，按[陌生物品演练](start.md)换成可见形状再试。可直接查完整中文组名或代号。把返回的一个组名作为位置参数会离线打印主例、版本、测量值、对照题。加 `--sheet` 后才会打开本机研究缓存，或使用 `--jars` 指向完整原版模组 JAR 所在目录。该模式按图录文件名定位，整包核对 SHA-512，逐项核对可见像素及时间轴指纹。已输出的图板重看即可，换名保存新图。图板为本地学习用途，打包时排除第三方像素图和缓存。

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

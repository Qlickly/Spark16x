# Spark16x 画法与样本

## 看实际大小时决定取舍

**目标画面**是背包里有辨识度的物品，或铺成一面墙依旧自然的材质。默认用左上方向的光。外轮廓用本材质的深色，最亮处留给焦点。每种材质从中间色、影、光起步，用三者画清表面后再细化。对角排列很常见，主要转折处优先调台阶长度和相邻色簇的形状。采用硬边，过渡靠手动选择色块边界完成。

## 找到可迁移的画法

先按形状选一个样本，再按材质选一个。角度与主色来自用户当前的图。观察下面的样本时，问自己「拿掉最亮色后，还靠什么认得出这件物品？」

| 任务 | 样本组与对象 | 动手时的取舍 |
|---|---|---|
| 果物、圆形 | fruit 的 apple、golden_apple、chorus_fruit | 画实心果肉再画果柄。上肩与下沿有各自的曲率，弧线靠连续的段长变化。用受光侧的亮簇和偏暗的底面区分体积。叶子、星光单独安放 |
| 瓶罐 | bottle 的 glass_bottle、honey_bottle、dragon_breath | 先给瓶口、瓶肩、足底选中线。用玻璃边与短反光圈出容器，允许透空。液体的表面和底色可以解释内容物 |
| 金属 | metal 的 iron_ingot、gold_ingot、copper_ingot | 给上面、正面、侧面各分一个明度。最亮线只选一条起主导作用的受光棱。背光端压暗，保住面与面的分界 |
| 切面与宝石 | metal 的 diamond、emerald 和 light 的 ender_pearl | 先选晶面或圆面。晶面用转折清楚的亮片，圆面用一块弧形反光和一处暗侧反射。高光跟形状走 |
| 斜放硬件 | device 的 spyglass、minecart、hopper | 先画近端与远端，复制同一段阶梯作为平行长边。定出端面和顶面后再嵌槽。屏幕、按钮、刻度保留最有用的一项 |
| 斜杆与布面 | long 的 stick、feather、brush，fold 的 elytra、bundle | 工具末端沿中轴延伸。布面先用主褶分方向，暗部连成面，再用受光边缘交代折叠。斜轴对称应围绕主轴检查 |
| 书、牌、卷宗 | fold 的 book、enchanted_book、paper | 先看翻页或牌面朝向。用一道连续的页边或角饰表示厚度。小纹章保留轮廓和一块负形，去掉难读的小字 |
| 发光物和变体 | light 的 lantern、soul_lantern，device 的 clock_00、compass_00 | 最亮格留在小片灯芯或指针，第二亮层表示溢色，外壳保留暗面。闪光应有独立用意并与主体分开 |
| 可平铺表面 | block 的 stone、cobblestone、oak_planks、oak_log_top、bricks | 石头靠低反差面，圆石靠块形，木板靠顺纹长簇，端面靠转折年轮。石材的碎点密度可高于物品。3×3 看接缝，再看重复的亮斑与斜线 |

### 先学同族，再画新成员

1. 相同主体，替换材质。实测 apple 与 golden_apple 的剪影完全重合。保留新系列自己批准的果体，重分配高光与过渡，别让材质变了连角度也变。
2. 相同容器，替换内容。glass_bottle 的 42 个不透明像素在 honey_bottle 中原位原色保留，后者另有 36 格。自制饮料先定母瓶，锁住瓶沿，再单独画液体。
3. 相同外壳，替换能量状态。两种灯笼都是 56 个不透明格，轮廓相同。在同一外壳上试不同灯芯，保留开口与光的方向。
4. 同一类别也有变化。book 和 enchanted_book 的面积都是 152 格，后者用了更多颜色，110 个实色格相同。先做能复用的基底，第二次只画确实有变化的区域。

## 本地实测的参照范围

Minecraft Java 1.21.11 本地客户端，直接从 `assets/minecraft/textures` 读取。统计仅选无同名 `.mcmeta`、恰 16×16、有实色、Alpha 仅含 0 或 255 的单张图。含分层图标和同族变体，按文件计数，和物品注册数量分开理解。数值是分位数，不作验收线。

| 目录 | 合格样本数 | 可见色数 25% / 50% / 75% | 不透明格数 25% / 50% / 75% | 外接框宽高的各自中位数 |
|---|---:|---:|---:|---:|
| item | 783 | 8 / 10 / 14 | 90 / 132 / 163 | 14 / 14 |
| block | 940 | 6 / 8 / 12 | 160 / 256 / 256 | 16 / 16 |

同一 16×16 画布内，玻璃瓶 9×13、苹果 12×14、铁锭 16×12、灯笼 6×13。倾斜物体可以顶到边缘，窄瓶允许自然留白。用户指定零边距时以主体真实边界计算，装饰颗粒另列。具体测量入口见 [工具说明](tools.md)。[分组清单](sets.json) 是从大样本中选的 56 个物品和 8 个方块，方便复习。

## 改稿案例

这些是过去审图时漏掉的问题。旧稿适合验证诊断能力，后续以同题重新设计的新剪影为起点。

- **毒苹果的右下缺块感**。首稿 195 个可见格，包括闪光。按八邻域识别只有一块，四邻域却分成两组，`(14,12)` 是被围住的透明点。先隐藏星芒、柄、叶，只比较果肉轮廓。中心在 x=7.5 时，检查 x 和 15−x。画双肩、最宽行和底部收口。果体好了再放标记。标记能用一个小色块读清时，就留下连续果皮。首稿与第二稿的相同检查范围为 `--rows 7 12 --axis 7.5 0 7.5 15`。
- **稳定锚弯曲**。先画长轴及端面厚度，示例轮廓检查 `--rails 0 10 5 7`。首稿 11 个比较点中有 8 个垂直位置差一格，第二稿为 0 个。色带仍要目测，尤其要检查斜向亮线是否在中间突然折弯。该组参数只适用于这组旧图的端面尺寸。
- **斜伞右下缺角**。在空网格标伞顶、杆轴、伞裙中点、两侧伞尖。先沿轴画整块伞布，比较端点到轴的垂距和投影高度。选两到三对截面看弧长，再画收口和伞骨。杆、弯钩和吊坠从伞面检查中剔除。旧稿从零开始的第 10 行，第 11 列有一格向外开口的凹陷。普通内部孔洞检查很容易漏它，用独立的伞面目标掩码和 `--body` 看丢格。满足轴对称后还要查色彩，过亮的一根伞骨会让伞面一侧显重。

## 参考出处与适用方式

- MasterianoX，`https://blockbench.net/wiki/guides/minecraft-style-guide`。物品流程和方块平铺分开处理。
- Tom Stone 访 Jasper Boerstra，`https://www.minecraft.net/en-us/article/try-new-minecraft-textures`。沿用成套一致与低分辨率清晰度的判断。
- Pedro Medeiros，`https://saint11.art/pixel_art_articles/article2/`。像素簇和局部轮廓用作手工改稿方法。
- 本页的量化观察与改稿动作由本项目整理。原版和模组图仅作本地研究，导出新的原创点阵。

## 从资源包作者学取舍

先选与你遇到的问题相符的一行。中列是作者经验的转述，右列是 Spark16x 的 16 格对照练习。把原稿和试稿同时放进 `compare.py`，只改变这一项。以用户的造型、配色和版本要求为准。

| 现象 | 作者做法与出处 | 改一处，再做取舍 |
|---|---|---|
| 放大顺滑，背包里却糊 | Jasper Boerstra 在 [新版贴图访谈](https://www.minecraft.net/en-us/article/try-new-minecraft-textures) 回顾过量抗锯齿带来的模糊，并强调全包手法一致 | 在[青瓷风铃](../examples/form/celadon_chime.txt)的副本上，把口沿两侧都补满过渡色，和原稿对照。看清口沿前后层次的版本胜出。若弧顶刺眼，只在转向处试一格已有中间色，保留硬透明边 |
| 金属、木头和釉面都像塑料 | [Faithful 32x 团队](https://docs.faithfulpack.net/pages/textures/f32-texturing-guidelines) 先辨粗糙度与反射，再决定阴影、线条与细节的意义。原规范面向 32 格的原版风格重制 | 同一杯形锁三稿。金属把短亮棱紧贴暗面，木杯把中调拉成顺纹窄面，釉面让弧形反光嵌进宽亮面。临时调成同色相，看看还能否靠面宽与转折分材质。若只剩三圈边线，先减内框 |
| 同形变体只靠红绿区分 | [Faithless 团队](https://www.curseforge.com/minecraft/texture-packs/faithless) 说明其无障碍目标，并列举独立的书、药剂贴图以及红石指示 | 以 `state-mana` 为例，固定瓶口，先改变液面高度。若形体已锁，改标签的明暗符号或位置。打乱顺序看三阶图，仍可排列高低再恢复色相。灰度比较只检查这一条信息通道 |
| 放大时有特色，缩小后读反了 | Jamie McKiernan 在 [ZigZag 访谈](https://www.minecraft.net/en-us/article/zigzag-resource-pack) 介绍扁平卡通风格和反复回到模型、游戏查看的过程，举过朝向画反的例子 | 在轮廓、三阶和成品三个节点回看实际使用尺度。信封开口若被亮边盖住，先降低近沿亮度再加纸角。物品用 1× 深浅底，方块铺 3×3。有客户端时另看背包或实景，记录实际检查环境 |
| 风格一换，物品的用途也消失 | [Polymaps 访谈](https://www.minecraft.net/en-us/article/marketplaces-prime-pixel-pushers) 谈到借用时代风格时仍留住熟悉的识别特征 | 同一套旅行用品做木制和陶制两版。先保留水壶的提耳与窄颈，再改壶腹和色块。去掉纹饰后若更像花瓶，先改提耳周围的空隙 |
| 初级与精制版只差一层闪光 | 同篇访谈中 Sphax 用歪斜木料、绑线与粗加工形状传达手作感 | 画两台小收音机。初级版留一处不等宽木接缝，精制版把接缝换成齐口嵌片。旋钮位置相同。遮住最高亮后，仍能分出制作方式才保留差异 |

同一杯形的十种画法见 [材质对照](materials.md)。做系列时先选两件差异最大的物品，定好共用的光向、暗缘和高光长度，再画第三件。把三件缩小并排，分别指出共同处理与独有特征。若共用装饰压过用途，优先缩短装饰，给各自的主块让位。

## 模组作者与取样依据

下表为 2026 年 12 月查询的候选项目资料，含只核实项目背景的条目。来源为 Modrinth 项目与团队接口、CurseForge 项目页和项目署名文件。平台下载量用来寻找传播较广的候选，筛图另看实物。上架日期与首次发布分别理解。下表沿用首批候选记录。首批 23 个和扩充 17 个发布包的版本与样本路径详见 [图录](collection.json) 的 `sources` 和 `groups`。

| 模组与官方页面 | 作者/维护方 | 平台量级 | 题材与取样依据 |
|---|---|---|---|
| Simply Swords，`https://modrinth.com/mod/simply-swords` | Sweenus（Lead Developer） | Modrinth 约 1070 万 | 矛、薙刀、太刀、刺剑等大量原创武器，细长刃类物品贴图密集 |
| The Twilight Forest，`https://www.curseforge.com/minecraft/mc-mods/the-twilight-forest` | Benimatic 与 Team Twilight 团队 | CurseForge 约 2.15 亿，官方自述 2011 年起步 | 维度探索与 Boss 战利品；官方 FAQ 说明新贴图已拆分为独立资源包（Jappa pack）维护 |
| Botania，`https://modrinth.com/mod/botania` | Vazkii，维护者 williewillus、artemisSystem、Alwinfy | Modrinth 约 440 万 | 自然魔法主题的科技模组 |
| Create，`https://modrinth.com/mod/create` | simibubi | Modrinth 约 2900 万 | 官方定位“美学自动化”，强调运动构件在游戏世界内直接可见 |
| Artifacts，`https://modrinth.com/mod/artifacts` | ochotonida | Modrinth 约 1490 万 | 探索获得的宝藏饰品 |
| Supplementaries，`https://modrinth.com/mod/supplementaries` | MehVahdJukaar，成员 Plantkillable 的团队角色标注为 Artist | Modrinth 约 3020 万 | 原版风装饰与小机械；官方称贴图贡献者众多，需在游戏内 credits 书中查看 |
| Quark，`https://modrinth.com/mod/quark` | Vazkii | Modrinth 约 2700 万 | 改善原版的小型功能合集 |
| Iron's Spells 'n Spellbooks，`https://modrinth.com/mod/irons-spells-n-spellbooks` | iron431 | Modrinth 约 630 万 | 经典 RPG 施法题材 |
| Nature's Compass，`https://modrinth.com/mod/natures-compass` | Chaosyr | Modrinth 约 2860 万 | 生物群系定位工具，单件工具贴图代表 |
| Waystones，`https://modrinth.com/mod/waystones` | BlayTheNinth | Modrinth 约 2920 万 | 传送石与传送卷轴 |
| Mythic Metals，`https://modrinth.com/mod/mythicmetals` | Noaaan | Modrinth 约 130 万 | 矿石、工具与盔甲套装；仓库 CREDITS.md 列出 DH、Temreno、Tector、Pois1x 等 16 位贴图画师，并点名 Matpac 提供多枚锭贴图 |
| Friends&Foes，`https://modrinth.com/mod/friends-and-foes` | faboslav | Modrinth 约 1260 万 | 落选投票生物的原版风补完；仓库 README 署名 Furti Two 制作部分模型与大部分贴图，仓库公开 blockbench 模型与调色板目录 |

表中未列画师的项目是本次未取得一手证据，不代表没有署名；逐张读图时以 JAR 内实际文件为准。

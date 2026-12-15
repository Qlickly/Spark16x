# 第一次用 Spark16x

## 只想画一件物品

把包含 [技能入口](../SKILL.md)、工具、参考资料和示例的完整目录放入助手的技能路径。支持项目技能的工作区可使用 `.agents/skills/spark-16x/`。也可以直接让助手读取仓库根目录的 `SKILL.md`，从该目录运行命令。

> 使用 Spark16x，画一盏铜提灯，微俯视，蓝绿灯芯。保持灯罩轻巧，提环中间要通透，第一眼能看到灯芯。透明背景，交付 PNG、源稿和整数倍预览。内部选形即可。

要改别人的稿，可用「保留倾角和棕青色，重新设计外形」或「只保留我选的 B 剪影，重配明暗」明确范围。你只需描述物品，助手负责选参考、制作候选、运行工具与复查。

要做套装、只改局部或画几个状态，先看 [系列与局部修改](series.md)。想比较同一轮廓的不同表面，打开 [十种材质](../assets/materials.png)。[选稿练习](finish.md) 与 [材质练习](materials.md) 提供对应的点阵和可复现的命令。

[瓶中亮点](../examples/animation-v7/vial_spark.gif) 原本为 25 tick。把 [源稿](../examples/loops/vial_spark.json) 的首步从 12 改成 27，周期就变成 40 tick，其余各步保持原节奏。也可以直接说「用 Spark16x 做一瓶会冒星光的夜色药水，瓶身保持原位，每两秒冒一次。给我可编辑源稿、Java 动画和放大 GIF」。详见 [动画课](motion.md) 和 [动画工具](tools.md#制作循环)。

## 第一次试跑

在技能文件夹运行，命令中的 `python` 使用本机可用的 Python 3.10+ 解释器。脚本只依赖 [requirements.txt](../requirements.txt) 中的三个包。已有依赖可直接执行。缺少时在你选择的 Python 环境执行 `python -m pip install -r requirements.txt`。依赖就绪后无需 Minecraft、模组缓存、联网或生成图片服务。包内点阵可独立渲染。

```sh
python -I -B -X utf8 tools/compare.py examples/form/helm_open.txt examples/form/helm_narrow.txt --out work/lesson/options.png
python -I -B -X utf8 tools/proof.py examples/form/helm_values.txt --max-colors 3 --lock examples/form/helm_open.txt --form --out work/lesson/value
python -I -B -X utf8 tools/proof.py examples/form/dawn_helm.txt --lock examples/form/helm_open.txt --form --axis 7.5 1 7.5 13 --out work/lesson/finish
```

观察 `work/lesson/options.png`。先遮住右边放大稿，看左侧的小图。A 保留有厚度的颊片和清楚的开口。B 的两端只剩单像素，看起来更像两根细脚。此练习选择 A，B 留作反例。`work/lesson/finish/dawn_helm.png` 应是 16×16、有 102 格前景，`_form.png` 能看到两侧轮廓对称，内部亮度向左上偏。颜色可以变，选形锁定后亮色不得改变开口位置。

每次复跑换一个空目录，工具会保护已生成版本。部署后可运行 `python -I -B -X utf8 -m unittest discover -s tests` 做自检。测试覆盖文件、图录、帧序与几何行为，审美需要看图。

## 再试一次换题创作

青瓷风铃是独立试用得到的练习。比较 [圆腹](../examples/form/chime_round.txt) 和 [外扩铃口](../examples/form/chime_flared.txt)。圆腹容易读成挂坠。外扩铃口留下清楚的下沿，细线与纸签负责表达悬挂方向。只检查 y=0 至 9 的铃身对称，合回朱红纸签时保留向右飘的动势。对照 [三阶稿](../examples/form/chime_values.txt) 和 [青瓷成稿](../examples/form/celadon_chime.txt)，思考怎样让浅釉与红签在不同背景下仍读得清。

```sh
python -I -B -X utf8 tools/compare.py examples/form/chime_round.txt examples/form/chime_flared.txt --out work/chime/options.png
python -I -B -X utf8 tools/proof.py examples/form/celadon_chime.txt --lock examples/form/chime_flared.txt --form --axis 7 0 7 9 --rows 0 9 --preview 16 --out work/chime/finish
```

## 陌生物品怎样拆题

拿到陌生名词，先想象用户会如何拿、看、打开或辨认它。用一句话描述「主块通过什么连接到哪块，哪里留空，最像什么，哪一处能排除误读」。用户指定结构优先。幻想物缺少实体时，按用途挑一种载体，例如能交付的誓言用封缄，持续消耗的记忆用带刻度的瓶，表示状态的回声用向外扩的断环。

```sh
python -I -B -X utf8 tools/collection.py --find "发光玻璃八音盒"
```

1. **外形**。盒体可借 `digital` 的分面。先定矮盒顶面与前壁，侧边留曲柄转动的空位。若剪影像提灯，削低底座、把提环改成偏心曲柄。
2. **材质**。查到「玻璃」和「发光」，只挑影响读图最大的一项做第一遍。按 `vial` 将短反光移到罩侧，罩心让给内部结构。第二遍再试芯光，若变成灯泡，降低亮芯面积。
3. **功能**。借 `music` 中心与外圈的关系画转盘，给曲柄留一处折角。遮住音符和最亮色后能读出上弦或旋转才进入上色。每项借一个处理，所有部件重画到同一视角。
4. **专名没命中**。查「缥缈之息」若只有改写提示，先决定品类。可饮用就查「长颈 玻璃 液体」，可佩戴就查「悬挂 琥珀 首饰」。若仍无对应，直接在空格上画一版突出容器、一版突出标志的剪影。比较时以用途为准。离线文本环境可直接在 [检索词表](routes.json) 查每行的词、组名、用法。

### 组合造型先让两个意思共用一处结构

如果题目里有两个可识别对象，先定谁决定用途，谁决定造型。茶壶得能看见壶嘴、壶盖、把手之间的关系。让鲸背充当壶腹，尾巴弯成把手，眼睛落在壶嘴根部。两种身份共用一个轮廓，少占一块空间。

先遮住眼睛与花纹，只看能否从盖子、出水口和把手认出器物。再挡住最抢眼的器物配件，看躯干与尾端能否读出动物。第一遍失败，先打开把手的孔，将嘴和把手拉到相对两侧。第二遍失败，先改背线、尾鳍与眼睛的位置。附件需要连接时，单独看 4 邻域和 8 邻域，圈出意外悬空、只靠一个角相触的位置，核实后再锁形。

对照 [低尾稿](../examples/form/whale_low.txt) 和 [尾鳍柄](../examples/form/whale_handle.txt)。低尾稿把柄孔压到一格，容易与鲸眼混淆。后者让尾鳍分叉，五格留白只用于手柄，把眼睛移到嘴根下。看 [三阶稿](../examples/form/whale_glaze_values.txt) 和 [蓝釉稿](../examples/form/whale_glaze.txt)，分清白腹与釉面短高光。这里增加了前景面积，识别用的空隙也更大。

```sh
python -I -B -X utf8 tools/collection.py --find "鲸鱼造型的蓝釉茶壶，透明底"
python -I -B -X utf8 tools/compare.py examples/form/whale_low.txt examples/form/whale_handle.txt examples/form/whale_glaze_values.txt examples/form/whale_glaze.txt --out work/whale/stages.png
python -I -B -X utf8 tools/proof.py examples/form/whale_glaze.txt --lock examples/form/whale_handle.txt --form --out work/whale/finish
```

其他例子也按这个顺序落笔。蝴蝶怀表用两翼作表盖，体轴作铰链。云朵书签让云团成为露出页顶的把手，下方留窄纸条和一个切角。若两个特征争同一个位置，优先保住用户强调的那一个，把另一个退到明暗层。

### 从检索到成稿，黄铜留声机

```sh
python -I -B -X utf8 tools/collection.py --find "黄铜喇叭 木质底座 留声机"
python -I -B -X utf8 tools/compare.py examples/form/gramophone_a.txt examples/form/gramophone_b.txt examples/form/gramophone_c.txt --out work/music/options.png
python -I -B -X utf8 tools/proof.py examples/form/gramophone_values.txt --max-colors 3 --lock examples/form/gramophone_c.txt --out work/music/values
python -I -B -X utf8 tools/proof.py examples/form/brass_gramophone.txt --lock examples/form/gramophone_c.txt --form --preview 16 --out work/music/finish
```

1. **借形**。用 `instruments` 的扩口，`material` 的短亮棱，`music` 的中心与外圈。弯管负责连接，唱片压成扁椭圆，省去音符。
2. **选形**。[A](../examples/form/gramophone_a.txt) 的 176 格几乎粘成一块。[B](../examples/form/gramophone_b.txt) 留出一条斜缝，但上半像台灯罩。[C](../examples/form/gramophone_c.txt) 抬高弯管、拉开唱片与喇叭，左端有向外打开的空隙。先用手遮住颜色看看能否顺着扩口找到转盘。146 格是这一稿的结果。相同面积也能把关键缺口填错。
3. **锁形**。[三阶稿](../examples/form/gramophone_values.txt) 保留管口最亮、盘面最暗。[成稿](../examples/form/brass_gramophone.txt) 让黄铜和木面共用一档暖色，转盘靠冷色唱标分离。在副本上把坐标 (11,4) 改成透明再用 `--lock` 检查，工具会指出这个弯管漏格。再看 [内腔过亮版](../examples/form/gramophone_flat.txt)。锁形仍通过，但扩口像实心。用这两次对照分别检查格子和画面。

```sh
python -I -B -X utf8 tools/compare.py examples/form/gramophone_flat.txt examples/form/brass_gramophone.txt --out work/music/cavity.png
```

## 两稿都合格时怎么选

先把两张小图在深浅底各看一次，记下第一眼认到的物品、吸引视线的位置和最可能的误读。保留与委托最贴近的那稿。若各有长处，去 [选稿和精修](finish.md) 看水母提灯的同形对照，或用 [材质练习](materials.md) 检查亮暗面。先判断哪种变化有用，再核对文件和差异。

## 改稿时按症状选技法

从上往下找到最早失效的地方。只改那一项，保留原稿，读 [艺术家课](artists.md) 的对应课次或 [资源包作者练习](minecraft.md) 的对应现象。锁形任务保留 Alpha，所有丢边、断线或加厚都在可修改范围内换色。若问题源于已锁形状，保留原约束并说明影响。

| 看到的现象 | 先试的动作与出处 | 用什么判定 |
|---|---|---|
| 只靠花纹认物，缩小成一坨 | 第八课先铺两个块，第一课比较外框占掉的空间 | 遮住纹样，仍看得出连接与开口 |
| 一边坠、斜边扭、正面胖 | [造型课](form.md) 拆开主件和附件，分别看重心、截面与腰部 | 换底、翻转后轮廓与受光都站得住 |
| 体积像纸片，细节却断掉 | 第九课只加厚最需要受光的那段，保留细链 | 1× 时接点清楚，孔隙仍通 |
| 边缘糊或有一圈黑铁丝 | JAPPA 练习先撤过渡，第二课让受光处的深边融入亮面 | 两种底上弧顶都完整，支点仍连续 |
| 弧线抖、亮边打结 | 第三课重排台阶，先修长轮廓，再收内亮线 | 镜像后不再出现突跳的凸点 |
| 明暗成同心圈、材质都像塑料 | 第四课压缩过渡，第五课比较稀疏反光，配合 Faithful 练习 | 三阶图有明确朝向，换同色相仍分得出材质 |
| 金属灰钝、晶体像彩豆 | 第六课试冷暖反射，第七课先定大切面，再放暗侧反光 | 暂时遮最高亮，仍保留硬面转折 |
| 每件单看漂亮，成套花乱 | 第十二课试共用暗色，按资源包练习并排看三件 | 认得出系列，也认得出各自用途 |
| 状态靠颜色猜 | Faithless 练习改符号位置、液位或缺口 | 打乱顺序看灰度仍能分辨 |
| 亮条像贴纸，循环尾帧卡顿 | 第十课让扫光跟面走，第十一课对照停顿与抽帧，复查 [帧序](motion.md) | 看最后一步到第一步，比较主体位置和局部变化 |

## 按任务选资料

| 遇到的情况 | 先看哪里 | 首先做的动作 |
|---|---|---|
| 画出来像另一个东西 | [造型课](form.md) 的删减练习 | 说出两个最容易混淆的名字，画出它们轮廓上唯一不同的地方 |
| 不知道配色和材质怎样取舍 | [分类课](items.md)、[原版观察](minecraft.md)、[食物课](food.md) | 一张负责轮廓，一张负责材质，取一个处理方式就回到空网格 |
| 斜着画总会歪，正着画总会胖 | [造型课](form.md) 的中轴、截面和负形 | 在明暗前做两版对照，判断问题在形体还是光照 |
| 同造型的多状态与动画 | [帧序与变体](motion.md) | 先圈定不动的区域，再规划允许变化的像素 |
| 只拿到了 ZIP，没有模组 | [工具说明](tools.md) 的图录命令 | 直接读本包的观察、案例和编目数据；`--sheet` 对第三方样本才需要额外本地资料 |

## 维护者如何复测新版本

视觉验收由项目指定的主代理完成。事先核实实际使用的模型，遵守项目对模型和代测的约定。无法确认时仅记录可复现的工具结果与样稿来源，视觉结论保留为待核实。

比较版本时从下面八道固定题选与变更相关的题。统一要求为原生 16×16、透明底、可编辑点阵与 PNG。先在干净会话中只给题面和指定版本的技能，记录实际模型、版本、工具和人工提示。把首次提交与返修分开。两个版本的同题首稿用 [匿名选稿](tools.md) 并排，先写第一眼的判断再打开对应表，允许平局和双双退回。

| 考点 | 固定题面 | 看图时追问 |
|---|---|---|
| 简单物品 | 一只奶油色贝壳纽扣，正面 | 两个穿线孔是否清楚，压低亮色后还像纽扣吗 |
| 复杂概括 | 一台木壳手摇缝纫机，微俯视 | 轮、底座、布料穿过的空隙能分开吗 |
| 斜向投影 | 红蓝相间的折叠躺椅，斜放 | 两侧支架与条纹是否服从同一投影 |
| 对称减重 | 正面双耳青铜香炉，三足 | 两耳孔与足间的背景是否清楚，肩部还有厚度吗 |
| 材质分离 | 胡桃木底座上的磨砂玻璃气压计 | 去色后还能指出木面与玻璃交界吗 |
| 组合造型 | 松果造型的铜提灯，微俯视，琥珀色灯芯 | 松果和灯共用了哪个部位，第一眼看到哪里 |
| 成套设计 | 同一邮局的印章、邮筒、邮票，各一张 | 缩小并排能看出系列关系，又能单独辨认用途吗 |
| 陌生题材 | 能装下一段回声的便携旅行纪念品 | 容纳和回声各由什么形状表达，最容易误读成什么 |

同一道题反复使用后，另留一题首次出现的新题检查迁移。题库只附验收角度。记录可写成「题号 / 阶段 / 版本与实际模型 / 图板字母 / 第一眼 / 具体丢失的特征 / 取舍 / 揭晓后的源稿路径」。具体作品和答案留在复测工作区。

- **首轮看图**。在 1× 说出物品和最先认出的部位，记录具体误读。组合题再说出第二种造型。去色后复看主次，切换深浅底复看孔隙。单独记录没有留住的用户要求。
- **复现**。从每份点阵重新导出 PNG，核对尺寸、透明度、选形与成稿一致性。若附件分离，先检查是否有明确理由。记录绘制和检查各自遗漏的步骤。
- **归因**。单次失误留作该次观察。用新的题目复现同类问题后，再把有用的修正写入通用流程。多次对照时保持题面和工具条件一致，分开看首次结果和纠正后的结果。

## 交给下一个创作者

只保留用户允许复用的稿件。分享时附一段简短说明，例如「提灯的圆环是指定形，芯光为试色。浅底和深底各看过，游戏内尚未看过」。他人的订单从自己的用途和偏好出发。若反馈只针对某张素材，把它留在该项目；若反馈在不同题材上反复出现，再提炼成通用动作。
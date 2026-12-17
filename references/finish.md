# 选稿与精修

新题先检验用途。接近完成时，先看原尺寸，找出最影响第一眼判断的一处，只为这件事改稿。用户已锁定外形时，所有分叉、开口、位移练习都留在教学样例里，成品只动允许的颜色与区域。

## 两份都好，选哪一份

1. **先遮答案**。让 [比稿工具](tools.md) 用 `--blind` 打乱稿件。先只看左侧小图。在两种底色上各说一次「这像什么，我先看到哪里，接下来看到哪里」。看过文件名或自己画过时，记录为自评。
2. **先排误读，再谈偏好**。题目点名的功能、角度、标志或主色丢失时先返工。两稿都达标，再比较哪个特征能同时交代结构、用途或材质。怀表若靠一圈装饰才能解释，就先让表冠与指针露出来。若用户要的是首饰感，翼面的精致反光才有更高优先级。
3. **检查取舍的代价**。把次亮处盖住。只损失花纹，主形反而更清楚，试着并色。若材质或状态也消失，保留它，改亮度或位置。浅底清楚、深底断掉时，先把那一小段边色拉回中间调。带纹理的物件允许局部高密度，同时留一块安静的整面。
4. **选或重做**。观察结果打平时保留更接近委托的稿，局部返工优先保留原稿。两稿误读相同，第三稿换主次关系或开口位置。不要平均拼合两份细节。先写下字母和一个可见理由，再打开对应表。已清晰且进一步改动只在放大图上有差别时，停止精修。

## 组合造型的三个入口

| 从哪里入手 | 画法 | 对照问题 |
|---|---|---|
| 共用轮廓 | 用能容纳另一物件的形体起稿。水母伞盖就是灯罩，蜗壳就是背包的外袋 | 拿掉点缀，外轮廓还透露两者的关系吗 |
| 共用动作 | 找两个物体共同的动作和连接点。蝶翼沿表壳两边展开，像打开的表盖。海螺八音盒沿壳心旋转 | 用一块暗面说明谁在前面。开合方向和连接点能对应上吗 |
| 共用空隙 | 用轮廓之间的背景画第二个形。鲸尾绕出提把，弯月的内弧留出秋千座位 | 临时填平那块空隙，失去的功能是否正是想表达的功能 |

**从提议到草稿**。先说出两个词分别最像什么，再做一个删减版。若只凭颜色和装饰才能看出第二层意思，给它一个能改变轮廓的部位。若组合后显得拥挤，让次要含义退到明暗层。画整套时，选一种共用的接缝、暗色或边缘厚度，保留各自的功能差别。

### 组合题先做两次遮挡

拿[雨滴胸针退稿](../examples/fusion/rain_pin_rejected.txt)看一倍小图。把文件名盖住，先写最像的物件。右上闭环、蓝白斜面、下面三串小点也能组成手提包。此时继续润色金边会强化提手的读法。

1. **只看载体**。暂时隐藏云和雨，保留金属底座。先画出有方向的横针、扣端和能追踪的遮挡关系。若剩下的形只能解释成提手、悬环或一条横杠，先改载体。
2. **只看意象**。暂时隐去金边。让云顶有一高一低的起伏，把散碎吊珠并成一颗上尖下圆的主滴。遮掉颜色后仍要说清水滴起于哪里、指向哪里。
3. **合回去查误读**。给两种身份各留一处独立证据，再指出共用的连接处。先看 1× 深浅底，再看放大图。若仍需看题名才能在手提包、吊坠和胸针间选一个，记为返工。换个题同样做一次，例如贝壳夜灯分别遮住珍珠与壳肋。

[上扣退稿](../examples/fusion/rain_pin_study.txt)的上六行已经逐格对称，水滴挂在最下方，原大仍像吊坠。换连接方式时，先把[扣座](../examples/fusion/rain_brooch_base.txt)移到下方，在两端之间给横针留整行。再把[雨云](../examples/fusion/rain_brooch_weather.txt)压在座上。看[合稿](../examples/fusion/rain_brooch.txt)时，先确认水滴的圆腹确实嵌入金座，再看横针与水滴之间还有没有一整条透底空隙。

对照时还要查**实际露出的部分**。隐藏雨云后看完整扣座，能发现底层画错。另取合稿副本，仅保留金属色号 `k r g o h i m l`，能发现云滴盖住了哪一段。若完整底层能读出横针，露出部分却只剩两颗金点，先移动遮挡处。最后在 1× 双底分辨胸针、吊坠和戒指。下扣稿用于练习遮挡。作者自评时，浅底上银针容易融入背景，金色回弯和蓝滴仍像镶石戒指，判返工。再试时先用单色区分针身和戒圈，再接回雨云。

```sh
python -I -B -X utf8 tools/compare.py examples/fusion/rain_pin_study.txt examples/fusion/rain_brooch_base.txt examples/fusion/rain_brooch_weather.txt examples/fusion/rain_brooch.txt --lineup --out work/brooch.png
```

作者熟悉题目时，必须保留最有竞争力的另一种读法。已经退回的方案都保留原来的错误记录。新稿另开轮次，先对照主形和连接，再核对装饰。

### 水母提灯，练习焦点选择

题面要求一盏水母形的提灯，蓝色伞盖，暖灯芯。先看图，再读下面的取舍。

```sh
python -I -B -X utf8 tools/compare.py examples/fusion/jelly_long.txt examples/fusion/jelly_dome.txt examples/fusion/jelly_drift.txt --blind work/jelly/forms.json --out work/jelly/forms.png
python -I -B -X utf8 tools/compare.py examples/fusion/jelly_lamp.txt examples/fusion/jelly_glare.txt examples/fusion/jelly_amber.txt --blind work/jelly/light.json --out work/jelly/light.png
python -I -B -X utf8 tools/proof.py examples/fusion/jelly_amber.txt --lock examples/fusion/jelly_drift.txt --form --out work/jelly/final
```

- [长直稿](../examples/fusion/jelly_long.txt) 两根等长粗线像脚。[卷须稿](../examples/fusion/jelly_dome.txt) 下部卷得密，容易先读成两只耳环。[宽伞稿](../examples/fusion/jelly_drift.txt) 将左右垂丝向外打开，中央留出连续的灯室。最下端错开，减少横向排队感。两侧细丝各有一处角接，八邻域整体相连。把它们加厚会压缩灯室两侧的留白。
- 在 [三阶稿](../examples/fusion/jelly_values.txt) 上找罩顶与灯芯这两处亮面。[通体亮稿](../examples/fusion/jelly_glare.txt) 暗底很热闹，浅底左边的垂丝却容易消失。[蓝罩稿](../examples/fusion/jelly_lamp.txt) 能读清伞盖，但罩顶的白光和灯芯接近。要求「先读到灯」时，保留 [琥珀稿](../examples/fusion/jelly_amber.txt)。它把白色收进芯部，外侧暖色隔开冷边，亮度集中在下半部。若委托强调水母的半透明质感，优先比较蓝罩稿。
- **换题**。把光芯遮住，再试着画一只会发光的风铃。保留上方的伞面与悬点，用下沿外扩和一张偏摆的纸签取代垂丝。缩小后若仍像水母，回到下缘轮廓。

### 蝴蝶怀表，练习对称与辨识

```sh
python -I -B -X utf8 tools/compare.py examples/fusion/watch_round.txt examples/fusion/watch_wings.txt examples/fusion/watch_open.txt --out work/watch/forms.png
python -I -B -X utf8 tools/compare.py examples/fusion/butterfly_watch.txt examples/fusion/watch_enamel.txt --blind work/watch/key.json --out work/watch/dials.png
python -I -B -X utf8 tools/proof.py examples/fusion/watch_enamel.txt --lock examples/fusion/watch_open.txt --axis 7.5 0 7.5 14 --form --out work/watch/final
```

[圆腹稿](../examples/fusion/watch_round.txt) 的肩和下摆连成一个圆块，像钱袋。[短翼稿](../examples/fusion/watch_wings.txt) 轮廓轻了，翼根却紧贴上环。[展翼稿](../examples/fusion/watch_open.txt) 把表冠与上翼隔开，腰部缩至八格，后翼末端收尖。两侧各 77 格是此稿的结果，查看正面平衡时还要看浅底上的后翼。

[三阶稿](../examples/fusion/watch_values.txt) 先让表盘形成亮面，去掉所有刻度。[第一稿](../examples/fusion/butterfly_watch.txt) 短针末端斜接，缩小容易成为散点。[珐琅稿](../examples/fusion/watch_enamel.txt) 让两针直角相接，表壳暖、翼面冷，后翼比上翼稍暗。用手盖住表盘仍读得出双翼，盖住翼尖仍有表冠和表针。两种身份都保住，才在左侧翼面留一点反光。

### 奶油色扣面的白斑

把[白斑稿](../examples/polish/button_spots.txt)、[哑光稿](../examples/polish/button_matte.txt)和[珠光稿](../examples/polish/shell_button.txt)放在同一底色看。第一稿在孔下各有两格近白色，缩小时像两块斑。第二稿去掉了斑，最高光也压得太低，缩小后与扣面融在一起。

三幅稿的最高亮区依次分成 3、1、1 组。第一幅有 4 格最亮像素贴着孔底。后两幅都清掉了白斑，但最亮处与孔下扣面的灰度差分别是 15 和 41。用这组对照练习区分高光的位置和强度，具体数值只用于复现这三稿。

锁住圆边和双孔，孔下接回扣面本色。在左上沿弧安排一簇明显高于本色的亮光，让内侧的暖色过渡托住它。右下顺圆边加一小段偏冷的反射，压在主光之下。先看 1× 深浅底能否同时看出光泽和双孔，再去色确认亮光连成一段。若仍有斑，只收碎光。若失去光泽，先拉开主光与相邻色的距离。

```sh
python -I -B -X utf8 tools/critique.py examples/polish/button_spots.txt examples/polish/button_matte.txt examples/polish/shell_button.txt --axis 7.5 --require-symmetry --out work/button/three.png
python -I -B -X utf8 tools/proof.py examples/polish/shell_button.txt --lock examples/polish/button_spots.txt --require-symmetry --form --out work/button
```

## 五个改动很小的练习

表中从练习副本改回对应成稿。坐标为 `(x,y)`，先看图说出误读，再核对右栏。在自己的作品里只借判断方法。格数是练习条件，遇到比例、透视或主块问题直接回到 [形体课](form.md)。

| 对照 | 哪处值得动 | 哪些情况下保留旧稿 |
|---|---|---|
| 1 格 · [蓝面](../examples/polish/eye.txt) → [鲸眼](../examples/form/whale_glaze.txt) | `(4,9)` 的深点把白腹和尾鳍连成动物的读法。先试用一个有意义的孤点取代一片斑纹 | 只要素面茶壶，或该点更像裂孔时，就保留净面 |
| 2 格 · [实心铜扣](../examples/polish/loop.txt) → [风铃提环](../examples/form/celadon_chime.txt) | 打开 `(7,1)`，再提亮 `(7,0)`。一处透明、一处改色。通过孔能看到背景 | 用户锁住实心轮廓时，只能改内部亮暗，保留实心扣 |
| 3 格 · [散开的亮点](../examples/polish/clasp.txt) → [背包扣](../examples/form/wayfarer_bag.txt) | `(7,8)`、`(6,9)`、`(7,9)` 把断开的黄点连成扣面。开合处比皮面先被看到 | 若主角是卷毯，压低扣件，不让它压过绑带 |
| 4 格 · [亮腔](../examples/polish/horn.txt) → [留声机](../examples/form/brass_gramophone.txt) | `(4,3)`、`(5,3)`、`(4,4)`、`(3,5)` 连成内腔。缩小后看喇叭口是否朝左上打开 | 若画的是实体铜片，暗腔会让表面破洞，此时保留亮面 |
| 5 格 · [断页](../examples/polish/pages.txt) → [潮汐书](../examples/form/tide_tome.txt) | 还原 y=8 的 x=12–13 与 y=9 的 x=9–11，接回斜向页边，让书签从页缝垂下 | 破损卷宗可保留断面，但前后两截的倾角仍要一致 |

```sh
python -I -B -X utf8 tools/compare.py examples/polish/eye.txt examples/form/whale_glaze.txt --max-changes 1 --out work/small/eye.png
python -I -B -X utf8 tools/compare.py examples/polish/loop.txt examples/form/celadon_chime.txt --max-changes 2 --out work/small/loop.png
python -I -B -X utf8 tools/compare.py examples/polish/clasp.txt examples/form/wayfarer_bag.txt --max-changes 3 --out work/small/clasp.png
python -I -B -X utf8 tools/compare.py examples/polish/horn.txt examples/form/brass_gramophone.txt --max-changes 4 --out work/small/horn.png
python -I -B -X utf8 tools/compare.py examples/polish/pages.txt examples/form/tide_tome.txt --max-changes 5 --out work/small/pages.png
```

大面积改动让形体先成立。定稿前再问一次「还剩哪一处让人误认？」能定位就做一次局部对照，原稿更清楚就撤回。定稿后按 [工具手册](tools.md) 读回导出的原尺寸 PNG。

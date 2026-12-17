# 成套物品与局部修改

画一套东西时，先决定哪两处能让人看出它们来自同一家店，再说出每件独有的形。画同一个物品的多个状态时，反过来想，先定哪些格子永远留在原位，再选一个能说明变化的动作。每个案例均为 16×16 原创点阵。

## 先看整套，再决定是否精修单件

练习题为同一家温室的种子袋、洒水壶和玻璃育苗罩。先查一遍全部特征，分别选纸袋封边、水管下方留白、罩内空间。统一使用孔雀绿和蜂蜜色，前者落在纸袋封条、壶腹与罩缘，后者放在纸面、壶箍与底座。分配比例不同，重复部位也不同。

```sh
python -I -B -X utf8 tools/collection.py --find "园艺种子袋、洒水壶和玻璃育苗罩" --all-matches
python -I -B -X utf8 tools/compare.py examples/garden/packet_tall.txt examples/garden/packet_lean.txt examples/garden/can_low.txt examples/garden/can_lift.txt examples/garden/dome_slim.txt examples/garden/dome_wide.txt --lineup --out work/garden/forms.png
```

| 先看小图 | 回到形体 | 再试一次取舍 |
|---|---|---|
| [种子袋](../examples/garden/packet_paper.txt) 是否像一张硬卡片 | [直立稿](../examples/garden/packet_tall.txt) 上下边太平。把[斜放稿](../examples/garden/packet_lean.txt)两条封边做成有厚度的斜带，[明暗稿](../examples/garden/packet_values.txt) 空出标签 | [首稿](../examples/garden/packet.txt) 封条、花标和底边的亮线相互争抢。让上沿连成一片青绿，只让花标跳出来。若只剩徽章，加宽纸面 |
| [洒水壶](../examples/garden/can_plain.txt) 是否被读成茶壶 | [低嘴稿](../examples/garden/can_low.txt) 的管下空隙太短。[高嘴稿](../examples/garden/can_lift.txt) 抬起出水端，保留把手孔。[明暗稿](../examples/garden/can_values.txt) 把亮面放在左肩 | [首稿](../examples/garden/can.txt) 的零碎黄点让壶腹像多了一个开关。撤掉中间金饰，保留整条下箍。管、把手和主体的三个方向重新分开 |
| [育苗罩](../examples/garden/bloom.txt) 是否像药瓶 | [窄稿](../examples/garden/dome_slim.txt) 颈部太长，内部只能容纳细线。[宽稿](../examples/garden/dome_wide.txt) 将顶钮接到拱肩，放宽底托。[明暗稿](../examples/garden/dome_values.txt) 给花冠留亮块 | 玻璃只沿外侧反光。让花瓣呼应纸袋印花。若看成一颗实心宝石，先把亮线从正中移到背光边缘，再核对花茎是否触土 |

```sh
python -I -B -X utf8 tools/compare.py examples/garden/packet_paper.txt examples/garden/can_plain.txt examples/garden/sprout.txt examples/garden/bud.txt examples/garden/bloom.txt --lineup --out work/garden/set.png
```

**看图顺序**。1× 先遮标题，检查是否能分清用途和生长阶段。2× 查孔、边和接点。灰度行按同一尺度转换，找出谁靠大面积白色抢走整套焦点。剪影行最后看。三件器物应有三种轮廓，育苗罩三阶段应重合。种子袋 126 格、洒水壶 109 格、育苗罩 148 格。小壶横向展开占满宽度，窄袋靠亮纸面获得分量。别为了等面积把壶嘴压短。

## 改状态前，先把允许动的地方圈出来

1. 在[幼苗底稿](../examples/garden/sprout.txt)上标出外壳、罩顶、铜边和土面。用独立的 [38 格掩码](../examples/garden/growth_mask.txt) 留出花冠、展开的叶片和根部。白底黑笔的整张不透明图会把全幅放开，掩码用透明背景。先按委托定范围，保留这份原始掩码。
2. 改成[花苞](../examples/garden/bud.txt)时让主茎升高，改成[盛开](../examples/garden/bloom.txt)时向两侧展开花瓣。三张同一尺度看灰度，低矮双叶、窄高花苞、宽亮花冠要能排序。只改花色时，灰度下相邻两帧容易混淆。
3. 每一版都和幼苗对照。`--edit-only` 核对范围外的可见像素，`--lock` 额外锁定轮廓和孔洞。这里花苞改变 18 格，盛开改变 27 格。数值只用来核对这组练习。若允许植物伸出盆口，掩码需提前覆盖新叶可能到达的背景，按用户要求选择是否锁整幅轮廓。

```sh
python -I -B -X utf8 tools/proof.py examples/garden/bud.txt --edit-only examples/garden/sprout.txt examples/garden/growth_mask.txt --lock examples/garden/dome_wide.txt --form --out work/garden/bud
python -I -B -X utf8 tools/proof.py examples/garden/bloom.txt --edit-only examples/garden/sprout.txt examples/garden/growth_mask.txt --lock examples/garden/dome_wide.txt --form --out work/garden/bloom
python -I -B -X utf8 tools/compare.py examples/garden/sprout.txt examples/garden/bud.txt examples/garden/bloom.txt --diff --out work/garden/change.png
```

**故意改错一次**。在盛开稿的副本把 `(7,0)` 从 `p` 换成 `g`，其他位置保留。罩顶轮廓相同，但这格属于金属顶钮。单独锁形会通过，加上区域检查会定位到 `(7,0)` 并停止写图。修复时退回原色。若目标格与外部共用色号，新增一个字符，只在允许范围里换字符。掩码本身留在原位置。

## 多件重绘时怎样发现一整组都画偏了

开画前对照物品的显示名、说明和原图，按用途排在一起。文件名可以用来定位原图，图标要让人认出游戏里实际出现的物品。先选组内最容易混淆的两件，在同一底色上遮住名字和颜色。为每件找出一处能用手指出来的区别，再展开同组其余画面。

| 小图暴露的问题 | 回到哪一步 | 怎样做对照 |
|---|---|---|
| 三条鱼都像斜着的叶子 | 从头腹向尾端逐格收窄，在尾柄之后重新展开。对比悬灯、扇尾和高背鳍各占多少格。把眼睛放回头部，在眼后留一块连续的身体 | 先并排看剪影，再盖住亮点。若尾鳍和身体糊成一块，或只靠一格碰在一起，重排尾根两侧的背景 |
| 香蕉像金属钩，手帕像宝石，绳索像圆饼 | 香蕉先画两条曲率不同的弧，在果柄和干尖收口。手帕让前襟遮住后襟，折线通向一个垂角。绳索先画背景穿过的孔，再画跨过另一股的短亮面 | 遮住高光看弧线和垂角。填平绳孔再比较，观察交叠处还能否顺着同一股走下去 |
| 濒坏的表像涂脏的圆片，仪器像彩色方盒 | 先画完整表盘、表环和指针，再把破口放到另一侧。仪器先定一条能读出的信号和一个外接件，删掉分散注意力的按钮 | 分别遮住破口和外接件，确认主体可读。对称的主体先单独查轴，装饰、破损和受光另看 |
| 发光图标只剩亮团，门和旋涡像同一颗宝石 | 先用暗块给亮芯留位置。可放置的门画门框、门洞和门槛，动态效果单独固定中心，挑一个亮端跟踪一圈 | 熄掉亮芯看载体，缩到 1× 看开口，再按实际帧序看两轮。若端点倒转或漂移，先调每一步的角度 |
| 文件齐全，小图仍有同一种误读 | 从空格各画两种能解释物品的造型。先选形，再单独手排三阶。比较材质时移动亮簇、改变遮挡或反光，单纯换色的版本只参与选色 | 在无标题的 1× 与 2× 图板上先说出两稿各像什么。若回答相同且都偏题，重画更少的大块。看过成稿后补的灰度图只用于检查明暗 |

### 从 64 格、32 格回到 16 格

- 原图先列出**关系**，不要只写名词。例如“金线分别从冠顶通向三个瓣尖”，比“有绿色、金色”更能检验回归。把用户点名的特征、决定品种的部位、可省略的纹理分开。由细节定义身份的物件在剪影阶段就为该细节留空。
- 64 格先看大面和附着点，32 格练习遮挡与空隙，最后在 16 格重新摆格。若最长边从 64 变成 16，原来 4 格的细线只够约 1 格，原来间隔 2 格的两条线可能黏住。优先合并同类重复纹饰，保留分叉、末端、开口和姿态。不要从下采样图直接上色。
- **洋伞示例**：先在绿色布上空出扇形分区，再检查金骨与冠顶是否相连、伞沿有没有凹口、回钩能否看见。预算紧时合并远侧伞骨，保住临近两瓣的分界。若金线缩成中央的一根直条，退到分区。一般简约伞按实际题面调整。
- **同题回归**。开工前固定当前最好或用户选定的旧稿，注明它解决了什么。先用[原大盲认](tools.md#原大盲认与细节回归)记录第一眼，再对原图、基线和新稿逐个确认。训练案例作基线时标明出处，退稿仅作反例。认出类别后还要核对决定款式的关系。例如壁装摄像头的镜口仍清楚，但原先连到右侧壁板的折臂改成了桌面底座，就要回到剪影重排支架。洋伞的两半面积相同，若金骨断开、花边消失，仍要回到伞面重新分瓣。

## 把方法借给新的委托

- 同一套旅行用品可以让水壶的扣环、地图的封印和望远镜的端面共用一个铜色。地图用宽浅面，镜筒用斜长轴，水壶留大把手孔。若三张都像同一个徽章，先撤掉装饰再选形。
- 同一台收音机的开关状态先固定外壳和旋钮，只改变指示区。试着用一横与两竖区分状态，先去色看一遍，再决定发光颜色。若只改屏幕，先画一张覆盖屏幕内侧的掩码，排除外框和反光。
- 只改旧稿的局部时，优先核实原文件、掩码与颜色限制。原图已明确锁定时，省去重新选形和重新上整套颜色的步骤。局部保护与匿名选稿可分开执行，详见 [工具手册](tools.md)。

# 一只杯子，十种材质

先看材质相近的一对。盖住杯耳，指一指最亮色旁边是什么、暗面有没有回光、纹理到转角时怎么收。把其中一个关系移到新物品上。所有例子都共用 [138 格杯形](../examples/materials/cup_shape.txt) 和五格把手孔。光从左上来，暗处靠右。矩阵里的数字是各稿独立的色号。坐标从左上 (0,0) 起。

## 五次容易认错的比较

| 对照 | 第一稿怎么画 | 换一种材料，保留什么，改哪里 | 缩小时看什么 |
|---|---|---|---|
| [黄铜](../examples/materials/brass.txt) 与 [铜绿](../examples/materials/patina.txt) | 口沿最窄处用亮金。杯壁亮斑紧靠深色竖面，下沿再露一段反光 | 保留弯曲器身和露铜边。在杯肩接一块偏青的旧表面，向右下逐级收窄，露出温暖的铜色 | 铜绿过碎像撒上彩点。暂时把青色连成整片，再退回少量缺口。黄铜若像洞，缩窄深色反射，留住下沿回光 |
| [青瓷](../examples/materials/celadon.txt) 与 [玉石](../examples/materials/jade.txt) | 青瓷把短白光嵌入左上宽亮面，亮簇顺弧向下收，下半靠中调过渡到足底 | 玉杯沿用宽亮面，换成更深的绿色，在右下背光边内侧补一片较亮的透色。亮片与最亮点隔开 | 遮掉底部几行，若两种几乎一样，优先复查背光侧的透色。加长顶部白线容易又读成釉面 |
| [玻璃](../examples/materials/glass.txt) 与 [冰](../examples/materials/frost.txt) | 玻璃中央留出一片暗净的内面，亮色分配给近边、远边和底部的折返 | 保留明亮厚底。冰的亮面斜穿杯身，在中心转折，深处也带亮蓝。两边保留不等宽的冷边 | 换到浅底，要能读出外壁。这里用实色模拟玻璃。若题目要求真实通孔，先在剪影里挖孔再锁形 |
| [胡桃木](../examples/materials/walnut.txt) 与 [藤编](../examples/materials/woven.txt) | 在杯壁沿纵向拉深浅纹。外侧暗缝延长，中央木纹在下方合回主面 | 杯口和底部仍是一整段。只在侧壁用错开的短横节交代交织，转弯处压暗，靠近把手处停止 | 纵纹平均铺满像栅栏，交织纹同亮像棋盘。先合并侧面，再比较纹理与杯口谁先被看到 |
| [玄武岩](../examples/materials/basalt.txt) 与 [紫晶](../examples/materials/amethyst.txt) | 粗石把明度收进窄范围，受光面分成几个大小不同的相邻块，深处尽量完整 | 紫晶让相邻明暗面沿两条不同斜线折返，暗面下方回一片明色。先画最大的切面再补小面 | 粗石在深底容易隐去把手，先提背光边的中调。晶面失去转折时先改斜线方向，最后才加白点 |

## 把材质带到别的物品

1. **辨面**。在自己的三阶稿上点出最朝光的面、背光面、反射回来的位置。圆面让亮区逐渐变窄，硬折面把明度跳变放在转角。只有三格的嵌件只保留最能分材质的一次跳变。
2. **分色**。同一片亮色放在不同邻色中效果会变。先锁主色，在副本上只改变亮色旁的中调。金属试暗接亮，釉面试亮接中，粗布试整片中调。对照第一眼的硬度。如果轮廓和受光都没问题，再试偏冷与偏暖两种反射。
3. **两种材质同框**。铜把手和玻璃瓶都需要亮边时，主角用一个连续亮簇，次角只截取一小段。在接缝处共用一档暗色，让亮边在接缝前结束。铜绿与青瓷并排，靠残留暖边和反光宽度区分。
4. **验证迁移**。只拿走处理关系。木杯的竖纹放到横向琴箱要转横，玻璃杯的厚底放到放大镜变成镜框内侧的反光，冰杯的亮折面放到冰块要服从新的棱角。把两稿临时去色看面，再回原色查看本色与焦点。三阶栏会分别拉开每张图的明暗范围，比较绝对亮度时看原色栏。

## 离线练习

```sh
python -I -B -X utf8 tools/compare.py examples/materials/celadon.txt examples/materials/jade.txt examples/materials/glass.txt examples/materials/frost.txt --blind work/cups/key.json --out work/cups/cool.png
python -I -B -X utf8 tools/compare.py examples/materials/walnut.txt examples/materials/woven.txt examples/materials/patina.txt examples/materials/brass.txt --out work/cups/warm.png
python -I -B -X utf8 tools/proof.py examples/materials/amethyst.txt --lock examples/materials/cup_shape.txt --form --out work/cups/stone
```

先选一对最容易混淆的，描述它们的亮面落在哪一侧，再看对应表。接着以同一份剪影试画一种新材料，例如白蜡。初稿让灯下的暖色停在薄边，再试把反差集中到侧壁。保留更接近题意的版本，写出哪处变化造成了判断。杯子是固定条件的原创实验，具体釉色、亮斑坐标与占用面积随物品变化。

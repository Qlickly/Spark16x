<p align="center">
  <img src="assets/spark16x.gif" width="100%" alt="Spark16x · 两盏水母提灯悬在星光下，湖面泛起涟漪">
</p>

<h1 align="center">Spark16x 仅CHATGPT 6.3 ASTRA</h1>
<p align="center"><strong>给 AI 编程助手的 Minecraft 风格像素画技能</strong><br>从一张 16×16 剪影开始，画出背包里的物品、能平铺的纹理和会动的特效。</p>
<p align="center">
  <a href="#快速开始">快速开始</a> · <a href="#一把会游泳的茶壶">造型</a> · <a href="#一只杯子的十种材质">材质</a> · <a href="#让像素动起来">动画</a> · <a href="references/tools.md">工具手册</a>
</p>

![莓果塔、鲸鱼茶壶、黄铜留声机、蝴蝶怀表、洒水壶、青瓷风铃与玻璃育苗罩](assets/shelf.png)

**每一格都能改。** Spark16x 把每个像素写成一个字符，把颜色放在点阵上方。可以让助手先画几版剪影，选好后锁住外形，自己接手改两格高光。动画也用同一套点阵，另写一份 JSON 安排每帧改哪里、停多久。

## 快速开始

### 交给助手画

在支持项目技能的工作区根目录运行以下命令。需要 Python 3.10 或更高版本，建议先激活虚拟环境。

```sh
git clone https://github.com/Qlickly/Spark16x.git .agents/skills/spark-16x
python -m pip install -r .agents/skills/spark-16x/requirements.txt
```

重新加载项目技能，调用名为 `spark-16x`。如果助手可以直接读文件，也可以让它打开 [SKILL.md](SKILL.md) 并按照里面的步骤作画。装好依赖后，绘制和检查可以在本地离线完成，无需另装像素画技能或游戏客户端。

> 用 Spark16x 画一盏水母形状的提灯。伞盖做灯罩，触须自然垂下，暖黄色灯芯透过蓝绿色外壳发光。先给我两张不同的剪影，选定后再上色。透明底，保留 16×16 原图、可编辑点阵和放大预览。

### 自己跑一遍

下面的命令从仓库根目录运行。如果按上面的方式安装，先进入 `.agents/skills/spark-16x/`。也可以单独下载仓库，在根目录执行 `python -m pip install -r requirements.txt`。

```sh
python -I -B -X utf8 tools/proof.py examples/fusion/jelly_amber.txt --preview 16 --out work/lantern
python -I -B -X utf8 tools/animate.py examples/loops/vial_spark.json --out work/potion
```

打开 `work/lantern/jelly_amber_preview.png` 看封面上的水母灯，打开 `work/potion/vial_spark.gif` 看瓶里的亮点。工具会保留已有输出，第二次试色时把输出目录换成 `work/lantern-02` 即可。

## 一把会游泳的茶壶

![鲸鱼茶壶从低尾剪影、尾鳍把手、三阶明暗到蓝釉成稿的四个步骤](assets/whale.png)

初稿的把手孔只有一格，缩小后很像一只眼睛。把尾鳍抬高、打开把手孔，鲸鱼和茶壶就能共用一条轮廓。最后在壶嘴下方点出真正的眼睛，让白肚皮和釉面反光各占一块。

[低尾初稿](examples/form/whale_low.txt) → [尾鳍把手](examples/form/whale_handle.txt) → [三阶明暗](examples/form/whale_glaze_values.txt) → [蓝釉成稿](examples/form/whale_glaze.txt)

```sh
python -I -B -X utf8 tools/proof.py examples/form/whale_glaze.txt --lock examples/form/whale_handle.txt --form --preview 16 --out work/whale-blue
```

`--lock` 会逐格核对外沿和内部开口。只想换釉色时，复制成稿，保留 `---` 下方的 16 行点阵，修改上方调色板中的 `b`、`c`、`l` 三个色号。

## 一只杯子的十种材质

![同一只杯子分别呈现黄铜、青瓷、玻璃、胡桃木、玄武岩、铜绿、玉石、冰、藤编与紫晶](assets/materials.png)

十只杯子共用 [138 格的外形](examples/materials/cup_shape.txt)。玻璃的亮边沿着杯壁走，冰的亮面斜切过杯身。试着遮住名字，只看高光旁边的暗色，能分清几种材料？

[打开十份点阵](examples/materials/) · [看五组材质对照](references/materials.md) · [练习只改一到五格](references/finish.md)

## 让像素动起来

| 晶面扫光 | 瓶中亮点 | 温室开花 | 水纹平铺 |
| :---: | :---: | :---: | :---: |
| ![晶体](examples/animation-v7/crystal_glint.gif) | ![药水](examples/animation-v7/vial_spark.gif) | ![育苗罩](examples/animation-v7/greenhouse.gif) | ![水纹](examples/animation-v7/water.gif) |
| [2 秒](examples/loops/crystal_glint.json) | [1.25 秒](examples/loops/vial_spark.json) | [2.5 秒](examples/loops/greenhouse.json) | [1.2 秒](examples/loops/water.json) |

点开时间就能看到播放表。想让药水每两秒闪一次，把 [首步停留](examples/loops/vial_spark.json) 的 `"time":12` 改为 `"time":27`。空闲时间增加 15 tick，亮点上浮的速度保持原样。

### 同一张底稿，三种环绕节奏

![从左到右是稀疏的余烬、彼此追逐的双焰和逆向翻卷的焰潮](assets/orbits.gif)

[余烬](examples/karambit-fire/cinders.json) 绕开底稿的全部实色格。[双焰](examples/karambit-fire/twin.json) 让两束火错开经过前景。[焰潮](examples/karambit-fire/surge.json) 反向运动，火星从末端分离。每版都有自己的编辑掩码，能单独调整火焰的路径和配色。

```sh
python -I -B -X utf8 tools/animate.py examples/karambit-fire/twin.json --scale 16 --out work/orbit
python -I -B -X utf8 tools/collection.py --strip work/orbit/twin.png
```

把 `twin.png` 竖帧条与 `twin.png.mcmeta` 放在一起。`twin.gif` 用来看实速循环，`twin_proof.png` 的最后一格标出回到开头时改变的像素。

## 找一条画法

| 想解决的问题 | 从这里开始 |
| --- | --- |
| 侧面角度不自然，或者一端太重 | [造型、透视与平衡](references/form.md) |
| 画一套种子袋、洒水壶和育苗罩 | [系列设计与局部修改](references/series.md) |
| 让食物有果肉、酥皮和酱汁的区别 | [食物与切面](references/food.md) |
| 让方块平铺时少一点重复感 | [纹理、尺度与接缝](references/minecraft.md) |
| 改善节奏、闪烁、火焰和流体 | [48 条动态画法](references/motion.md#动态画法) |
| 查脚本参数、点阵语法和输出文件 | [工具手册](references/tools.md) |

```sh
python -I -B -X utf8 tools/collection.py --find "蓝釉鲸鱼茶壶" --all-matches
python -I -B -X utf8 tools/effects.py 气泡 --mod spectrum --variants
```

[物品图录](references/collection.json) 收录 520 份静态参考的观察数据。[动效索引](references/effects.json) 记录 29 个模组的 689 条动画帧序，按变化区域与先后顺序归为 452 组。索引保留出处、版本与测量值，第三方贴图、模组和作者教学图留在各自的原始来源。仓库里的展示图由示例点阵制作。

<details>
<summary><strong>开发与验证</strong></summary>

从仓库根目录运行测试，检查点阵、透明度、锁形、局部修改、索引和动画时序。

```sh
python -I -B -X utf8 -m unittest discover -s tests
```

[技能入口](SKILL.md) · [上手练习](references/start.md) · [示例](examples/) · [工具](tools/) · [测试](tests/)

</details>

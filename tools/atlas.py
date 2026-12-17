"""Offline comparison atlas. Publish descriptors, never pixels or absolute paths."""
from collections import Counter, defaultdict
from hashlib import sha256, sha512
from io import BytesIO
from pathlib import Path
from statistics import median
from zipfile import ZipFile, BadZipFile
import argparse
import colorsys
import gzip
import json
import re
import runpy
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / 'references' / 'atlas.json.gz'
CACHE = Path.home() / '.narrafork' / 'spark16x-atlas'
WIDTH = 8
# Name cues are retrieval hints. A geometric fallback is never a material label.
TOPICS = {
    '鱼与水生物': 'fish salmon perch trout koi shark tuna bass carp cod eel snapper anchovy jellyfish clam oyster lobster crab prawn shrimp squid octopus ray jelly jellyfish starfish tilapia sardine minnow catfish',
    '玻璃与液面': 'bottle potion vial flask phial elixir perfume jar glass testtube tincture serum jug ampoule brew',
    '杯与饮料': 'drink coffee tea latte juice beer wine cocktail espresso shake soda milk smoothie mug cup lemonade cider whiskey brandy',
    '碗与汤盘': 'bowl soup salad stew plate dish broth porridge noodles ramen pasta pot rice gruel curry risotto',
    '面包与甜点': 'bread bun cake pie pizza tart bagel biscuit cookie sandwich donut pastry bagel pretzel baguette pudding waffle croissant muffin burger wrap pancake toast candy chocolate roll macaroon macaron popsicle',
    '水果与果串': 'fruit apple orange pear lemon lime peach plum cherry grape grapes coconut banana berry berries kiwi mango pineapple date strawberry blueberry melon watermelon pumpkin tomato avocado fig tangerine apricot',
    '蔬菜与根茎': 'carrot potato pepper beet beetroot leek onion corn vegetable cabbage garlic radish cucumber turnip lettuce ginger bean squash broccoli celery asparagus eggplant spinach artichoke',
    '生熟食物': 'meat cooked raw fishstick chicken beef pork bacon fillet steak egg sausage mutton ham cutlet kebab fried grilled roast roasted cheese butter smoked tofu',
    '籽粒与粉堆': 'seed seeds grain dust powder flour meal salt sugar peppercorn flakes grounds pile clump crumbs pollen ash',
    '花冠与叶片': 'flower rose tulip petal orchid lotus leaf leaves lily daisy herb sprig fern blossom lavender mint vine coral moss algae plant root kelp sprouts sprout bush clover sapling lilybell',
    '帽形与菌菇': 'mushroom fungi fungus shroom truffle cap toadstool morel',
    '书册与页边': 'book tome diary manual notebook guide ledger lexicon grimoire codex atlas journal encyclopedia',
    '纸张与票券': 'paper map scroll page letter ticket contract sheet blueprint note parchment certificate envelope poster flyer diagram document',
    '证章与卡片': 'card badge sigil emblem token rune stamp logo seal icon symbol glyph banner flag pattern sign',
    '表盘与镜片': 'dial gauge compass clock watch meter lens mirror monocle goggles glasses camera scope monocular spyglass',
    '纺织与软包': 'cloth string silk fabric textile blanket scarf wool textile towel pillow sleeping bag pouch backpack pack cushion carpet bedding leather hide sack sail tent canvas',
    '绳链与开口': 'lead rope thread chain cord yarn hook knot net loop link lasso line cable wire coil spool string',
    '圆环与吊坠': 'ring pendant locket necklace amulet earring bracelet choker belt bauble charm trinket band loop relic talisman',
    '头饰与面罩': 'helmet mask hood hat head crown tiara headband visor headphones earmuffs hairpin',
    '衣领与肩部': 'chestplate robe tunic armor shirt coat chestpiece dress jacket vest cape cloak harness wings elytra suit',
    '足与手套': 'boots boot leggings pants shoe shoes socks trousers glove gloves gauntlet mittens sandals feet',
    '羽毛与翅片': 'feather wing quill plume fan butterfly moth bee beetle insect dragonfly',
    '发光与火焰': 'lantern candle lamp torch flame fire bulb light soul spark glow flare ember star firefly wisp',
    '球体与核心': 'orb pearl eye ball sphere globe ball core singularity moon heart egg vortex globe globe seedpod',
    '晶体与碎片': 'crystal shard prism gem ruby topaz emerald sapphire quartz geode amethyst diamond jewel fragment opal agate cluster',
    '矿料与锭块': 'ingot bar ore chunk nugget alloy brick raw scrap metal lump clump pebble clay rock stone coal',
    '货币与圆片': 'coin disk disc record currency medal medallion plate money chip banknote',
    '机械齿轮': 'gear cog cogwheel sprocket wheel bearing rotor turbine propeller screw bolt component motor machine engine piston mechanical pipe shaft spring wrench pump drill',
    '仪器与电路': 'circuit battery terminal controller cell processor module upgrade board remote monitor tablet drive device scanner sensor chip configurator tool machine capacitor card oscillator charger',
    '木器与手工具': 'pickaxe shovel hoe brush broom hammer saw tongs chisel shears scissors pick hammer bucket key tool brush rod stick flute hoe rod cane handle staff wand paddle',
    '容器与箱体': 'basket chest box crate can barrel case canister tank pot vase cauldron pot toolbox lantern tray',
    '车船与交通': 'car train wagon cart boat rail aircraft plane rocket bike bicycle glider raft vehicle minecart ship airship boat',
    '生物与掉落物': 'bone tooth scale fang flesh horn tail hide fur shell skull claw antler spine tusk paw tentacle hide blood skull skin',
    '乐器与声音': 'music violin guitar string drum horn flute trumpet speaker musicbox piano saxophone sound melody banjo',
}
NAMES = {name: set(terms.split()) for name, terms in TOPICS.items()}
HUES = '红 橙 黄 黄绿 绿 青绿 青 天蓝 蓝 紫 品红 玫红'.split()
# Conservative intake for the static standalone catalogue. Keep sequences in the motion course.
SKIP = re.compile(r'overlay|underlay|placeholder|bucket_content|^part/|^tools/parts/|^(?:gui|cast|red_sand_cast)/|_tint$|/tint$|/layer[0-9]+|_generated$|_pulling|_standby|_stage[0-9]|_model$|_blank$|_mask_[0-9]+|_frame[0-9]+|_frame$|_paint$|_colorable$|_silhouette$|_head_layer$|blade|knives|bowstring|pickaxe_head|_hilt$|_grip$|sword|gunpowder|explosive|pistol|rifle|firearm|musket|grenade|arrowhead|gun_|_gun|_ammo|cannon|shuriken|shotgun|crossbow|warhammer|longbow|scythe|spear|sabre|saber|_katana|mace_|_mace$|_knife|_dagger|_axe$|^axe$|_rapier|throwing|trident|weapon|_whip|_lance$|spawn_egg|^tool/|/parts/|^parts/|(?:^|[/_])(?:empty|missing|dummy|debug|layer|mask_layer|template|test|broken_layer|outline|silhouette|gui|frame|icon_background|sprite|blade|gun|firearm|cannon|explosive|bomb|ammo|bow|arrow|missile|dagger|rifle|weapon|revolver|pistol|cartridge|rocket|hatchet|grenade|spear|saber|crossbow|sword|knife|katana|axe|scythe|throwing|shotgun|launcher)(?:[/_]|$)|_\d+$')
REVIEWS = ROOT / 'references' / 'reviews.json'

def subject(name, w, h, area, holes, tilt):
    words = set(re.split('[^a-z0-9]+', name.split(':')[-1].lower()))
    if words & {'fillet','fried','cooked','roast','roasted','cut','sliced','barbecue','smoked','baked','roll','raw'}: return '生熟食物'
    if words & {'soup','stew','dish','bowl','porridge','salad','broth'}: return '碗与汤盘'
    if words & {'juice','smoothie','tea','coffee','cocktail','shake','cider','wine'}: return '杯与饮料'
    if words & {'pie','cake','cookie','bread','sandwich','tart','muffin'}: return '面包与甜点'
    if words & {'bucket','basket','crate'}: return '容器与箱体'
    if words & {'boat','raft','minecart'}: return '车船与交通'
    if words & {'sign','door','trapdoor'}: return '木牌与门面'
    if words & {'plushie','plush','cushion'}: return '纺织与软包'
    if words & {'pickaxe','shovel','hoe'}: return '木器与手工具'
    if any(t.endswith('fish') for t in words): return '鱼与水生物'
    for key, keys in NAMES.items():
        if keys & words:
            return key
    if holes >= 4: return '内孔与留白'
    if abs(tilt) >= 55: return '斜向长形'
    if h * 2 >= w * 3: return '竖长轮廓'
    if w * 2 >= h * 3: return '横宽轮廓'
    if area >= w * h * .8: return '密实大面'
    return '复合轮廓'

def hue(rgb):
    h, s, v = colorsys.rgb_to_hsv(*(c / 255 for c in rgb))
    if s < .14 or v < .14: return '中性'
    if h < .13 and v < .66: return '褐'
    return HUES[int(h * 12 + .5) % 12]

def signature(image, name):
    """Separate exact, re-colour and outline equivalence. Ignore hidden RGB and padding."""
    if image.size != (16, 16) or getattr(image, 'n_frames', 1) != 1: return None
    rgba = image.convert('RGBA')
    if set(rgba.getchannel('A').tobytes()) != {0, 255}: return None
    rect = rgba.getbbox()
    crop = rgba.crop(rect)
    w, h = crop.size
    mask = np.asarray(crop.getchannel('A')) > 0
    area = int(mask.sum())
    if area < 12: return None
    visible = np.asarray(crop.convert('RGB'))[mask]
    seq = [tuple(map(int, color)) for color in visible]
    counts = Counter(seq)
    if len(counts) < 3: return None
    base = bytes([w, h]) + np.packbits(mask).tobytes()
    lookup = {color: k for k, color in enumerate(counts)}
    pattern = base + bytes(lookup[c] for c in seq)
    exact = base + visible.tobytes()
    holes = int((ndi.binary_fill_holes(mask) & ~mask).sum())
    y, x = np.nonzero(mask)
    cov = (x - x.mean()) * (y - y.mean())
    tilt = round(100 * float(cov.mean()) / max(.01, float(x.std()*y.std())))
    value = np.asarray(crop.convert('L'))[mask]
    main = counts.most_common(3)
    dominant = Counter()
    for color, count in counts.items(): dominant[hue(color)] += count
    colors = [k for k, unused in dominant.most_common(2)]
    kind = subject(name, w, h, area, holes, tilt)
    metrics = [w, h, area, len(counts), round(sum(q for _,q in main)*100/area),
               holes, tilt, int(np.ptp(value)), round(100*area/(w*h))]
    return dict(subject=kind, hues=colors, measures=metrics, digest=sha256(exact).hexdigest(),
                layout=sha256(pattern).hexdigest(), outline=sha256(base).hexdigest())

def textures(archive):
    with ZipFile(archive) as z:
        for item in sorted(z.infolist(),key=lambda t:t.filename):
            match = re.fullmatch(r'assets/([a-z0-9_-]+)/textures/item/([a-z0-9_./-]+)\.png',item.filename)
            if not match or '..' in item.filename or item.file_size > 1048576: continue
            if item.filename+'.mcmeta' in z.NameToInfo: continue
            raw = z.read(item)
            if raw[:8] != b'\x89PNG\r\n\x1a\n' or raw[16:24] != b'\0\0\0\x10'*2: continue
            with Image.open(BytesIO(raw)) as im:
                yield ':'.join(match.groups()), im

def pack_records(folder):
    for file in sorted(folder.glob('*.study.zip')):
        with ZipFile(file) as z:
            if 'source.json' not in z.NameToInfo: continue
            if z.getinfo('source.json').file_size > 65536: raise ValueError('来源记录过大')
            meta = json.loads(z.read('source.json'))
        if meta['slug']+'.study.zip' != file.name: raise ValueError('来源与缓存文件名不一致')
        yield file, {k:meta[k] for k in ('slug','project','release','filename','sha512','license','title')}

def batches(entries):
    """Non-overlapping peer sets, one layout per atlas, at least four outlines per set."""
    groups = defaultdict(list)
    for k,row in enumerate(entries): groups[row['subject']].append(k)
    for topic,ii in sorted(groups.items()):
        # Order by axis, compactness and then palette size. Spread repeated outlines over different sheets.
        def order(i):
            w,h,area,colors,share,holes,tilt,spread,fill = entries[i]['measures']
            return (tilt//30,w-h,holes//4,fill//10,colors,area)
        pool = sorted(ii,key=order)
        while len(pool)>=WIDTH:
            part=[];seen=set();repeat=[]
            for i in pool:
                shape=entries[i]['outline']
                if shape in seen: repeat.append(i);continue
                seen.add(shape);part.append(i)
                if len(part)==WIDTH:break
            if len(part)<4:break
            part.extend(repeat[:WIDTH-len(part)])
            yield [topic,part]
            used=set(part);pool=[i for i in pool if i not in used]

def build(packs):
    sources=[];rows=[];exact=set();patterns=set();shapes=Counter();raw=0;excluded=Counter()
    for path,meta in packs:
        idx=len(sources);sources.append(meta)
        for name,art in textures(path):
            raw+=1
            if SKIP.search(name.partition(':')[2]):
                excluded['auxiliary_or_sequence']+=1;continue
            d=signature(art,name)
            if d is None:
                excluded['coverage_or_palette']+=1;continue
            if d['digest'] in exact:
                excluded['same_pixels']+=1;continue
            exact.add(d['digest'])
            if d['layout'] in patterns:
                excluded['palette_swap']+=1;continue
            patterns.add(d['layout'])
            if shapes[d['outline']]>=8:
                excluded['outline_quota']+=1;continue
            shapes[d['outline']]+=1
            d.pop('layout');d.update(source=idx,name=name);rows.append(d)
    groups=list(batches(rows))
    counts=dict(screened=raw,exact=len(exact),layouts=len(patterns),retained=len(rows),outlines=len(shapes),sets=len(groups),excluded=dict(excluded))
    return dict(version=1,counts=counts,sources=sources,entries=rows,groups=groups)

def load(index=INDEX):
    with gzip.open(index,'rt',encoding='utf8') as f: data=json.load(f)
    if data.get('version')!=1:raise ValueError('索引版本不匹配')
    return data

def write(data,index):
    raw=json.dumps(data,ensure_ascii=False,separators=(',',':')).encode()
    with index.open('xb') as f:f.write(gzip.compress(raw,compresslevel=6,mtime=0))

def sheet(rows,sources,folder,out, *, blind_key=None):
    images=[];study=runpy.run_path(str(ROOT/'tools'/'study.py'))
    if blind_key is not None:
        from random import SystemRandom
        if len(rows)>12: raise ValueError('每张匿名评审板最多 12 件')
        if blind_key.resolve()==out.resolve() or blind_key.exists() or out.exists():
            raise ValueError('匿名图板与对应表需要两个新路径')
        rows=list(rows)
        SystemRandom().shuffle(rows)
    reader=runpy.run_path(str(ROOT/'tools'/'collection.py'))['read_art']
    for row in rows:
        meta=sources[row['source']];slug=meta['slug'];jar=meta['filename']
        if not re.fullmatch('[a-zA-Z0-9._-]+',slug) or any(x in jar for x in ('/', '\\', ':')):raise ValueError('非法来源路径')
        file=folder/(slug+'.study.zip')
        if not file.exists():
            file=folder/jar
            if not file.is_file() or sha512(file.read_bytes()).hexdigest()!=meta['sha512']:
                raise ValueError('需要匹配的本地发布包或学习缓存 '+slug)
        with ZipFile(file) as z: im=reader(z,row['name'])
        sig=signature(im,row['name'])
        if not sig or sig['digest']!=row['digest']:raise ValueError('图像与记录不符 '+row['name'])
        images.append((row['name'].split(':')[-1].split('/')[-1][:28],im))
    if blind_key is None:
        study['study_sheet'](images,out)
        return
    critique=runpy.run_path(str(ROOT/'tools'/'critique.py'))
    images=[im for _,im in images]
    report=critique['inspect'](images)
    key={r['label']:dict(name=data['name'], digest=data['digest'], grade=grade(data),
                         source=sources[data['source']]['release']) for r,data in zip(report['items'],rows)}
    blind_key.parent.mkdir(parents=True,exist_ok=True)
    critique['board'](images,report,out)
    try:
        with blind_key.open('x',encoding='utf8') as stream:json.dump(key,stream,ensure_ascii=False,indent=2)
    except OSError:
        out.unlink(missing_ok=True)
        raise

GRADES = ('精选', '专项', '反例', '排除', '待审')


def reviewed(data, records):
    """A review belongs to one visible artwork, not a slug, source or group."""
    by_key = {(r['name'], r['digest']): r for r in data['entries']}
    seen = set()
    for note in records:
        key = note['name'], note['digest']
        if key not in by_key or key in seen:
            raise ValueError('重复或过期的审图记录：' + note['name'])
        if note['grade'] not in GRADES[:-1] or not all(note.get(k, '').strip() for k in ('observation', 'recheck')):
            raise ValueError('需要分级、可见理由和复查动作')
        tags = note.get('tags', [])
        if not isinstance(tags, list) or (note['grade'] == '精选' and not any(t.strip() for t in tags)):
            raise ValueError('精选图必须写明适用题材')
        local = note.get('local_only', [])
        if not isinstance(local, list) or any(tag not in tags for tag in local):
            raise ValueError('局部标签须来自该图的审图标签')
        seen.add(key)
        by_key[key]['review'] = {k: note[k] for k in ('grade', 'tags', 'observation', 'recheck')}
        if local:
            by_key[key]['review']['local_only'] = local
    return Counter(grade(r) for r in data['entries'])


def grade(record):
    return record.get('review', {}).get('grade', '待审')


def query(data, term='', color='', limit=8, level='精选', *, local=False, prefer=None):
    if not 1 <= limit <= 32: raise ValueError('单次查阅 1 至 32 个样本')
    if level not in GRADES: raise ValueError('未知审核分级')
    term = term.strip()
    card = subject_card(term) if term else None
    matches = []
    for row in data['entries']:
        if grade(row) != level or (color and color not in row['hues']): continue
        review = row.get('review', {})
        tags = review.get('tags', [])
        if not local and card and 'local_only' in review:
            tags = [tag for tag in tags if tag not in review['local_only']]
        english = row['name'].split(':')[-1].lower()
        # A known subject needs a reviewed tag or the complete filename for a positive match.
        filename = english.rsplit('/', 1)[-1]
        word_match = (not card or level != '精选') and term.lower() in re.split('[^a-z0-9]+', english)
        if term in tags or term.lower() == filename or word_match: priority = 0
        elif card and card['name'] in tags: priority = 1
        elif (not card or level == '待审') and (term in row['subject'] or any(term in t for t in tags)): priority = 1
        elif term and term.lower() in english and level != '精选': priority = 2
        else: continue
        if row['name'] == prefer and term in tags:
            priority = -1
        matches.append((priority, row))
    used = set(); chosen = []; other = []
    for _, row in sorted(matches, key=lambda pair: pair[0]):
        if row['outline'] in used:
            other.append(row);continue
        used.add(row['outline']);chosen.append(row)
        if len(chosen) == limit: break
    return (chosen + other)[:limit]


vocabulary = runpy.run_path(str(ROOT/'tools'/'subjects.py'))
subjects = vocabulary['subjects']
subject_card = vocabulary['subject_card']


def subject_guide(term=''):
    """Show related silhouettes together without reading the pixel catalogue."""
    cards = subjects()
    family = term.strip()
    if family and not any(c['family'] == family for c in cards.values()):
        card = subject_card(term)
        if not card:
            raise ValueError('未找到题材或分类，请用 --subjects 查看目录')
        family = card['family']
    guide = {}
    for name, card in cards.items():
        if not family or card['family'] == family:
            guide.setdefault(card['family'], {})[name] = card['cue']
    return guide


def local_studies(data, card, limit=8):
    """List narrowly scoped analogies with their real rating and provenance."""
    result = []
    seen = set()
    for term, use in card['borrow'].items():
        for row in query(data, term, limit=limit, local=True, prefer=card.get('reference')):
            if row['digest'] in seen:
                continue
            seen.add(row['digest'])
            result.append({'term': term, 'name': row['name'], 'use': use,
                           'source': data['sources'][row['source']]['release'],
                           'grade': grade(row), 'observation': row['review']['observation']})
            break
        if len(result) >= limit:
            break
    return result


def workflow(terms):
    """One object per term; retain unknown modifiers and separate evidence from local cues."""
    lib=runpy.run_path(str(ROOT/'tools'/'collection.py'))
    rows=[]
    for term in terms:
        term=term.strip()
        if not term:raise ValueError('请逐件填写题名')
        card=subject_card(term)
        parts=[card['name']] if card else [r['名称'] for r in lib['subject_hints'](lib['request_text'](term),True)]
        item={'题面':term,'完整命中':bool(card),'局部候选':parts if not card else []}
        if card:
            item.update(复查=card['keep'],误读=card['reject'],起稿=card['draw'])
            if card.get('dial'):
                item['结构复检']='proof.py --dial '+card['dial']+' --recenter'
                item['返工']='先查盘形与针根，合格单色底自动移针；混色、错壳或断带先退回对应层重画，再复检导出 PNG'
            if '局部观察取自' in card['basis']:item['借例范围']='仅取局部，具体款式另查实物'
        else:
            item['缺卡查证']={'检索词':[term+' 实物 正面 侧面',term+' 博物馆 馆藏 结构',term+' 制造商 图册'],
                              '执行':'由当前助手联网打开原页，核对款式、支撑、开口和比例，记录来源与画稿取舍；离线标待核实'}
        if len(parts)>1 or card and card.get('combined'):
            item['组合拆解']='核实主物和附属身份；比较共用部件与改变连接两稿，分别遮挡复查'
        if parts:
            name=parts[-1]
            family=subjects()[name]['family']
            studies=('手表 闹钟 秒表 布谷鸟钟 怀表 挂钟','相机 收音机 磁带 老式电视机',
                     '摩卡壶 法压壶 手摇磨豆机 咖啡滤杯',
                     '圆框眼镜 潜水面镜 泳镜 眼镜 护目镜 方框眼镜 夹鼻眼镜',
                     '甜甜圈 救生圈 贝果 游泳圈 呼啦圈',
                     '玻璃冷水壶 量壶 水壶 法压壶 醒酒器',
                     '灯塔 烟囱 水塔 石灯笼 路灯',
                     '放大镜 乒乓球拍 团扇 网球拍',
                     '棒棒糖 麦克风 拨浪鼓 街机摇杆',
                     '铅笔 画笔 毛笔 彩色铅笔 蘸水笔',
                     '手电筒 潜水手电 单筒望远镜 露营灯')
            group=next((s.split() for s in studies if name in s.split()),None)
            # A card's actual confusion is more helpful than the first items in its family.
            other=re.match(r'像(.+?)时',subjects()[name]['reject'])
            neighbor=subject_card(other[1]) if other else None
            choices=([neighbor['name']] if neighbor else []) + (group or [])
            choices.extend(k for k,v in subjects().items() if v['family']==family)
            item['近形候选']=[k for k in dict.fromkeys(choices) if k not in parts and k in subjects()][:3]
            if card and card.get('diagonal_study'):
                item['适用构图']='左下至右上的 45 度镜像练习，换视角时重选范围和轴线'
                item['结构复检']='proof.py --axis 0 15 15 0 --require-diagonal --joined'
                item['练习稿']=card['study']
                item['选形对照']=card['diagonal_study']
            lessons = {k:subjects()[k]['surface_study'] for k in parts if 'surface_study' in subjects()[k]}
            if lessons:
                item['材质练习']='；'.join(f'{k}：{v}' for k,v in lessons.items())
            if card and card.get('diagonal_study') and card.get('surface_body'):
                item['结构复检']+=' --body '+card['surface_body']
                item['适用构图']+='；示例单查框柄，镜内反光独立复查。自画款换成自己的框柄掩码'
            if card and card.get('aperture'):
                item['结构复检']='proof.py --aperture '+card['aperture']
                item['适用构图']=card['scope']
        rows.append(item)
    result={'逐件':rows,'交付前':'分查主体、内形锚点和附件；退稿保留，重画后复测原大双底和灰度'}
    if len(rows)>1:result['组图复查']='按用途拆组；--contrast 比较近形，compare.py --lineup 去色看主差别，共同误读先停组纠偏'
    return result


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('term',nargs='?',default='');parser.add_argument('--group',type=int)
    parser.add_argument('--index',type=Path,default=INDEX);parser.add_argument('--cache',type=Path,default=CACHE)
    parser.add_argument('--hue',default='');parser.add_argument('--sheet',type=Path);parser.add_argument('--limit',type=int,default=8)
    parser.add_argument('--grade',choices=GRADES);parser.add_argument('--reviews',type=Path,default=REVIEWS)
    parser.add_argument('--blind',type=Path,help='仅展示匿名图板，将名称、来源及摘要另存为新文件')
    guide = parser.add_mutually_exclusive_group()
    guide.add_argument('--subjects',action='store_true',help='列出题材目录，或按名称、别名、分类对照辨认要点')
    guide.add_argument('--families',action='store_true',help='按分类列出题材数量')
    guide.add_argument('--contrast',nargs='+',metavar='题材',help='并排复查 2 至 8 种物品的区别、起稿与误读')
    guide.add_argument('--coverage', nargs='*', metavar='题材', help='按完整词核对场景清单或指定的题材，列出待补词')
    guide.add_argument('--scene', metavar='场景', help='按场景浏览题材、命中别名和待补词')
    guide.add_argument('--workflow',nargs='+',metavar='题名',help='逐件分流：整物、待联网、局部候选、近形和回检')
    args=parser.parse_args(argv)
    if args.workflow or args.subjects or args.families or args.contrast or args.coverage is not None or args.scene is not None:
        if args.group is not None or args.grade or args.hue or args.blind or args.sheet:
            parser.error('题材目录与分级、图板请单独使用')
        if args.term and not args.subjects:
            parser.error('分类统计与对照请省略位置参数')
        if args.workflow:
            result = workflow(args.workflow)
        elif args.coverage is not None:
            result = vocabulary['coverage'](args.coverage) if args.coverage else vocabulary['scene_coverage']()
        elif args.scene is not None:
            groups = vocabulary['scenes']()
            if args.scene not in groups:
                parser.error('未知场景，可选 ' + '、'.join(groups))
            result = vocabulary['coverage'](groups[args.scene])
            result['题材'] = {name: subjects()[name]['cue'] for name in result['正名与别名'].values()}
        elif args.families:
            result = Counter(card['family'] for card in subjects().values())
        elif args.contrast:
            result = vocabulary['contrast'](args.contrast)
        else:
            result = subject_guide(args.term)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return
    data=load(args.index)
    if args.blind and not args.sheet:parser.error('--blind 需要指定 --sheet')
    records=json.loads(args.reviews.read_text(encoding='utf-8-sig'))
    counts=reviewed(data,records['items'])
    info={'counts':data['counts'],'分级':counts,'审核':records['method']}
    if args.group is not None:
        if args.term or args.hue or args.grade:parser.error('编号查原始对照组，请单独使用 --group')
        if not 1<=args.group<=len(data['groups']):raise ValueError('对照组编号越界')
        topic,idx=data['groups'][args.group-1];info['自动分组']=topic;info['用途']='对照观察，按各项分级取舍'
        rows=[data['entries'][i] for i in idx if grade(data['entries'][i])!='排除']
    elif args.term or args.hue or args.grade:
        card = subject_card(args.term) if args.term else None
        level = args.grade or '精选'
        rows = query(data, args.term, args.hue, args.limit, level)
        if args.term and not args.blind and not args.sheet:
            info['工作流'] = workflow([args.term])['逐件'][0]
        if card and not args.blind:
            info['题材卡'] = card
            if not rows and level == '精选':
                info['仅借局部'] = local_studies(data, card, args.limit)
                info['专项与反例'] = {g: [r['name'] for r in query(data, card['name'], limit=3, level=g)]
                                  for g in ('专项', '反例')}
        if not rows:
            info['提示']=('缺完整题材卡，按工作流先查实物，局部候选只借单项。' if args.term and not card else
                          '此条件下没有对应等级的样本。改用近形词，或显式选择 --grade 专项、待审或反例。')
    else:
        rows=[];info['自动题材']=Counter(r['subject'] for r in data['entries'])
    if rows:
        info['measures']=['宽','高','面积','颜色数','前三色占比','内孔面积','坐标相关系数×100','灰度极差','外框填充率']
        info['items']=[dict(name=r['name'],source=data['sources'][r['source']]['release'],tones=r['hues'],data=r['measures'],review=r.get('review',{'grade':'待审'})) for r in rows]
    if args.sheet:
        if not rows:raise ValueError('没有此等级的图像可排版')
        sheet(rows,data['sources'],args.cache,args.sheet,blind_key=args.blind)
        if args.blind:info={'匿名样本数':len(rows)}
    print(json.dumps(info,ensure_ascii=False))


if __name__=='__main__':
    try:main()
    except (OSError,ValueError,KeyError,BadZipFile) as error:sys.exit(str(error))

"""Issue drawing questions separately from the rubric and check native submissions."""
import argparse
import json
from pathlib import Path
import runpy
import sys

import numpy as np
from PIL import ImageColor
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
BANK = json.loads((ROOT/'references/practice.json').read_bytes())
review = runpy.run_path(str(ROOT/'tools/recognize.py'))
proof = review['proof']
RULES = '每张原生 16×16，透明底，硬边。按题面顺序提交同名可编辑点阵 .txt 和单帧 .png。可单独选题，首稿与改稿分目录保存。'


def brief(code):
    task = BANK[code]
    lines = [code + '　' + task['prompt']]
    if task.get('distinct_shapes'):
        lines.append('各件须有不同剪影，平移同一份剪影仍算重复。')
    if 'palette' in task:
        lines.append('限定色表　' + '  '.join(task['palette']))
    for key, label in [('base','底稿'),('shape','锁形样板'),('mask','可改区')]:
        if key in task:
            lines.append(label + '　' + task[key])
    lines.append('文件名　' + '、'.join(f'{code}-{i+1}' for i in range(len(task['items']))))
    return '\n'.join(lines)


def rubric(code):
    entries = []
    for i, item in enumerate(BANK[code]['items'], 1):
        card_name = item.get('card', item['name'])
        card = review['subject_card'](card_name) if card_name else None
        if card_name and not card:
            raise ValueError('缺少题材卡 ' + card_name)
        features = card['keep'] if card else item['keep']
        entries.append({'name': item['name'], 'aliases': item['aliases'], 'draft': f'{code}-{i}.png',
                        'combined': item.get('combined', (card or {}).get('combined', False)),
                        'symmetric': item.get('symmetric',False),
                        'keep': [*features, item['look']]})
        if 'aperture' in item:
            entries[-1].update(aperture=item['aperture'],rim=item.get('rim',1))
    return entries


def load_pair(stem):
    source = proof['load'](stem.with_suffix('.txt'))
    png = proof['load'](stem.with_suffix('.png'))
    mask = proof['split'](png)
    if mask.all():
        raise ValueError('物品图需要透明背景')
    diff = proof['visible_changes'](source, png)
    mismatch = proof['points'](np.logical_or.reduce(list(diff.values())))
    if mismatch:
        raise ValueError('点阵与 PNG 不一致 ' + str(mismatch[:8]))
    return png, mask


def check_profile(image,mask,kind):
    """Subject-specific constraints for the diagonal exercises, not a global handle width."""
    y,x=np.nonzero(mask)
    section=x-y
    offset=np.abs(x+y-15)
    level=np.asarray(image.convert('L'),dtype=int)
    data={}
    if kind in ('mic','torch_off','torch_on'):
        # Inspect the actual boundary pixels on both standard backgrounds, not the ink count alone.
        backs=proof['form_tools']['BACKS']
        from PIL import Image
        widths=[];edges=[]
        for line in (10,11,12):
            xs=np.flatnonzero(mask[line])
            if not xs.size:raise ValueError('握柄中段缺行')
            widths.append(int(xs.size));edges.extend(level[line,xs[[0,-1]]])
        data['握持段横宽']=widths
        data['边缘最小反差']={k:int(np.min(np.abs(np.asarray(edges)-Image.new('RGB',(1,1),bg).convert('L').getpixel((0,0))))) for k,bg in backs.items()}
        if min(data['边缘最小反差'].values())<36:
            raise ValueError('握柄边缘在深浅底上消失，先拉开侧面和背景的反差')
    if kind in ('torch_off','torch_on'):
        radius=offset[(section>=-9)&(section<=-5)]
        head=offset[section>0]
        if not radius.size or not head.size or not .25*head.max()<=radius.max()<=.55*head.max():
            raise ValueError('此款手电筒需保留筒身厚度，检查握持段和灯头的比例')
        if kind=='torch_off':
            glass=proof['split'](proof['load'](ROOT/'examples/form/torch_face.txt'))
            face=level[glass]
            if (glass & ~mask).any() or level[4,11]<90 or np.median(face)<95 or face.max()-np.median(face)<35:
                raise ValueError('暗态玻璃偏黑或缺反射，先铺可见的镜面中间调，再补局部斜光')
            border=ndimage.binary_dilation(glass,proof['FOUR']) & ~glass
            if (border & ~mask).any():raise ValueError('镜圈缺格')
            # Compare each glass pixel to its immediate rim neighbours on all four sides.
            gaps=[]
            for j,i in np.argwhere(glass):
                for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
                    if border[j+dy,i+dx]:gaps.append(int(level[j,i]-level[j+dy,i+dx]))
            if min(gaps)<32:raise ValueError('玻璃与镜圈粘连，分开玻璃中间调与压边')
            data['镜圈最小反差']=min(gaps)
            data['玻璃灰度']=[int(level[4,11]),int(np.median(face)),int(face.max())]
    elif kind=='pencil':
        end=int(section.max())
        coords=level[y,x]
        tip=coords[section>=end-1];wood=coords[(section>=end-5)&(section<=end-3)]
        rgb=np.asarray(image.convert('RGB'),dtype=float)[y,x]
        wood_rgb=rgb[(section>=end-5)&(section<=end-3)]
        paint_rgb=rgb[(section>=end-10)&(section<=end-7)]
        if not paint_rgb.size or not wood_rgb.size:raise ValueError('请留出漆杆与木楔')
        separation=np.abs(np.median(wood_rgb,axis=0)-np.median(paint_rgb,axis=0)).max()
        if (separation<70 or tip.size<2 or not wood.size or tip.max()>105 or np.median(wood)-tip.max()<60
                or offset[section>=end-1].max()>=offset.max()):
            raise ValueError('笔尖未读清，先分出深色铅芯、浅木楔面和漆杆，再检查尖端收窄')
        if wood.min()<110:raise ValueError('木楔出现暗点，检查铅芯下方的连续削面')
        data['芯与木楔灰度差']=int(np.median(wood)-tip.max())
    elif kind in ('mic','paddle','brush','loupe'):
        tail=int(section.min())
        head=offset[section>=0]
        if not head.size or tail>=-3:raise ValueError('检查头部朝向和握柄位置')
        grip=offset[(section>=tail+1)&(section<=min(-4,tail+6))]
        if not grip.size:raise ValueError('缺少外露握柄')
        radius=int(grip.max());peak=int(head.max())
        data.update(柄段最大轴距=radius,头部最大轴距=peak)
        if kind=='paddle':
            shoulder=section[offset>=max(4,peak*.7)]
            if not shoulder.size or peak<5:raise ValueError('拍面过窄，请保留完整拍肩')
            length=(int(shoulder.min())-tail)/2
            if not 2<=length<=4:raise ValueError(f'乒乓球拍要求短柄，当前拍肩至柄尾的横向投影约 {length:g} 格')
            if radius<2:raise ValueError('球拍握把过细，保留短柄并补握持厚度')
            data['外露短柄投影']=length
        if kind=='mic':
            middle=np.median(data['握持段横宽'])
            if middle<4 or radius<2:raise ValueError('麦克风握柄过细，请恢复可见的握持宽度')
            if radius*2>=peak or middle>=6:raise ValueError('麦克风握柄过粗，先分开网头与握柄')
            if not (offset[(section>=-3)&(section<=1)]>radius).any():raise ValueError('网头下方缺少颈箍过渡')
        elif radius>2 or radius*2>=peak:
            raise ValueError('此款握柄过粗，请对照本件头部收窄中段，单查接头')
    else:
        raise ValueError('未知练习款式')
    return data


def check(code, folder):
    task = BANK[code]
    palette = {ImageColor.getrgb(c) for c in task.get('palette', [])}
    base = proof['load'](ROOT/task['base']) if 'base' in task else None
    shape = proof['split'](proof['load'](ROOT/task['shape'])) if 'shape' in task else None
    area = proof['load'](ROOT/task['mask']) if 'mask' in task else None
    if base is not None:
        shape = proof['split'](base)
    shapes, seen, results = {}, {}, {}
    for i, item in enumerate(task['items'], 1):
        name = f'{code}-{i}'
        try:
            image, mask = load_pair(folder/name)
            rgb = np.asarray(image)[:, :, :3]
            colors = {tuple(pixel) for pixel in rgb[mask]}
            if palette and not colors <= palette:
                raise ValueError('用到限定色表之外的颜色')
            if (task.get('lit_core') or 'peak_xy' in task) and base is not None and not np.array_equal(proof['split'](base),mask):
                raise ValueError('两态剪影发生变化')
            if shape is not None and not np.array_equal(shape, mask):
                raise ValueError('锁形发生变化 ' + str(proof['points'](shape ^ mask)[:8]))
            if 'holes' in item:
                voids = ndimage.binary_fill_holes(mask) & ~mask
                count = ndimage.label(voids)[1]
                if count != item['holes']:
                    raise ValueError(f"需要 {item['holes']} 个独立透孔，检测到 {count} 个")
            # Ignore transparent margins for shape comparisons, and hidden RGB for all comparisons.
            cropped = image.crop(image.getchannel('A').getbbox())
            alpha=cropped.getchannel('A')
            if task.get('distinct_outlines'):
                outline=cropped.size,ndimage.binary_fill_holes(np.asarray(alpha)>0).tobytes()
            else:
                outline=cropped.size,alpha.tobytes()
            if task.get('distinct_shapes') and outline in shapes:
                raise ValueError('剪影与 ' + shapes[outline] + ' 相同')
            shapes[outline] = name
            pixels = mask.tobytes(), rgb[mask].tobytes()
            if pixels in seen:
                raise ValueError('画面与 ' + seen[pixels] + ' 相同')
            seen[pixels] = name
            row = {'可见格':int(mask.sum()), '颜色数':len(colors)}
            if 'aperture' in item:
                openings=proof['check_aperture'](mask,item['aperture'],item.get('rim',1))
                row['孔位']=openings
                if task.get('growing_hole') and results:
                    # Ropes leave separate openings beside the main hole, not two notches above it.
                    labels,_=ndimage.label(ndimage.binary_fill_holes(mask) & ~mask,proof['FOUR'])
                    center=openings['body_center'][0]
                    regions=sorted(ndimage.find_objects(labels),key=lambda part:part[1].start)
                    left,main,right=[part[1] for part in regions]
                    if left.stop>main.start or right.start<main.stop or not main.start<=center<main.stop:
                        raise ValueError('两处绳隙须分居主孔左右')
                    last=results[f'{code}-{i-1}']['孔位']['openings'][0]['area']
                    if openings['openings'][0]['area']<=last:
                        raise ValueError('后一件主孔面积需大于前一件，先去掉侧绳再调环壁')
            card_name = item.get('card',item['name'])
            card = review['subject_card'](card_name) if card_name else None
            axis = review['preflight'](image,card or {},item.get('symmetric',False))
            if axis is not None:
                row['共轴'] = axis
                if 'profile' in item:
                    row['款式复查']=check_profile(image,mask,item['profile'])
            if item.get('highlight_profile'):
                row['亮部观察'] = review['critique']['highlight_profile'](image,mask)
            if area is not None and base is not None:
                change = proof['check_region'](base, image, area)
                if not change['changed']:
                    raise ValueError('与底稿相比没有可见改动')
                row['改动格'] = change['changed']
                if task.get('brighter'):
                    region = proof['split'](area) & mask
                    new_y = np.asarray(image.convert('L'))[region]
                    old_y = np.asarray(base.convert('L'))[region]
                    if new_y.sum() <= old_y.sum():
                        raise ValueError('亮态在指定区域的平均灰度未提高')
                    if 'peak_xy' in task:
                        point=tuple(task['peak_xy'])
                        new_peak=image.convert('L').getpixel(point)
                        old_peak=base.convert('L').getpixel(point)
                        if new_peak<=old_peak or new_peak!=new_y.max():
                            raise ValueError(f'灯芯 {point} 需变亮并达到灯面最高亮度')
                        row['中心增量']=new_peak-old_peak
                    if task.get('lit_core'):
                        zone=proof['split'](area)
                        if not np.array_equal(zone,region):raise ValueError('灯室范围内缺格')
                        delta=np.asarray(image.convert('L'),dtype=int)-np.asarray(base.convert('L'),dtype=int)
                        brighter=zone & (delta>0)
                        xs=np.where(zone)[1];middle=int(xs.min()+xs.max())/2
                        core=zone & (np.abs(np.arange(16)-middle)<=.5)
                        if not brighter[core].all() or ndimage.label(brighter,proof['FOUR'])[1]!=1:
                            raise ValueError('灯芯需覆盖灯室中央两列，增亮部分要连续')
                        row['亮芯最小增量']=int(delta[core].min())
            elif area is not None:
                if (task.get('lit_core') or 'peak_xy' in task) and (proof['split'](area) & ~mask).any():
                    raise ValueError('灯室范围内缺格')
                base = image
            results[name] = row
        except (ValueError, OSError) as exc:
            raise ValueError(f'{name}　{exc}') from exc
    return results


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('code', nargs='?', choices=BANK, help='省略题号时只列题面')
    action = cli.add_mutually_exclusive_group()
    action.add_argument('--rubric', action='store_true', help='显示逐件复核项')
    action.add_argument('--check', type=Path, metavar='稿件目录', help='检查本题点阵与 PNG')
    cli.add_argument('--blind', type=Path, metavar='新目录', help='检查后另开匿名辨认轮次')
    cli.add_argument('--independent',action='store_true',help='预备给未见题面的独立审图者填写，默认自评')
    args = cli.parse_args(argv)
    if args.independent and not args.blind:
        cli.error('--independent 需要 --blind')
    if args.blind and not args.check:
        cli.error('--blind 需要同时指定 --check')
    if args.check and not args.code:
        cli.error('--check 需要题号')
    if args.check:
        rows = check(args.code, args.check)
        if args.blind:
            result = review['start_entries'](rubric(args.code), args.check, args.blind, independent=args.independent)
        else:
            result = {'格式与题设检查':rows, '下一步':'原大盲认和逐项看图'}
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return
    codes = [args.code] if args.code else BANK
    if args.rubric:
        for code in codes:
            for row in rubric(code):
                print(row['draft'], row['name'])
                for feature in row['keep']:
                    print('  - ' + feature)
    else:
        print(RULES + '\n\n' + '\n\n'.join(brief(code) for code in codes))


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError) as exc:
        sys.exit(str(exc))

"""Inspect 16px drafts before picking. Descriptive flags locate review areas, never award grades."""
from collections import Counter
from itertools import combinations
from pathlib import Path
import argparse
import colorsys
import json
import runpy
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

proof = runpy.run_path(str(Path(__file__).with_name('proof.py')))


def caps(mask):
    """Read each outer arc from the edge inwards, compressing blur-free spans, not areas."""
    y,x=np.nonzero(mask)
    if not x.size: raise ValueError('请检查主体掩码或选行范围')
    crop=mask[y.min():y.max()+1,x.min():x.max()+1]
    result={}
    for key,array in [('top',crop),('bottom',crop[::-1]),('left',crop.T),('right',crop.T[::-1])]:
        widths=[]
        for scan in array:
            points=np.flatnonzero(scan)
            widths.append(int(points[-1]-points[0]+1) if points.size else 0)
        w=array.shape[1];end=widths[:min(5, (len(widths)+1)//2)]
        steps=[b-a for a,b in zip(end,end[1:])]
        narrow=w>=6 and end[0]<=max(2,w//4)
        straight=len(steps)>=3 and min(steps[:3])>0 and max(steps[:3])-min(steps[:3])<=1
        wedge=straight and end[0]*3<=w and end[1]*2<=w
        funnel=narrow and len(end)>=3 and end[1]*2<=w and end[2]<w
        result[key]={'spans':end,'steps':steps,'check_tip':bool(wedge or funnel)}
    return result


def highlight_profile(im, mask):
    """Locate the brightest patch and sample the face just below enclosed holes."""
    gray = np.asarray(im.convert('L'))
    levels = gray[mask]
    if not levels.size:
        raise ValueError('亮部观察需要可见像素')
    peak = int(levels.max())
    bright = mask & (gray == peak) & (peak > levels.min())
    holes = ndi.binary_fill_holes(mask) & ~mask
    under = np.zeros_like(mask)
    under[1:] = holes[:-1] & mask[1:]
    sample = float(np.median(gray[under])) if under.any() else None
    return {'peak':peak, 'peak_groups':int(ndi.label(bright,proof['EIGHT'])[1]),
            'peak_xy':proof['points'](bright), 'peak_under_holes_xy':proof['points'](under & bright),
            'under_holes_median':sample,
            'peak_gap':peak-sample if sample is not None and bright.any() else None}


def palette(rgb,mask):
    """Mark disconnected emphases and competing hues in the selected area."""
    vals=np.asarray(Image.fromarray(rgb).convert('L'),dtype=int)
    levels=vals[mask];lo,hi=int(levels.min()),int(levels.max())
    bright=mask & (vals>=lo+.8*(hi-lo));tags,n=ndi.label(bright,proof['EIGHT'])
    patches=sorted(np.bincount(tags.ravel())[1:].tolist(),reverse=True)
    emphases=[]
    for part in range(1,n+1):
        yy,xx=np.nonzero(tags==part)
        if len(xx)>=2:emphases.append([int(xx.min()),int(yy.min()),int(xx.max()),int(yy.max())])
    saturated=Counter();active=0
    for color in rgb[mask]:
        h,s,v=colorsys.rgb_to_hsv(*(int(c)/255 for c in color))
        if s>=.52 and v>=.43:
            saturated[int(h*12+.5)%12]+=1;active+=1
    # Pick well separated peaks, joining adjacent hue bins (including the red wrap).
    peaks=[];remaining=saturated.copy()
    while remaining:
        k=max(remaining,key=lambda j:sum(remaining[(j+t)%12] for t in (-1,0,1)))
        count=sum(remaining.pop((k+t)%12,0) for t in (-1,0,1))
        if count>=max(3,len(levels)*.09):peaks.append([int(k*30),int(count)])
    return {'luma':[lo,hi],'bright_groups':patches,'bright_boxes':emphases,
            'chromatic_peaks':peaks,'saturated_pct':round(100*active/len(levels),1),
            'low_span':hi-lo<50,'split_focus':len(patches)>1 and patches[1]>=max(3,.65*patches[0]),
            'competing_hues':len(peaks)>=3}


def surface_profile(im, ink, region):
    """Inspect one material in place. A window can legitimately show only the background."""
    if region.shape != ink.shape or not region.any():
        raise ValueError('材质区需同尺寸且至少指定一格')
    painted = ink & region
    detail = proof['diagnostics'](im, painted) if painted.any() else {}
    # Maximal ABAB runs on straight scans. An edge or a deliberate weave needs visual review.
    pixels = {tuple(xy): im.getpixel(tuple(xy))[:3] for xy in proof['points'](painted)}
    runs = []
    for (x,y), first in pixels.items():
        for dx,dy in ((1,0),(0,1),(1,1),(-1,1)):
            second = pixels.get((x+dx,y+dy))
            if second is None or first == second or pixels.get((x-dx,y-dy)) == second:
                continue
            pair = (first, second)
            length = 2
            while pixels.get((x+length*dx,y+length*dy)) == pair[length%2]:
                length += 1
            if length >= 4:
                runs.append([[x,y], [x+(length-1)*dx,y+(length-1)*dy]])
    return {'cells': int(region.sum()), 'clear': int((region & ~ink).sum()),
            'visible': len(pixels), 'colors': detail.get('colors', 0),
            'isolated': detail.get('single_color_xy', []), 'alternating_runs': runs}


def layout(im,mask):
    """Compare colour partitions, agnostic to colour names, palettes and translations."""
    y,x=np.nonzero(mask);slice2=np.s_[y.min():y.max()+1,x.min():x.max()+1]
    shape=mask[slice2];rgb=np.asarray(im.convert('RGB'))[slice2]
    values=rgb[shape];codes={};indices=[]
    for color in values:
        key=tuple(color);indices.append(codes.setdefault(key,len(codes)))
    return (shape.shape,shape.tobytes()),tuple(indices),values.tobytes()


def balance(im, mask, line):
    """Project silhouette and light/dark visual mass onto the local signed normal."""
    vector = np.asarray(line, dtype=float)
    if vector.shape != (4,) or not np.isfinite(vector).all() or not ((0 <= vector) & (vector <= 15)).all():
        raise ValueError('对称轴的两端必须在画布内')
    x, y, u, v = vector
    size = np.hypot(u-x, v-y)
    if size < 1e-8:
        raise ValueError('对称轴需要不同的端点')
    yy, xx = np.nonzero(mask)
    offsets = ((xx-x)*(v-y) - (yy-y)*(u-x)) / size
    surroundings = proof['form_tools']['BACKS']
    tone = np.asarray(im.convert('L'), dtype=float)[mask]
    contrast = {}
    for key, bg in surroundings.items():
        bg_l = Image.new('RGB', (1, 1), bg).convert('L').getpixel((0, 0))
        weights = abs(tone-bg_l)
        contrast[key] = round(float(np.average(offsets, weights=weights)), 3) if weights.any() else None
    area = round(float(offsets.mean()), 3)
    mirror = proof['mirror'](mask, line)
    return {'line': list(map(float, line)), 'sides': mirror['side_counts'],
            'unpaired_xy': mirror['unpaired_xy'], 'area_offset': area,
            'contrast_offsets': contrast,
            'max_tone_shift': max((round(abs(c-area), 3) for c in contrast.values() if c is not None), default=0)}


def inspect(images, *, body=None, rows=None, rounding=None, axis=None, axis_line=None, surface=None):
    if axis is not None and axis_line is not None:
        raise ValueError('竖轴与指定轴线只能选一种')
    if axis is not None:
        if not 0 <= axis <= 15 or axis*2 != int(2*axis):
            raise ValueError('中轴为 0 至 15 的整格或半格')
        axis_line = (axis, 0, axis, 15)
    notes=[];shapes=[];pairs=[]
    if not 1<=len(images)<=12:raise ValueError('每板检查 1 至 12 张原生单帧')
    if rows and not 0<=rows[0]<=rows[1]<=15:raise ValueError('行范围为 0 至 15')
    for idx,im in enumerate(images):
        if im.size!=(16,16):raise ValueError('请提供 16×16 静帧')
        m=proof['split'](im);selected=m.copy()
        if rows:selected[:rows[0]]=False;selected[rows[1]+1:]=False
        gaps=[]
        if body is not None:
            gaps=proof['points'](body & ~m);selected &= body
        if not selected.any():raise ValueError('主体区域为空')
        ink=proof['diagnostics'](im,selected);info=palette(np.asarray(im.convert('RGB')),selected)
        flags=[k for k in ('low_span','split_focus','competing_hues') if info[k] and ink['colors']>1]
        if ink['enclosed_clear_xy']:
            info['highlights'] = highlight_profile(im,selected)
        if len(ink['islands8'])>1:flags.append('separated')
        if len(ink['single_color_xy'])>max(8,ink['visible']*.20):flags.append('scattered')
        if gaps:flags.append('missing_body')
        profile=caps(selected)
        ends=profile if rounding=='all' else [rounding] if rounding else []
        flags.extend('tip:'+side for side in ends if profile[side]['check_tip'])
        if axis_line is not None:
            detail = balance(im, selected, axis_line)
            info['balance'] = detail
            info['unpaired_xy'] = detail['unpaired_xy']
            if axis is not None:
                info['offset_rows'] = proof['vertical_symmetry'](selected, axis)['offset_rows']
            if detail['unpaired_xy']: flags.append('asymmetry')
            if detail['max_tone_shift'] >= .75: flags.append('tone_shift')
        notes.append(dict(label=chr(65+idx),flags=flags,groups4=ink['groups4'],profile=profile,colour=info,holes=ink['enclosed_clear_xy'],
                          missing=gaps,isolated=ink['single_color_xy'],areas=ink['islands8']))
        if surface is not None:
            notes[-1]['surface'] = surface_profile(im, m, surface)
        shapes.append(layout(im,m))
    for j,k in combinations(range(len(images)),2):
        a,b=shapes[j],shapes[k]
        if a[0]!=b[0]:continue
        kind='same_shape' if a[1]!=b[1] else 'recolour_only' if a[2]!=b[2] else 'same_pixels'
        pairs.append({'pair':chr(65+j)+chr(65+k),'relation':kind})
    return {'items':notes,'pairs':pairs}


def board(images,report,out,surface=None):
    view=Image.new('RGB',(986 if surface is not None else 764,60+len(images)*113),'#1C2533');d=ImageDraw.Draw(view)
    if surface is not None:
        d.text((764,14),'surface    light/dark',fill='#F5E9CE')
    for x,s in [(36,'1x    2x'),(162,'shape'),(278,'gray'),(392,'3 values'),(503,'colour'),(629,'hot spots')]:d.text((x,14),s,fill='#F5E9CE')
    for j,(im,note) in enumerate(zip(images,report['items'])):
        y=43+113*j;d.text((12,y+39),note['label'],fill='#A5EBDF')
        alpha=im.getchannel('A');mono=Image.new('RGBA',(16,16),'#F2E9D3');mono.putalpha(alpha)
        gray=im.convert('L').convert('RGBA');gray.putalpha(alpha)
        tri=proof['form_tools']['three_values'](im,proof['split'](im))
        def render(pic,x,y,scale,bg):
            base=Image.new('RGBA',(16,16),bg);base.alpha_composite(pic)
            view.paste(base.convert('RGB').resize((16*scale,16*scale),Image.Resampling.NEAREST),(x,y))
        for line,bg in enumerate(('#F6E9D4','#111321')):
            top=y+line*48;d.rectangle((32,top,109,top+46),fill=bg)
            render(im,39,top+16,1,bg);render(im,68,top+8,2,bg)
        if surface is not None:
            layer=im.copy()
            layer.putalpha(Image.fromarray(np.where(surface,np.asarray(alpha),0).astype('uint8')))
            render(layer,764,y,6,'#F6E9D4')
            render(layer,874,y,6,'#111321')
        for ix,pic in enumerate((mono,gray,tri,im,im)):
            render(pic,132+114*ix,y,6,'#3C4658' if ix==0 else '#818895')
        for x1,y1,x2,y2 in note['colour']['bright_boxes']:
            d.rectangle((588+6*x1,y+6*y1,593+6*x2,y+6*y2),outline='#FCAD46')
        if 'balance' in note['colour']:
            x1,y1,x2,y2 = note['colour']['balance']['line']
            d.line((135+6*x1,y+3+6*y1,135+6*x2,y+3+6*y2),fill='#F74E79')
        for x1,y1 in note['colour'].get('unpaired_xy',[]):
            d.rectangle((132+6*x1,y+6*y1,137+6*x1,y+5+6*y1),outline='#FF5050')
        for side in ['top','bottom','left','right']:
            if 'tip:'+side in note['flags']:d.text((697,y+['top','bottom','left','right'].index(side)*18),side,fill='#FFD476')
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('xb') as stream:view.save(stream,format='PNG')


def main(argv=None):
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('files',nargs='+',type=Path);cli.add_argument('--out',required=True,type=Path)
    cli.add_argument('--round', choices=['all','top','bottom','left','right'])
    cli.add_argument('--dial',choices=(*proof['dial_tools']['MODES'],'other'),help='整组复查针轴与盘面；默认按每张稿的题名分流')
    axes = cli.add_mutually_exclusive_group()
    axes.add_argument('--axis', type=float)
    axes.add_argument('--axis-line', type=float, nargs=4, metavar=('X1','Y1','X2','Y2'), help='沿指定轴线检查配对和深浅底偏重')
    cli.add_argument('--surface',type=Path,help='独立材质区掩码，分查透底、孤色和反复交替的色段')
    cli.add_argument('--body',type=Path);cli.add_argument('--rows',type=int,nargs=2)
    cli.add_argument('--require-symmetry',action='store_true',help='按预定竖轴拦截轮廓或开口错位的候选')
    cli.add_argument('--require-diagonal',action='store_true',help='按 --axis-line 检查严格 45 度镜像')
    cli.add_argument('--joined',action='store_true',help='检查主体是否共边连通')
    cli.add_argument('--distinct-shapes',action='store_true',help='独立选形时拦截平移和同形稿')
    cli.add_argument('--distinct-layouts',action='store_true',help='比较材质时拦截同图及纯换色')
    args=cli.parse_args(argv)
    if args.require_symmetry and args.axis is None:
        cli.error('--require-symmetry 需要预先指定共同的 --axis 竖轴')
    if args.require_diagonal:proof['diagonal_line'](args.axis_line)
    if len(args.files)>12:cli.error('超过 12 张，请按容易混淆的题材拆板')
    if (args.distinct_shapes or args.distinct_layouts) and len(args.files)<2:cli.error('比较须提供至少两份稿件')
    images=[proof['load'](p) for p in args.files]
    region=proof['split'](proof['load'](args.body)) if args.body else None
    surface=proof['split'](proof['load'](args.surface)) if args.surface else None
    report=inspect(images,body=region,rows=args.rows,rounding=args.round,axis=args.axis,axis_line=args.axis_line,surface=surface)
    dial_issues=[]
    for path,im,item in zip(args.files,images,report['items']):
        mode=args.dial or proof['dial_tools']['mode_for'](path.stem.casefold())
        if not mode or mode=='other':continue
        try:
            item['dial'],_=proof['inspect_dial'](im,proof['split'](im),mode)
        except ValueError as exc:
            item['flags'].append('dial')
            item['dial_issue']=str(exc)
            dial_issues.append(item['label']+' '+str(exc))
    blocked=[p['pair'] for p in report['pairs'] if args.distinct_shapes or (args.distinct_layouts and p['relation']!='same_shape')]
    report['blocked_pairs']=blocked
    rejected=[]
    for item in report['items']:
        if args.joined and item['missing']:rejected.append(item['label'])
        elif args.joined and item['groups4']!=1:
            item['flags'].append('broken_joint')
            rejected.append(item['label'])
        elif (args.require_symmetry or args.require_diagonal) and (item['missing'] or item['colour']['unpaired_xy']):
            rejected.append(item['label'])
    if args.require_symmetry or args.require_diagonal or args.joined:
        report['blocked_symmetry'] = rejected
    target=args.out.with_suffix('.json')
    if target==args.out or target.exists() or args.out.exists():raise ValueError('请使用新的 PNG 图板和同名 JSON 路径')
    board(images,report,args.out,surface)
    with target.open('x',encoding='utf8')as stream:json.dump(report,stream,ensure_ascii=False,indent=2)
    print(json.dumps({'flags':[r['flags'] for r in report['items']],'pairs':report['pairs'],'blocked_pairs':blocked},ensure_ascii=False))
    if dial_issues:raise ValueError('盘面返工：'+'；'.join(dial_issues))
    if rejected:raise ValueError('候选共轴检查失败或连接断开，请重画 '+', '.join(rejected))
    if blocked:raise ValueError('候选差异与声明不符，请复查 '+', '.join(blocked))


if __name__=='__main__':
    try:main()
    except (ValueError,OSError) as e:sys.exit(str(e))

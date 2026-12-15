"""Review a native 16x16 sprite. Geometry diagnostics are observations, never an art score."""
import argparse
import json
from pathlib import Path
import re
import runpy
import sys

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFont
from scipy import ndimage

EDGE = 16
FOUR = ndimage.generate_binary_structure(2, 1)
EIGHT = np.ones((3, 3), bool)
GRID = Path(__file__).resolve().parent.parent.parent / 'pixel-art' / 'tools' / 'grid.py'
form_tools = runpy.run_path(str(Path(__file__).with_name('form.py')))


def source(text, crosscheck=False):
    lines = text.splitlines()
    if lines.count('---') != 1:
        raise ValueError('需要一行 --- 分隔调色板和矩阵')
    sep = lines.index('---')
    rows = lines[sep + 1:]
    if len(rows) != EDGE or any(len(row) != EDGE or any(c.isspace() for c in row) for row in rows):
        raise ValueError('矩阵应有 16 行，每行 16 个非空白符号')
    colors = {'.': (0, 0, 0, 0)}
    for line in lines[:sep]:
        if not line.strip():
            continue
        match = re.fullmatch(r'\s*(\S)\s*=\s*(#[a-fA-F0-9]{6})(?:\s+.*)?', line)
        if not match or match[1] in colors:
            raise ValueError('调色板需要唯一字符和 #RRGGBB，句点留作透明格。错误行 ' + line)
        colors[match[1]] = (*ImageColor.getrgb(match[2]), 255)
    missing = set(''.join(rows)) - colors.keys()
    if missing:
        raise ValueError('未定义色号 ' + ''.join(sorted(missing)))
    expected = np.array([[colors[c] for c in row] for row in rows], dtype=np.uint8)
    if crosscheck:
        if not GRID.is_file():
            raise ValueError('未找到同级 pixel-art 渲染器，去掉 --crosscheck-grid 可独立运行')
        engine = runpy.run_path(str(GRID))
        image = engine['to_image'](*engine['parse'](text))
        if not np.array_equal(np.asarray(image), expected):
            raise ValueError('源稿与渲染器结果不同')
        return image
    return Image.fromarray(expected)


def load(path, crosscheck=False):
    if path.suffix.lower() == '.txt':
        return source(path.read_text(encoding='utf-8-sig'), crosscheck)
    with Image.open(path) as im:
        if im.format != 'PNG' or im.size != (16, 16) or im.n_frames != 1:
            raise ValueError('请提供原生 16×16 静帧 PNG 或文本矩阵')
        return im.convert('RGBA')


def points(mask):
    return np.argwhere(mask)[:, ::-1].tolist()


def split(im, bg=None):
    rgba = np.asarray(im)
    alpha = rgba[:, :, 3]
    if not np.isin(alpha, [0, 255]).all():
        raise ValueError('发现半透明像素 ' + str(points((alpha > 0) & (alpha < 255))[:8]))
    mask = alpha == 255
    if bg is not None:
        mask &= np.any(rgba[:, :, :3] != bg, axis=2)
    if not mask.any():
        raise ValueError('未找到可见前景')
    return mask


def visible_changes(first, other, bg=None):
    """Separate shape edits from colour edits. Ignore RGB hidden by zero alpha."""
    a=split(first,bg)
    b=split(other,bg)
    recolored=a & b & np.any(np.asarray(first)[:,:,:3]!=np.asarray(other)[:,:,:3],axis=2)
    return {'added':b & ~a,'removed':a & ~b,'recolored':recolored}


def check_region(original, draft, area, bg=None):
    allowed=split(area)
    if allowed.all():raise ValueError('局部修改掩码必须留出要保护的透明区域')
    changes=visible_changes(original,draft,bg)
    changed=np.logical_or.reduce(list(changes.values()))
    outside=points(changed & ~allowed)
    if outside:raise ValueError('修改超出允许区域 '+str(outside))
    return {'allowed':int(allowed.sum()),'changed':int(changed.sum()),
            'changes':{key:points(cells) for key,cells in changes.items()}}

def diagnostics(im, mask):
    rgb = np.asarray(im)[:, :, :3].astype(np.int32)
    y, x = np.nonzero(mask)
    code = np.where(mask, rgb @ [65536, 256, 1], -1)
    _, counts = np.unique(code[mask], return_counts=True)
    tags, n = ndimage.label(mask, EIGHT)
    isolated = mask.copy()
    padded = np.pad(code, 1, constant_values=-2)
    for j, i in np.argwhere(EIGHT):
        if (j, i) != (1, 1):
            isolated &= (padded[j:j+16, i:i+16] != code)
    return dict(visible=int(mask.sum()), bounds=[int(x.min()), int(y.min()), int(x.max()), int(y.max())],
                colors=len(counts), dominant3_pct=round(100 * int(sum(sorted(counts)[-3:])) / len(x), 1),
                islands8=sorted(np.bincount(tags.ravel())[1:].tolist(), reverse=True),
                groups4=int(ndimage.label(mask, FOUR)[1]),
                enclosed_clear_xy=points(ndimage.binary_fill_holes(mask) & ~mask),
                single_color_xy=points(isolated))


def mirror(mask, axis):
    x, y, end_x, end_y = axis
    dx, dy = end_x-x, end_y-y
    norm = dx*dx+dy*dy
    if norm == 0 or not np.isfinite(axis).all():
        raise ValueError('对称轴需要不同的两个有限坐标')
    yy, xx = np.nonzero(mask)
    distance = ((xx-x)*dy-(yy-y)*dx) / norm
    rx = np.rint(xx-2*distance*dy).astype(int)
    ry = np.rint(yy+2*distance*dx).astype(int)
    miss = np.zeros_like(mask)
    for i, j, a, b in zip(xx, yy, rx, ry):
        if not (0 <= a < 16 and 0 <= b < 16 and mask[b, a]):
            miss[j, i] = True
    return dict(side_counts=[int((distance < -1e-8).sum()), int((distance > 1e-8).sum())],
                unpaired_xy=points(miss), signed_center_distance=round(float(distance.mean()*np.sqrt(norm)), 2))


def rails(mask, config):
    start, end, dx, dy = config
    if not (0 <= start < end < 16 and 0 <= start + dx and end + dx < 16):
        raise ValueError('两段轮廓的列范围必须落入画布，至少两列')
    diffs = []
    for x in range(start, end+1):
        a, b = np.flatnonzero(mask[:, x]), np.flatnonzero(mask[:, x+dx])
        diffs.append(int(b[-1]-a[0]-dy) if len(a) and len(b) else None)
    return {'offset_errors': diffs, 'check_columns': [start+i for i, e in enumerate(diffs) if e != 0]}


def panel(im, mask, tile=False, guide=None, marks=()):
    draw_bg = '#232935'
    board = Image.new('RGB', (792, 244), draw_bg)
    d = ImageDraw.Draw(board)
    font = ImageFont.load_default()
    def caption(x, y, text):
        d.text((x,y),text,font=font,fill='#D5E1EA')
    def stamp(tile_img, x, y, scale, bg='#646877'):
        patch = Image.new('RGBA', (16,16),bg)
        patch.alpha_composite(tile_img.convert('RGBA'))
        board.paste(patch.convert('RGB').resize((16*scale,16*scale),Image.Resampling.NEAREST),(x,y))
    silhouette = Image.new('RGBA',(16,16),'#F8F0D6')
    silhouette.putalpha(Image.fromarray(mask.astype('uint8')*255))
    gray = im.convert('L').convert('RGBA')
    gray.putalpha(im.getchannel('A'))
    for x, title in ((12,'COLOR'),(212,'TILE 3x3' if tile else 'SILHOUETTE'),(412,'VALUES'),(612,'ON LIGHT / DARK')):
        caption(x,10,title)
    stamp(im,12,31,12)
    if tile:
        for i in range(3):
            for j in range(3): stamp(im,212+64*i,31+64*j,4)
    else:
        stamp(silhouette,212,31,12,'#3B4554')
        if guide is not None:
            x1,y1,x2,y2=guide
            d.line((218+12*x1,37+12*y1,218+12*x2,37+12*y2),fill='#EB4D65',width=2)

        for x,y,color in marks:
            d.rectangle((214+12*x,33+12*y,221+12*x,40+12*y),outline=color,width=2)
    stamp(gray,412,31,12,'#777777')
    for j,bg in enumerate(('#EFE6DA','#141722')):
        y=31+j*100
        d.rectangle((612,y,779,y+91),fill=bg)
        for x,n in ((620,1),(648,2),(700,4)):stamp(im,x,y+46-n*8,n,bg)
    return board


def main(argv=None):
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('input',type=Path)
    cli.add_argument('--out',type=Path,required=True)
    cli.add_argument('--kind',choices=('item','food','tile'),default='item')
    cli.add_argument('--bg',help='RGB background in RRGGBB')
    cli.add_argument('--body',type=Path,help='structural mask without effects and accessories')
    cli.add_argument('--axis',nargs=4,type=float,metavar=('X1','Y1','X2','Y2'))
    cli.add_argument('--rails',nargs=4,type=int,metavar=('X0','X1','DX','DY'))
    cli.add_argument('--rows',nargs=2,type=int,metavar=('FIRST','LAST'))
    cli.add_argument('--lock',type=Path,help='require the exact silhouette from the accepted block-in')
    cli.add_argument('--edit-only',type=Path,nargs=2,metavar=('ORIGINAL','MASK'),
                     help='只允许改动掩码的前景，逐格核对其余部分与原稿一致')
    cli.add_argument('--max-colors',type=int)
    cli.add_argument('--form', action='store_true', help='输出形体、对比重心、三阶明暗与镜像检查')
    cli.add_argument('--spine', nargs=4, type=float, metavar=('X1','Y1','X2','Y2'), help='只查轴向截面，不要求镜像对称')
    cli.add_argument('--crosscheck-grid',action='store_true',help='另用已安装的同级 pixel-art 渲染器核对文本源稿')
    cli.add_argument('--preview',type=int,metavar='N',help='另存无标记整数倍预览，保留背景与透明度')
    args=cli.parse_args(argv)
    if args.bg and not re.fullmatch('[0-9a-fA-F]{6}',args.bg):
        raise ValueError('--bg 需要 6 位十六进制色值')
    bg=ImageColor.getrgb('#'+args.bg) if args.bg else None
    if args.spine is not None and args.axis is not None:
        raise ValueError('主轴截面用 --spine，对称检查用 --axis 配合 --form')
    if args.spine is not None:
        args.form = True
    if args.kind=='tile' and (args.axis or args.rails or args.body or args.rows or args.form):
        raise ValueError('平铺模式使用 3×3 接缝检查，主体检查用于物品')
    if args.preview is not None and not 1 <= args.preview <= 64:
        raise ValueError('预览倍率须为 1 到 64 的整数')
    if args.crosscheck_grid and args.input.suffix.lower()!='.txt':
        raise ValueError('--crosscheck-grid 需要点阵源稿')
    im=load(args.input,args.crosscheck_grid)
    # In tile mode the background is part of the pattern.
    mask=split(im, None if args.kind=='tile' else bg)
    if args.edit_only:
        original,area=map(load,args.edit_only)
        local=check_region(original,im,area,None if args.kind=='tile' else bg)
    if bg:
        flat=Image.new('RGB',(16,16),bg)
        flat.paste(im,mask=im.getchannel('A'))
        im=flat.convert('RGBA')
    if args.lock:
        other=split(load(args.lock), None if args.kind=='tile' else bg)
        if not np.array_equal(mask,other):
            raise ValueError('剪影改变，请回到轮廓稿复核 '+str(points(mask^other)))
    # Include the background in the delivered RGB file, but exclude it from the art study.
    study_image=im.copy()
    if bg is not None and args.kind!='tile':
        study_image.putalpha(Image.fromarray(mask.astype(np.uint8)*255))
    record=diagnostics(im,mask)
    record.update(kind=args.kind, mode='RGB' if bg else 'RGBA', canvas=[16,16])
    if args.edit_only:record['edit_only']=local
    record['export_colors']=len(im.convert('RGB').getcolors(256)) if bg else record['colors']
    if args.max_colors is not None and record['export_colors']>args.max_colors:
        raise ValueError('导出颜色超出本次限制')
    body=mask.copy()
    if args.body:
        body=split(load(args.body))
        record['body_missing_xy']=points(body & ~mask)
        body &= mask
    if args.rows:
        start,end=args.rows
        if not 0 <= start <= end <= 15: raise ValueError('行号范围为 0 到 15')
        body[:start]=False
        body[end+1:]=False
    if not body.any(): raise ValueError('所选区域没有可检查的主体')
    if args.axis:record['axis']=mirror(body,args.axis)
    if args.rails:record['rails']=rails(body,args.rails)
    if args.kind=='tile':
        a=np.asarray(im).copy()
        a[a[:,:,3]==0]=0
        for axis,key in ((1,'left_right'),(0,'top_bottom')):
            diff=np.abs(a.astype(float)-np.roll(a,1,axis=axis)).mean(axis=2).mean(axis=1-axis)
            record[key]={'seam':round(float(diff[0]),1),'interior_median':round(float(np.median(diff[1:])),1)}
    marks = [(x,y,'#FA6C44') for x,y in record.get('axis',{}).get('unpaired_xy',[])]
    for x in record.get('rails',{}).get('check_columns',[]):
        col = x + args.rails[2]
        rows = np.flatnonzero(body[:,col])
        if len(rows):
            marks.append((col,int(rows[-1]),'#ED4B56'))
    marks.extend((x,y,'#33E5C6') for x,y in record.get('body_missing_xy',[]))
    review=panel(im,body,args.kind=='tile',args.axis,marks)
    output=im.convert('RGB') if bg else im
    files=[args.out/(args.input.stem+suffix) for suffix in ('.png','_proof.png','_check.json')]
    if args.form:
        record['form'] = form_tools['describe'](im, mask, body, args.spine or args.axis, args.rails)
        form_board = form_tools['render_sheet'](study_image, body, record['form'])
        files.append(args.out/(args.input.stem+'_form.png'))
    if args.preview is not None:
        preview_path=args.out/(args.input.stem+'_preview.png')
        files.append(preview_path)
        record['preview_scale']=args.preview
    if any(p.exists() for p in files): raise ValueError('目标已存在，请指定新的稿次目录')
    args.out.mkdir(parents=True, exist_ok=True)
    with files[0].open('xb') as f: output.save(f,format='PNG')
    with Image.open(files[0]) as saved:
        if saved.mode!=output.mode or saved.size!=output.size or saved.tobytes()!=output.tobytes():
            raise ValueError('PNG 回读不一致')
    with files[1].open('xb') as f: review.save(f,format='PNG')
    with files[2].open('x',encoding='utf-8') as f: json.dump(record,f,ensure_ascii=False,indent=2)
    if args.form:
        with files[3].open('xb') as f: form_board.save(f,format='PNG')
    if args.preview is not None:
        preview=output.resize((EDGE*args.preview,EDGE*args.preview),Image.Resampling.NEAREST)
        with preview_path.open('xb') as f: preview.save(f,format='PNG')
    print(json.dumps(record,ensure_ascii=False))

if __name__=='__main__':
    try:main()
    except (OSError,ValueError) as exc:sys.exit(str(exc))

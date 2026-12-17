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
dial_tools = runpy.run_path(str(Path(__file__).with_name('dial.py')))
inspect_dial = dial_tools['inspect_dial']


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

def check_aperture(mask, mode, rim=1):
    """Measure negative space against the object's own bounds, including cut-throughs at canvas edges."""
    if mode not in ('center','pair','left','right') or type(rim) is not int or not 1 <= rim <= EDGE:
        raise ValueError('请指定孔位 center/pair/left/right 和正整数壁厚')
    if ndimage.label(mask,FOUR)[1]!=1:
        raise ValueError('主体断开或仅角接，先连好框、桥或把手')
    holes,count=ndimage.label(ndimage.binary_fill_holes(mask) & ~mask,FOUR)
    if not count or (mode=='pair' and count!=2) or (mode in ('left','right') and count!=1):
        raise ValueError(f'孔位 {mode} 检测到 {count} 个独立透孔，请核对开口与连接')
    def center(region):
        y,x=np.where(region)
        return [float(x.min()+x.max())/2,float(y.min()+y.max())/2]
    cx,cy=center(mask)
    parts=sorted([holes==n for n in range(1,count+1)],key=lambda a:-a.sum())
    main=parts[0];x,y=center(main)
    if mode=='pair':
        parts.sort(key=lambda a:center(a)[0]);left,right=parts
        # Compare every open cell. Equal areas or equally sized boxes can still hide a shifted notch.
        yy,xx=np.where(left)
        if (xx.max()>=cx or np.where(right)[1].min()<=cx or left.sum()!=right.sum()
                or not right[yy,int(2*cx)-xx].all()):
            raise ValueError(f'双孔未沿 x={cx} 同高镜像，孔心 {center(left)} 和 {center(right)}，重查鼻桥及孔角')
    elif mode=='center':
        if (count>1 and parts[1].sum()==main.sum()) or [x,y]!=[cx,cy]:
            raise ValueError(f'主孔偏心或大小并列，孔心 {[x,y]}，外框中心 {[cx,cy]}，请先分离附件')
        yy,xx=np.where(main)
        if not main[int(2*cy)-yy,xx].all() or not main[yy,int(2*cx)-xx].all():
            raise ValueError('主孔台阶上下或左右未配对')
        parts=[main]
    elif (mode=='left' and np.where(main)[1].max()>=cx) or (mode=='right' and np.where(main)[1].min()<=cx):
        raise ValueError(f'透孔应完整落在 {mode} 侧，检查把手方向和壶身宽度')
    data=[]
    for part in parts:
        if not ndimage.binary_erosion(part,structure=np.ones((2,2),bool)).any():
            raise ValueError('透孔内需容下完整 2×2 留白，打开挤成细缝的部位')
        # Pad before measuring: an edge-touching outline still has a wall against the outside.
        distance=ndimage.distance_transform_cdt(np.pad(mask | part,1),metric='taxicab')[1:-1,1:-1]-1
        minimum=int(distance[part].min());weak=points(part & (distance==minimum))
        if minimum<rim:
            raise ValueError(f'孔壁最薄 {minimum} 格，要求 {rim} 格，复查孔边 {weak[:6]}')
        data.append({'center':center(part),'area':int(part.sum()),'rim':minimum,'weakest_xy':weak})
    return {'mode':mode,'body_center':[cx,cy],'count':count,'openings':data}


def check_edges(im, mask, plan, min_gap=1):
    """Preserve the order of explicitly paired light and dark cells, regardless of hue."""
    if type(min_gap) is not int or not 1 <= min_gap <= 255:
        raise ValueError('交界最低灰度差应在 1 到 255 之间')
    selected = split(plan)
    guide, value = plan.convert('L'), im.convert('L')
    gaps = []
    for x, y in points(selected):
        for u, v in ((x+1, y), (x, y+1)):
            if u >= EDGE or v >= EDGE or not selected[v, u]:
                continue
            pair = [[x, y], [u, v]]
            delta = guide.getpixel((x, y)) - guide.getpixel((u, v))
            if not delta:
                continue
            if not (mask[y, x] and mask[v, u]):
                raise ValueError('内形缺失 ' + str(pair))
            actual = value.getpixel((x, y)) - value.getpixel((u, v))
            if actual == 0:
                raise ValueError('内形在灰度下合并 ' + str(pair))
            if actual * delta < 0:
                raise ValueError('内形明暗反转 ' + str(pair))
            gaps.append((abs(actual), pair))
    if not gaps:
        raise ValueError('内形图至少要有一组上下或左右相邻且灰度不同的格子')
    minimum = min(gap for gap, _ in gaps)
    if minimum < min_gap:
        pair=next(pair for gap,pair in gaps if gap==minimum)
        raise ValueError(f'关键交界灰度差 {minimum} 低于约定 {min_gap}，请拉开明暗 {pair}')
    return {'pairs': len(gaps), 'min_gap': minimum,
            'weakest_xy': [pair for gap, pair in gaps if gap == minimum]}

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


def diagonal_line(axis):
    """Only integral intercepts preserve the pixel lattice under a 45-degree reflection."""
    if (not isinstance(axis,(list,tuple)) or len(axis)!=4 or
            any(type(v) not in (int,float) or not 0<=v<EDGE for v in axis)):
        raise ValueError('斜轴需要画布内的两组坐标')
    x,y,u,v=axis
    if x==u or abs(u-x)!=abs(v-y):
        raise ValueError('严格斜轴检查需要 45 度，其他角度用 --axis 观察')
    slope=1 if (u-x)*(v-y)>0 else -1
    offset=x-slope*y
    if int(offset)!=offset:
        raise ValueError('斜轴需经过整格中心，镜像位置出现半格')
    return slope,int(offset)


def diagonal_half(im,axis,side):
    slope,offset=diagonal_line(axis)
    yy,xx=np.nonzero(split(im))
    dx=xx-slope*yy-offset
    if (dx>0 if side=='left' else dx<0).any():
        raise ValueError('斜轴另一半已有像素，按每行交点区分左右')
    rx,ry=xx-dx,yy+slope*dx
    if ((rx<0)|(rx>=EDGE)|(ry<0)|(ry>=EDGE)).any():
        raise ValueError('斜向镜像超出画布，请移动轴或缩小半稿')
    mask=np.zeros((EDGE,EDGE),bool)
    mask[yy,xx]=mask[ry,rx]=True
    return shape_text(mask)


def require_diagonal(mask,axis):
    slope,offset=diagonal_line(axis)
    if not mask.any():raise ValueError('斜向检查需要可见主体')
    result=mirror(mask,axis)
    if result['unpaired_xy']:
        raise ValueError(f"斜轴两侧有 {len(result['unpaired_xy'])} 格未配对，复查 {result['unpaired_xy'][:8]}")
    yy,xx=np.where(mask)
    along=xx+slope*yy
    # Every two samples advance one pixel along both axes. Retain empty sections.
    return dict(result,diagonal=list(axis),offset=offset,first=int(along.min()),
                spans=np.bincount(along-along.min()).tolist())


def require_joined(mask):
    labels,count=ndimage.label(mask,FOUR)
    if count!=1:
        contacts=[]
        for y,x in np.argwhere(mask):
            for dx in (-1,1):
                if y+1<EDGE and 0<=x+dx<EDGE and mask[y+1,x+dx] and labels[y,x]!=labels[y+1,x+dx]:
                    contacts.append([[int(x),int(y)],[int(x+dx),int(y+1)]])
        raise ValueError(f'主体分为 {count} 段，请检查断开处和仅角接的部位 {contacts[:4]}')
    return True


def shape_text(mask):
    rows = [''.join('X' if cell else '.' for cell in row) for row in mask]
    return 'X = #738292\n---\n' + '\n'.join(rows) + '\n'


def validate_axis_x(axis_x):
    if not 0 <= axis_x <= EDGE-1 or (2*axis_x) % 1:
        raise ValueError('竖轴应在画布内，使用整格或半格坐标')


def mirror_half(im, axis_x, side):
    """Build a sprite from one authored half, retaining the original on disk."""
    validate_axis_x(axis_x)
    yy, xx = np.nonzero(split(im))
    opposite = xx > axis_x if side == 'left' else xx < axis_x
    if opposite.any():
        raise ValueError('另一半已有像素，半稿只画指定侧和中轴')
    target = int(2*axis_x) - xx
    if ((target < 0) | (target >= EDGE)).any():
        raise ValueError('镜像超出画布，请调整中轴或半稿宽度')
    mask = np.zeros((EDGE,EDGE), dtype=bool)
    mask[yy,xx] = mask[yy,target] = True
    return shape_text(mask)


def vertical_symmetry(mask, axis_x=None):
    """Check one common center through all occupied rows, including internal openings."""
    rows = []
    for y, row in enumerate(mask):
        xs = np.flatnonzero(row)
        if xs.size:
            rows.append([y, float(xs[0]+xs[-1])/2])
    if not rows:
        raise ValueError('共轴检查需要可见主体')
    if axis_x is None:
        # The most frequent row midpoint is a diagnostic anchor, not a tolerance.
        centers = [center for _,center in rows]
        axis_x = max(centers, key=centers.count)
    validate_axis_x(axis_x)
    mirrored = mirror(mask, (axis_x,0,axis_x,EDGE-1))
    return dict(axis_x=axis_x, offset_rows=[r for r in rows if r[1]!=axis_x], **mirrored)


def require_symmetry(mask, axis_x=None):
    result = vertical_symmetry(mask, axis_x)
    misses = result['unpaired_xy']
    if misses:
        raise ValueError(f"共轴检查失败，竖轴 x={result['axis_x']}，{len(misses)} 格未配对，"
                         f"偏移行与中点 {result['offset_rows']}，未配对坐标 {misses[:8]}")
    return result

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
    cli.add_argument('--require-symmetry',action='store_true',help='严格复查正视竖轴两侧的轮廓和内孔，偏移时停止导出')
    cli.add_argument('--require-outline',action='store_true',help='只核对外轮廓和向外开放的缺口，略过封闭内孔')
    cli.add_argument('--mirror-half',choices=('left','right'),help='用指定半稿和竖轴或严格斜轴生成单色剪影')
    cli.add_argument('--require-diagonal',action='store_true',help='按 --axis 指定的 45 度格线严格核对镜像')
    cli.add_argument('--joined',action='store_true',help='要求所选主体共边连通，检查断柄和仅角接的部位')
    cli.add_argument('--rails',nargs=4,type=int,metavar=('X0','X1','DX','DY'))
    cli.add_argument('--rows',nargs=2,type=int,metavar=('FIRST','LAST'))
    cli.add_argument('--lock',type=Path,help='require the exact silhouette from the accepted block-in')
    cli.add_argument('--dial',choices=(*dial_tools['MODES'],'other'),help='正视浅盘深针：表带圆壳、双针钟面、单针秒表；异形或分层稿用 other')
    cli.add_argument('--recenter',action='store_true',help='仅在盘形合格且针下同色时移针，另存后复检')
    cli.add_argument('--keep-edges',type=Path,help='用局部分区稿保留指定相邻格的明暗方向')
    cli.add_argument('--min-gap',type=int,help='关键交界需要保留的最小灰度差，与 --keep-edges 一起使用')
    cli.add_argument('--aperture',choices=('pair','center','left','right'),help='分查镜像双孔、居中主孔或单侧把孔')
    cli.add_argument('--rim',type=int,help='配合 --aperture 指定孔壁最薄格数')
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
    if args.mirror_half:
        if not args.axis or args.body or args.rows or args.bg or args.edit_only:
            raise ValueError('--mirror-half 需要单独的透明半稿和明确的 --axis')
        if not args.require_diagonal:args.require_symmetry = True
    if args.require_outline and args.require_symmetry:
        raise ValueError('外缘和完整剪影检查请择一使用')
    if args.min_gap is not None and not args.keep_edges:raise ValueError('--min-gap 需要 --keep-edges')
    if args.rim is not None and not args.aperture:raise ValueError('--rim 需要 --aperture')
    if args.aperture and args.kind=='tile':raise ValueError('孔位复查用于独立物品')
    if args.require_diagonal:
        if args.require_symmetry or args.require_outline or args.spine:
            raise ValueError('严格斜轴与竖轴、外缘、截面请分开使用')
        diagonal_line(args.axis)
    if args.joined and args.kind=='tile':raise ValueError('平铺模式请去掉 --joined，改查接缝')
    if args.require_symmetry or args.require_outline:
        if args.kind=='tile' or args.spine or (args.axis and (args.axis[0]!=args.axis[2] or args.axis[1]==args.axis[3] or not np.isfinite(args.axis).all())):
            raise ValueError('严格镜像检查仅用于正视物品的竖轴，斜轴请用 --axis 单独诊断')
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
    if args.mirror_half:
        half_text = (diagonal_half(im,args.axis,args.mirror_half) if args.require_diagonal else
                     mirror_half(im,args.axis[0],args.mirror_half))
        im = source(half_text)
    # In tile mode the background is part of the pattern.
    mask=split(im, None if args.kind=='tile' else bg)
    dial=None
    if not args.dial and args.kind=='item' and not args.mirror_half:
        # Recognisable draft names get the same preflight even outside a recognition round.
        args.dial=dial_tools['mode_for'](args.input.stem)
    if args.dial=='other':args.dial=None
    if args.recenter and not args.dial:
        raise ValueError('--recenter 需明确指定 --dial')
    if args.dial and (args.kind!='item' or args.mirror_half):
        raise ValueError('表盘检查用于完整物品稿')
    if args.dial:
        dial,im=inspect_dial(im,mask,args.dial,recenter=args.recenter)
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
    if dial:record['dial']=dial
    if args.edit_only:record['edit_only']=local
    if args.keep_edges:
        record['edges'] = check_edges(im,mask,load(args.keep_edges),1 if args.min_gap is None else args.min_gap)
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
    if args.aperture:
        if record.get('body_missing_xy'):raise ValueError('选定主体有缺格，先恢复再测孔位')
        blocked=ndimage.binary_fill_holes(body) & ~body & mask
        if blocked.any():raise ValueError('合稿遮住选区透孔 '+str(points(blocked)[:8]))
        record['aperture']=check_aperture(body,args.aperture,1 if args.rim is None else args.rim)
    if args.require_diagonal or args.joined:
        if record.get('body_missing_xy'):raise ValueError('所选主体存在缺格 '+str(record['body_missing_xy'][:8]))
        if args.require_diagonal:record['symmetry']=require_diagonal(body,args.axis)
        if args.joined:record['joined']=require_joined(body)
    if args.require_symmetry or args.require_outline:
        if record.get('body_missing_xy'):
            raise ValueError('主体掩码中有缺格 '+str(record['body_missing_xy'][:8]))
        checked = ndimage.binary_fill_holes(body) if args.require_outline else body
        result = require_symmetry(checked, args.axis[0] if args.axis else None)
        x = result['axis_x']
        args.axis = (x,0,x,EDGE-1)
        record['outline' if args.require_outline else 'symmetry'] = result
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
    if args.mirror_half:
        shape_path = args.out/(args.input.stem+'_shape.txt')
        files.append(shape_path)
    if dial and 'shift' in dial:
        # Return an editable, lossless companion even when the input was a PNG.
        palette={}
        symbols='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'
        rows=[]
        for y in range(EDGE):
            line=''
            for x in range(EDGE):
                if not mask[y,x]:line+='.';continue
                color=im.getpixel((x,y))[:3]
                key=len(palette)
                line+=palette.setdefault(color,symbols[key] if key<len(symbols) else chr(0x4e00+key))
            rows.append(line)
        fixed_text='\n'.join([*(f'{s} = #%02X%02X%02X'%rgb for rgb,s in palette.items()),'---',*rows])+'\n'
        restored=source(fixed_text)
        if not np.array_equal(split(restored),mask) or not np.array_equal(np.asarray(restored)[mask],np.asarray(study_image)[mask]):
            raise ValueError('移针后点阵回读不一致')
        fixed_path=args.out/(args.input.stem+'_centered.txt')
        files.append(fixed_path)
    if any(p.exists() for p in files): raise ValueError('目标已存在，请指定新的稿次目录')
    args.out.mkdir(parents=True, exist_ok=True)
    with files[0].open('xb') as f: output.save(f,format='PNG')
    with Image.open(files[0]) as saved:
        if saved.mode!=output.mode or saved.size!=output.size or saved.tobytes()!=output.tobytes():
            raise ValueError('PNG 回读不一致')
        if dial:
            verify,_=inspect_dial(saved.convert('RGBA'),mask,args.dial)
            if verify['pivot']!=dial['center']:raise ValueError('导出后针轴与盘心不一致')
    with files[1].open('xb') as f: review.save(f,format='PNG')
    with files[2].open('x',encoding='utf-8') as f: json.dump(record,f,ensure_ascii=False,indent=2)
    if args.form:
        with files[3].open('xb') as f: form_board.save(f,format='PNG')
    if args.preview is not None:
        preview=output.resize((EDGE*args.preview,EDGE*args.preview),Image.Resampling.NEAREST)
        with preview_path.open('xb') as f: preview.save(f,format='PNG')
    if args.mirror_half:
        with shape_path.open('x',encoding='utf8') as f: f.write(half_text)
    if dial and 'shift' in dial:
        with fixed_path.open('x',encoding='utf8') as f:f.write(fixed_text)
    print(json.dumps(record,ensure_ascii=False))

if __name__=='__main__':
    try:main()
    except (OSError,ValueError) as exc:sys.exit(str(exc))

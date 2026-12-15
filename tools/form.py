"""16px form studies. Descriptive measurements only. Never modify a sprite to fit a number."""
from itertools import groupby
from math import hypot

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

BACKS = {'light': '#EFE6DA', 'dark': '#141722'}
BANDS = (0.1, 0.3, 0.5, 0.7, 0.9)


def center(x, y, weights=None):
    if weights is not None and not weights.any():
        return None
    return [round(float(np.average(v, weights=weights)), 2) for v in (x, y)]


def weight_study(im, mask):
    """Separate silhouette, bounding box and background-dependent value contrast."""
    y, x = np.nonzero(mask)
    if not x.size:
        raise ValueError('形体检查需要非空主体')
    gray = np.asarray(im.convert('L'), dtype=float)
    tones = gray[mask]
    contrast = {}
    for key, color in BACKS.items():
        bg_l = Image.new('RGB', (1, 1), color).convert('L').getpixel((0, 0))
        contrast[key] = center(x, y, np.abs(tones - bg_l))
    widths = []
    for row in mask:
        cols = np.flatnonzero(row)
        widths.append(int(cols[-1] - cols[0] + 1) if cols.size else 0)
    ink = mask.sum(axis=1).tolist()
    width, height = max(widths), int(y.max() - y.min() + 1)
    long_run = max((sum(1 for _ in group) for solid, group in groupby(k == width for k in ink) if solid), default=0)
    core = ndimage.binary_erosion(mask, np.ones((3, 3), bool))
    return {
        'center': center(x, y),
        'core_pct': round(100 * int(core.sum()) / x.size, 1),
        'box_center': [(int(x.min()) + int(x.max()))/2, (int(y.min()) + int(y.max()))/2],
        'contrast_centers': contrast,
        'occupied': int(mask.sum()), 'row_ink': ink, 'widths': widths,
        'box_fill_pct': round(100 * int(mask.sum()) / ((int(x.max()-x.min())+1)*height), 1),
        'solid_core': int(core.sum()), 'widest_solid_run': long_run,
    }


def cut_intervals(coords, origin, normal):
    """Intersect one normal with unit pixel squares. Merge intervals, including a shared boundary only once."""
    lo = np.full(len(coords), -np.inf)
    hi = np.full(len(coords), np.inf)
    eps = 1e-9
    for offsets, component in zip((coords - origin).T, normal):
        if abs(component) < eps:
            hi[np.abs(offsets) > 0.5 + eps] = -np.inf
            continue
        mids = offsets / component
        radius = abs(0.5 / component)
        lo = np.maximum(lo, mids - radius)
        hi = np.minimum(hi, mids + radius)
    merged = []
    for a, b in sorted(zip(lo, hi)):
        if b - a <= eps:
            continue
        if merged and a <= merged[-1][1] + eps:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    return merged


def sections(mask, spine):
    """Measure transverse widths at five positions in the supplied local frame."""
    axis = np.asarray(spine, dtype=float).reshape(2, 2)
    start, end = axis
    dx, dy = end - start
    if not np.isfinite(axis).all() or (axis < 0).any() or (axis > 15).any() or hypot(dx, dy) < 1e-8:
        raise ValueError('主轴的两端须是画布内不同的有限点')
    normal = np.array([dy, -dx]) / hypot(dx, dy)
    coords = np.argwhere(mask)[:, ::-1]
    report = []
    for t in BANDS:
        origin = start + t * (end - start)
        spans = cut_intervals(coords, origin, normal)
        datum = {'at_pct': int(t * 100), 'origin': origin.round(3).tolist(), 'sides': None,
                 'span': 0, 'gap': 0, 'mid_offset': None, 'segments': []}
        if spans:
            lo, hi = spans[0][0], spans[-1][1]
            datum.update(sides=[round(float(max(0, -lo)), 2), round(float(max(0, hi)), 2)],
                         span=round(float(hi-lo), 2), mid_offset=round(float((lo+hi)/2), 2),
                         gap=round(float(hi-lo-sum(b-a for a,b in spans)), 2),
                         segments=[[(origin+k*normal).round(3).tolist() for k in pair] for pair in spans])
        report.append(datum)
    return report


def rail_chords(mask, config):
    """Measure shape of each rail separately, even when both drift together."""
    start, end, shift, _ = config
    result = {}
    for name, delta, pick in [('upper',0,0),('lower',shift,-1)]:
        edge = []
        for col in range(start+delta,end+delta+1):
            v = np.flatnonzero(mask[:,col])
            if len(v):
                edge.append((col, int(v[pick])))
        if len(edge) != end-start+1:
            result[name] = {'max_distance': None, 'peak_xy': []}
            continue
        (x0,y0),(x1,y1) = edge[0],edge[-1]
        numerators = [abs((x-x0)*(y1-y0)-(y-y0)*(x1-x0)) for x,y in edge]
        peak = max(numerators)
        result[name] = {
            'max_distance': round(peak / hypot(x1-x0, y1-y0), 3),
            'peak_xy': [list(p) for p,n in zip(edge,numerators) if n==peak and n],
        }
    return result


def describe(im, whole, body, spine=None, rails=None):
    out = {'whole':weight_study(im,whole)}
    if not np.array_equal(whole,body):
        out['body'] = weight_study(im,body)
    if spine is not None:
        out['spine'] = list(spine)
        out['sections'] = sections(body,spine)
    if rails is not None:
        out['rail_chords'] = rail_chords(body,rails)
    return out


def three_values(im, mask):
    """Approximate value grouping. Preserve the exact selected silhouette."""
    gray = np.asarray(im.convert('L'), dtype=float)
    low, high = gray[mask].min(), gray[mask].max()
    values = np.full_like(gray,144) if low==high else np.choose(
        np.digitize(gray,[low+(high-low)/3,low+2*(high-low)/3]), [45,134,231])
    rgba = np.zeros((*mask.shape,4),dtype=np.uint8)
    rgba[:,:,:3] = values[:,:,None]
    rgba[:,:,3] = mask*255
    return Image.fromarray(rgba)


def render_sheet(im, mask, detail):
    """Show diagnostic marks apart from a clean copy at 1×, 2× and 4×."""
    board = Image.new('RGB',(840,320),'#19202C')
    d=ImageDraw.Draw(board)
    font=ImageFont.load_default()
    def title(x,y,text,color='#E3E8F3'):
        d.text((x,y),text,fill=color,font=font)
    def box(image,x,y,scale,bg):
        base=Image.new('RGBA',(16,16),bg)
        base.alpha_composite(image)
        board.paste(base.convert('RGB').resize((16*scale,16*scale),Image.Resampling.NEAREST),(x,y))
    def xy(p):
        return (round(226+12*p[0]),round(34+12*p[1]))
    for i,name in enumerate(('SILHOUETTE / INNER 3x3','SECTIONS / MASS','3 VALUES','MIRROR / COLOR')):
        title(12+208*i,8,name)
    inner=ndimage.binary_erosion(mask,np.ones((3,3),bool))
    rgba=np.asarray(im).copy()
    rgba[:,:,3]=mask*255
    solid=np.zeros_like(rgba)
    solid[mask]=(243,223,187,255)
    solid[inner]=(187,114,72,255)
    box(Image.fromarray(solid),12,28,12,'#394558')
    solid[mask]=(222,229,234,255)
    box(Image.fromarray(solid),220,28,12,'#394558')
    if 'spine' in detail:
        axis=detail['spine']
        d.line([xy(axis[:2]),xy(axis[2:])],fill='#B85932',width=2)
        for row in detail['sections']:
            for pair in row['segments']:
                d.line([xy(p) for p in pair],fill='#068686',width=2)
    for edge in detail.get('rail_chords',{}).values():
        for p in edge['peak_xy']:
            x,y=xy(p);d.rectangle((x-3,y-3,x+3,y+3),fill='#B24364')
    info=detail.get('body',detail['whole'])
    x,y=xy([7.5,7.5])
    d.line((x-7,y,x+7,y),fill='#121B33',width=2)
    d.line((x,y-7,x,y+7),fill='#121B33',width=2)
    for pt,col,r in [(info['center'],'#DF3151',5),(info['contrast_centers']['dark'],'#217AC4',3),(info['contrast_centers']['light'],'#E7A500',2)]:
        if pt is None:continue
        x,y=xy(pt);d.ellipse((x-r,y-r,x+r,y+r),outline=col,width=2)
    box(three_values(im, mask),428,28,12,'#55657D')
    box(im.transpose(Image.Transpose.FLIP_LEFT_RIGHT),636,28,12,'#505A6A')
    title(12,230,'Ink %d   Core %d   Full rows %d' % (info['occupied'],info['solid_core'],info['widest_solid_run']))
    title(220,230,'Mass','#FF7993');title(269,230,'on dark','#63B2FF');title(327,230,'on light','#FFBF32')
    title(428,230,'Widths  '+' '.join(str(n) for n in info['widths']))
    for i,color in enumerate(('#EFE6DA','#141722','#8B8B8B')):
        left=12+140*i
        d.rectangle((left,249,left+134,316),fill=color)
        for pos,sc in [(3,1),(27,2),(66,4)]:box(im,left+pos,283-8*sc,sc,color)
    if 'sections' in detail:
        title(447,256,'Axis')
        for j,section in enumerate(detail['sections']):
            title(499+j*44,256,f"{section['at_pct']}%")
        for i,(key,t) in enumerate([('span','Width'),('mid_offset','Offset'),('gap','Gaps')]):
            values=['-' if s[key] is None else f'{s[key]:.1f}' for s in detail['sections']]
            title(447,271+i*14,t)
            for j,val in enumerate(values):title(499+j*44,271+i*14,val)
    else:
        title(448,262,'Compare filled rows with their outer widths.')
        title(448,282,'Inspect the negative space before adding detail.')
    return board

"""Front-view, light-faced analog dials with dark one-cell hands. Never infer the pivot from the whole sprite."""
import re
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

MODES = ('wrist', 'clock', 'single')


def mode_for(stem):
    names = {'wrist':('手表','腕表','wrist','wristwatch','wrist watch'),
             'clock':('闹钟','双铃闹钟','布谷鸟钟','咕咕钟','alarm','alarm clock','cuckoo','cuckoo clock'),
             'single':('秒表','计时秒表','stopwatch')}
    stem=re.sub(r'[_-](?:v?\d+|offset|centered)$','',stem.casefold())
    return next((mode for mode,terms in names.items() if stem in terms),None)


def round_center(mask, name, issues):
    y,x = np.where(mask)
    cx,cy = (int(x.min()+x.max())/2, int(y.min()+y.max())/2)
    crop = mask[y.min():y.max()+1,x.min():x.max()+1]
    spans = crop.sum(axis=1)
    w = crop.shape[1]
    # Quarter-turn and both reflections also catch a lopsided rim on a symmetric body.
    starts=np.diff(crop.astype(int),axis=1,prepend=0)==1
    if (not np.array_equal(crop,np.rot90(crop)) or not np.array_equal(crop,crop[:,::-1])
            or np.any(np.diff(spans[:len(spans)//2+1])<0)
            or not (2 <= spans[0] <= w*.65) or not np.all(starts.sum(1)==1)
            or not np.all(crop[:,w//2]) or not np.all(crop[w//2,:])):
        issues.append(f'{name}四向台阶或弧端异常，逐行宽度 {spans.tolist()}，先拆附件再重建圆形')
    if not (cx.is_integer() and cy.is_integer()):
        issues.append(f'{name}中心在半格 {(cx,cy)}，单格针轴改用奇数直径')
    return [cx,cy]


def wrist_case(mask, issues):
    widths = mask.sum(1)
    largest = int(widths.max())
    rows = np.flatnonzero(widths==largest)
    top = (int(rows[0]+rows[-1])-largest+1)//2
    end = top+largest
    if top<1 or end>=len(mask) or largest<7:
        issues.append('表壳两端需各露出一截表带，先分离侧冠和附件')
        return None
    case = mask.copy()
    case[:top]=False;case[end:]=False
    center = round_center(case,'表壳',issues)
    for band,side in ((mask[:top][::-1],'上'),(mask[end:],'下')):
        ys,xs = np.where(band)
        if (not len(xs) or not band[:ys.max()+1].any(1).all() or band.sum(1).max()>=largest-2
                or any(row.sum() and (row.sum()<2 or np.ptp(np.flatnonzero(row))+1!=row.sum()
                       or np.flatnonzero(row)[[0,-1]].sum()!=2*center[0]) for row in band)):
            issues.append(f'{side}表带偏轴、过宽或断开，沿表壳中心线重接')
    return center


def extract(im,mask):
    # Segment by relative tone and colour distance, keeping rim highlights out of the face.
    rgb=np.asarray(im.convert('RGB'),dtype=int)
    gray=np.asarray(im.convert('L'),dtype=int)
    colors,counts=np.unique(rgb[mask],axis=0,return_counts=True)
    bright=gray[mask].max()-35
    choices=[]
    for color,count in zip(colors,counts):
        if count<4:continue
        same=np.all(rgb==color,axis=2) & mask
        tone=int(gray[same][0])
        if tone<bright:continue
        lights=mask & (np.abs(rgb-color).max(2)<=50) & (gray>=tone-32)
        labels,n=ndi.label(lights)
        for i in range(1,n+1):
            area=labels==i
            if area.sum()>=12 and (same & area).any():
                choices.append((int((same & area).sum()),area,tone))
    if not choices:raise ValueError('未分出浅色表盘，需分层核对盘面、针轴与表壳')
    _,light,tone=max(choices,key=lambda t:t[0])
    # A hand touching the rim leaves the face open; fill enclosed holes and also inspect
    # dark connected strokes in the bounding box instead of trusting fill_holes alone.
    y,x=np.where(light); inner=np.zeros_like(mask)
    inner[y.min():y.max()+1,x.min():x.max()+1]=True
    dark=mask & (gray<=tone-100)
    holes=ndi.binary_fill_holes(light) & ~light
    if holes.any():
        if (holes & ~dark).any():raise ValueError('表盘内有破洞或杂色，核对盘底')
        return light|holes,holes
    # At a breached edge, split by actual ink colour so the adjacent shaded rim
    # cannot swallow the stroke. Only accept one compact, well-supported component.
    hands=[]
    for ink in np.unique(rgb[dark & inner],axis=0):
        labels,n=ndi.label(dark & np.all(rgb==ink,axis=2), np.ones((3,3)))
        for i in range(1,n+1):
            part=labels==i
            if 2<=part.sum()<=12 and not (part & ~inner).any() and (ndi.binary_dilation(part)&light).sum()>=part.sum()+1:
                hands.append(part)
    if len(hands)!=1:raise ValueError('指针与盘缘粘连、断开或无法分离，先露出针尖周围的盘底')
    return light|hands[0],hands[0]


def pivot_of(hands, center, mode):
    # A pivot is the common root of uninterrupted rays, never the ink centroid.
    possible=[]
    cells={tuple(map(int,pt)) for pt in np.argwhere(hands)[:,::-1]}
    for x,y in cells:
        rays={}
        for u,v in cells-{(x,y)}:
            dx,dy=u-x,v-y
            if dx and dy and abs(dx)!=abs(dy):break
            rays.setdefault((int(np.sign(dx)),int(np.sign(dy))),[]).append(max(abs(dx),abs(dy)))
        else:
            if len(rays)!=(1 if mode=='single' else 2):continue
            if any((-dx,-dy) in rays for dx,dy in rays):continue
            if all(len(dist)==max(dist) for dist in rays.values()):possible.append(([x,y],sorted(map(len,rays.values()))))
    if mode=='single':possible=[row for row in possible if row[0]==center]
    if len(cells)==3 and mode!='single':
        # In a tiny L each tip is also adjacent to the other on the diagonal.
        possible=[row for row in possible if sum(abs(x-row[0][0])+abs(y-row[0][1]) for x,y in cells)==2]
    if len(possible)!=1:raise ValueError('针轴不明确或指针断开，回到盘心起针并检查针根与针尖')
    return possible[0]


def inspect_dial(im,mask,mode,*,recenter=False):
    if mode not in MODES:raise ValueError('未知表盘模式')
    issues=[]
    case=wrist_case(mask,issues) if mode=='wrist' else None
    try:
        face,hands=extract(im,mask)
        center=round_center(face,'内盘',issues)
        if case and case!=center:issues.append(f'内盘 {center} 与表壳 {case} 不同心，先重排两圈')
        if (ndi.binary_dilation(face)&~mask).any():issues.append('表圈破口，先补齐盘外一圈')
        pivot,lengths=pivot_of(hands,center,mode)
    except ValueError as error:
        raise ValueError('；'.join([*issues,str(error)])) from error
    if mode!='single' and face.sum()>25 and lengths[0]==lengths[1]:issues.append('长短针等长，缩短时针一格')
    if pivot!=center:
        dx,dy=[c-p for c,p in zip(center,pivot)]
        if recenter and not issues:
            moved=ndi.shift(hands.astype(int),(int(dy),int(dx)),order=0).astype(bool)
            if moved.sum()!=hands.sum() or (moved & ~ndi.binary_erosion(face)).any():
                raise ValueError('移针后仍会碰圈，需缩短指针并重画')
            # Only fill vacated cells on an unambiguous flat ground. No painting of a new rim.
            rgba=np.array(im); ground=rgba[ndi.binary_dilation(hands) & face & ~hands]
            if len(np.unique(ground,axis=0))!=1:raise ValueError('针下跨越分色，需分层重画')
            rgba[hands]=ground[0];rgba[moved]=np.asarray(im)[hands]
            fixed=Image.fromarray(rgba)
            result,_=inspect_dial(fixed,mask,mode)
            result.update(previous_pivot=pivot,shift=[int(dx),int(dy)])
            return result,fixed
        action='先重建盘面再落针' if issues else f'整组平移 ({dx:g},{dy:g})'
        issues.append(f'指针偏心：针轴 {pivot}，盘心 {center}，{action}')
    if (hands & ~ndi.binary_erosion(face)).any():issues.append('针尖碰圈，保留至少一格盘底')
    if issues:raise ValueError('；'.join(issues))
    return {'mode':mode,'center':center,'case':case,'pivot':pivot,'lengths':lengths},im

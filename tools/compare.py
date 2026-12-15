"""Blind A/B/C study for 16px sprites, including native-size and mirrored thumbnails."""
import argparse
import json
from pathlib import Path
import runpy
from random import SystemRandom
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

proof = runpy.run_path(str(Path(__file__).with_name('proof.py')))


def delta(first, other, bg=None):
    edits=proof['visible_changes'](first,other,bg)
    return {name:proof['points'](mask) for name,mask in edits.items()}


def compare(paths, out, bg=None, *, blind=None, diff=False, max_changes=None):
    if not 2 <= len(paths) <= 4:
        raise ValueError('请提供 2 至 4 个候选稿')
    if max_changes is not None:
        if not 0 <= max_changes <= 256:raise ValueError('改动上限应在 0 到 256 之间')
        diff=True
    if blind is not None:
        if diff:raise ValueError('先匿名看图，再按原顺序检查差异')
        if blind.resolve()==out.resolve():raise ValueError('图板与对应表需要不同路径')
        if blind.exists() or out.exists():raise FileExistsError('图板或对应表已存在，请换名')
        paths=list(paths)
        SystemRandom().shuffle(paths)
    board = Image.new('RGB', (1142 if diff else 970, 50 + len(paths)*175), '#171E29')
    pen = ImageDraw.Draw(board)
    font = ImageFont.load_default()
    def text(x,y,s,color='#E3EAF6'):
        pen.text((x,y),s,font=font,fill=color)
    def stamp(image,x,y,scale,color):
        tmp=Image.new('RGBA',(16,16),color)
        tmp.alpha_composite(image)
        board.paste(tmp.convert('RGB').resize((scale*16,scale*16),Image.Resampling.NEAREST),(x,y))
    for x,t in ((50,'1x   2x     4x'),(231,'SHAPE'),(390,'3 VALUES'),(558,'MIRROR'),(739,'COLOR')):
        text(x,15,t)
    if diff:
        text(982,15,'+ add', '#75FBC0')
        text(1026,15,'- cut', '#FF8794')
        text(1064,15,'~ color', '#F9CC62')
    records=[]
    silhouettes=[]
    shapes=[]
    for i,path in enumerate(paths):
        im=proof['load'](path)
        mask=proof['split'](im,bg)
        if bg is not None:
            im.putalpha(Image.fromarray(mask.astype('uint8')*255))
        y=43+175*i
        name=chr(65+i)
        text(16,y+73,name,'#F4C86B')
        pen.line((12,y-4,956,y-4),fill='#424B55')
        # Compare single-colour block-ins at the same contrast even with different draft ink.
        mono = len(np.unique(np.asarray(im)[mask,:3],axis=0)) == 1
        for j,c in enumerate(('#EFE6DA','#141722')):
            top=y+5+j*78
            pen.rectangle((38,top,179,top+73),fill=c)
            thumb=im
            if mono:
                thumb=Image.new('RGBA',(16,16),'#1B2536' if j==0 else '#F4E6CE')
                thumb.putalpha(im.getchannel('A'))
            for x,sc in ((45,1),(71,2),(109,4)):
                stamp(thumb,x,top+37-8*sc,sc,c)
        sil=Image.new('RGBA',(16,16),'#F4E6CE')
        sil.putalpha(im.getchannel('A'))
        stamp(sil,207,y+11,9,'#333E51')
        reduced=proof['form_tools']['three_values'](im,mask)
        stamp(reduced,372,y+11,9,'#495467')
        stamp(im.transpose(Image.Transpose.FLIP_LEFT_RIGHT),537,y+11,9,'#4B5769')
        stamp(im,702,y+11,9,'#4B5769')
        yy,xx=np.nonzero(mask)
        shape=mask[yy.min():yy.max()+1,xx.min():xx.max()+1]
        repeat=next((j for j,other in enumerate(shapes) if np.array_equal(shape,other)),None)
        same_as=chr(65+repeat) if repeat is not None else None
        if i:
            changed=int(np.count_nonzero(silhouettes[0]^mask))
            text(862,y+38,'vs A')
            text(862,y+55,f'{changed} cells','#F4C86B')
            text(862,y+71,'shape delta')
            if same_as is not None:
                reason='Same' if np.array_equal(silhouettes[repeat],mask) else 'Moved'
                text(862,y+104,reason+' as '+same_as,'#89E6CB')
        metrics=proof['diagnostics'](im,mask)
        pieces=len(metrics['islands8'])
        groups=metrics['groups4']
        holes=len(metrics['enclosed_clear_xy'])
        text(862,y+11,f'Ink {int(mask.sum())}')
        text(862,y+122,f'4-way {groups}  8-way {pieces}', '#F4C86B' if pieces>1 else '#BBCCD0')
        text(862,y+139,f'Gap cells {holes}', '#BBCCD0')
        if diff:
            if i==0:first=im.copy()
            edits=delta(first,im,bg)
            count=sum(map(len,edits.values()))
            if max_changes is not None and count>max_changes:
                raise ValueError(f'{name} 相对 A 改了 {count} 格，超过 {max_changes} 格')
            stamp(sil,980,y+11,9,'#354151')
            for key,ink in [('added','#75FBC0'),('removed','#FF8794'),('recolored','#F9CC62')]:
                for x0,y0 in edits[key]:
                    left,top=980+x0*9,y+11+y0*9
                    pen.rectangle((left,top,left+8,top+8),fill=ink,outline='#192132')
            text(980,y+156,'A  reference' if not i else f'{count} changes vs A')
        silhouettes.append(mask)
        shapes.append(shape)
        records.append({'label':name,'source':path.name,'occupied':int(mask.sum()),
                        'islands8':metrics['islands8'],'groups4':groups,'enclosed_clear_xy':metrics['enclosed_clear_xy'],
                        'same_shape_as':same_as,
                        'shape_delta_vs_a':int(np.count_nonzero(silhouettes[0]^mask))})
        if diff:records[-1].update(changed_vs_a=count,changes=edits)
    if blind is not None:
        board=board.crop((0,0,856,board.height))
        mapping={row['label']:str(path) for row,path in zip(records,paths)}
        records=[{'label':label} for label in mapping]
        blind.parent.mkdir(parents=True,exist_ok=True)
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('xb') as stream:
        try:
            board.save(stream,format='PNG')
            if blind is not None:
                with blind.open('x',encoding='utf-8') as key_file:
                    json.dump(mapping,key_file,ensure_ascii=False,indent=2)
        except Exception:
            stream.close()
            out.unlink(missing_ok=True)
            raise
    return records


def lineup(paths, out, bg=None):
    """Inventory-size visual comparison. Keep the full canvas and one luminance scale."""
    if not 2<=len(paths)<=9:raise ValueError('套装图板需要 2 至 9 个稿件')
    board=Image.new('RGB',(120+len(paths)*90,443),'#16212D')
    pen=ImageDraw.Draw(board)
    font=ImageFont.load_default()
    light='#E9DFD0';dark='#222633';mid='#838A90'
    views=[('1x  light',1,light),('1x  dark',1,dark),('2x  light',2,light),('2x  dark',2,dark),
           ('4x  color',4,mid),('4x  gray',4,mid),('4x  shape',4,dark)]
    rows=[]
    for i,path in enumerate(paths):
        art=proof['load'](path)
        mask=proof['split'](art,bg)
        alpha=Image.fromarray(mask.astype('uint8')*255)
        art.putalpha(alpha)
        gray=art.convert('L').convert('RGBA');gray.putalpha(alpha)
        shape=Image.new('RGBA',art.size,light);shape.putalpha(alpha)
        label=chr(65+i);cx=151+90*i
        pen.text((cx,15),label,fill='#E3EAF6',font=font,anchor='mm')
        top=31
        for title,scale,background in views:
            size=16*scale
            cy=top+size//2+6
            if i==0:pen.text((13,cy),title,fill='#E3EAF6',font=font,anchor='lm')
            pen.rectangle((cx-41,top,cx+40,top+size+11),fill=background)
            source=gray if title.endswith('gray') else shape if title.endswith('shape') else art
            tile=source.resize((size,size),Image.Resampling.NEAREST)
            board.paste(tile,(cx-size//2,top+6),tile)
            top+=size+17
        rows.append({'label':label,'source':str(path),'occupied':int(mask.sum())})
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('xb') as stream:board.save(stream,format='PNG')
    return rows

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('drafts',nargs='+',type=Path)
    parser.add_argument('--out',required=True,type=Path)
    parser.add_argument('--bg',help='dedicated background colour RRGGBB in opaque item images')
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--blind',type=Path,metavar='KEY.json',help='随机排序，将稿件对应表另存，不显示文件名与指标')
    mode.add_argument('--diff',action='store_true',help='显示相对 A 增、删、改色的格子')
    mode.add_argument('--lineup',action='store_true',help='同排观察 2 至 9 件物品的实体大小、亮度和轮廓')
    parser.add_argument('--max-changes',type=int,help='每稿相对 A 的可见变化格上限，自动启用 --diff')
    options=parser.parse_args()
    bg=bytes.fromhex(options.bg) if options.bg else None
    if bg is not None and len(bg)!=3:raise ValueError('背景需要六位十六进制 RGB')
    if options.lineup:
        if options.max_changes is not None:parser.error('--lineup 需要单独使用，改动上限用于比稿')
        rows=lineup(options.drafts,options.out,tuple(bg) if bg else None)
    else:
        rows=compare(options.drafts,options.out,tuple(bg) if bg else None,
                     blind=options.blind,diff=options.diff,max_changes=options.max_changes)
    print(json.dumps(rows,ensure_ascii=False,indent=2))

if __name__=='__main__':
    try:main()
    except (OSError,ValueError) as exc:sys.exit(str(exc))

"""编译 16×16 动画源稿，输出 Java 竖帧条、元数据、实速 GIF 和逐步环回检查图。"""
import argparse
from io import BytesIO
import json
from pathlib import Path
import runpy
import sys
from PIL import Image, ImageDraw

tools = Path(__file__).resolve().parent
proof = runpy.run_path(str(tools/'proof.py'))
lib = runpy.run_path(str(tools/'collection.py'))
visible = lib['rgba_bytes']


def png(image):
    stream = BytesIO()
    image.save(stream,format='PNG')
    return stream.getvalue()


def matrix(path, edits):
    lines = path.read_text(encoding='utf-8-sig').splitlines()
    proof['source']('\n'.join(lines))
    start = lines.index('---') + 1
    touched = set()
    for edit in edits:
        if not isinstance(edit,list) or len(edit)!=3:
            raise ValueError('每段改动需要 [x, y, 横向色号串]')
        x,y,ink = edit
        if (type(x) is not int or type(y) is not int or not isinstance(ink,str) or not ink
                or not 0<=y<16 or not 0<=x<=16-len(ink) or any(c.isspace() for c in ink)):
            raise ValueError('色号串为空或越界 '+str(edit))
        cells = {(col,y) for col in range(x,x+len(ink))}
        if cells & touched:
            raise ValueError('同一帧内多次写入 '+str(sorted(cells & touched)))
        touched.update(cells)
        row = lines[start+y]
        lines[start+y] = row[:x]+ink+row[x+len(ink):]
    return proof['source']('\n'.join(lines))


def changes(a,b):
    left,right=visible(a),visible(b)
    return [i//4 for i in range(0,1024,4) if left[i:i+4]!=right[i:i+4]]


def compile_source(path):
    data=json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(data,dict) or set(data)-{'base','mask','frames','animation'}:
        raise ValueError('源稿字段为 base、mask、frames、animation')
    items=data.get('frames')
    if not isinstance(items,list) or not 2<=len(items)<=512:
        raise ValueError('需要 2 至 512 个存储格')
    for key in ['base','mask']:
        if key in data and (not isinstance(data[key],str) or not data[key]):
            raise ValueError('路径无效 '+key)
    base=path.parent/data['base'] if 'base' in data else None
    original=proof['load'](base) if base else None
    if original is not None and set(original.getchannel('A').tobytes())-{0,255}:
        raise ValueError('底稿需要硬边')
    allowed=None
    if 'mask' in data:
        if not base:
            raise ValueError('指定 mask 时需要 base 作为固定基准')
        mask=proof['split'](proof['load'](path.parent/data['mask']))
        if mask.all():
            raise ValueError('掩码需留出固定区')
        allowed={i for i,value in enumerate(mask.flat) if value}
    art=Image.new('RGBA',(16,16*len(items)))
    for i,item in enumerate(items):
        if isinstance(item,str) and item:
            frame=proof['load'](path.parent/item)
        elif isinstance(item,list) and base and base.suffix.lower()=='.txt':
            frame=matrix(base,item)
        else:
            raise ValueError(f'第 {i} 格需要文件名，或提供文本 base 后使用改动列表')
        if set(frame.getchannel('A').tobytes())-{0,255}:
            raise ValueError(f'第 {i} 格含半透明像素')
        if allowed is not None:
            outside=set(changes(original,frame))-allowed
            if outside:
                raise ValueError(f'第 {i} 格超出允许区域 '+str([(n%16,n//16) for n in sorted(outside)]))
        art.paste(frame,(0,i*16))
    anim=data.get('animation',{})
    if not isinstance(anim,dict) or set(anim)-{'width','height','frames','frametime','interpolate'}:
        raise ValueError('请核对 animation 字段')
    if isinstance(anim.get('frames'),list):
        for step in anim['frames']:
            if isinstance(step,dict) and set(step)-{'index','time'}:
                raise ValueError('步骤仅接受 index 和 time')
    meta={'animation':anim}
    raw=png(art)
    metadata=json.dumps(meta,ensure_ascii=False,separators=(',',':')).encode()
    if len(metadata)>65536:
        raise ValueError('元数据超过 64 KiB')
    frames,steps,interp=lib['native_frames'](raw,meta)
    report=lib['motion_data'](frames,steps,interp)
    report['unused']=sorted(set(range(len(frames)))-{i for i,_ in steps})
    report['timeline']=steps
    report['states']=len({visible(frames[i]) for i,_ in steps})
    report['preview']='authored steps only' if interp else 'discrete'
    report['duration_ms']=report['ticks']*50
    report['transitions']=[len(changes(frames[i],frames[j])) for (i,_),(j,_) in zip(steps,steps[1:]+steps[:1])]
    report['holds']=[n for n,v in enumerate(report['transitions']) if not v]
    if allowed is not None:
        report['allowed_cells']=len(allowed)
    return raw,metadata,frames,steps,report


def runs(frames,steps):
    result=[]
    for index,ticks in steps:
        obs=visible(frames[index])
        if result and result[-1][0]==obs:
            result[-1][1]+=ticks*50
        else:
            result.append([obs,ticks*50])
    return result


def gif(frames,steps,scale,tile=False):
    # One exact palette. Slot zero clears the previous pose, even for a fully blank cel.
    seq=runs(frames,steps)
    side=16*scale*(3 if tile else 1)
    if not 1<=scale<=32 or side*side*len(seq)>32000000:
        raise ValueError('预览过大，请减小 --scale')
    colors={}
    images=[]
    for raw,ms in seq:
        if ms>655350:
            raise ValueError('连续停留超出 GIF 时长上限')
        pixels=[]
        for r,g,b,a in zip(*[iter(raw)]*4):
            pixels.append(colors.setdefault((r,g,b),len(colors)+1) if a else 0)
        if len(colors)>255:
            raise ValueError('硬边透明 GIF 最多使用 255 个可见色')
        images.append(bytes(pixels))
    palette=bytes(3)+bytes(c for rgb in colors for c in rgb)
    palette=palette.ljust(768,b'\0')
    for n,pixels in enumerate(images):
        frame=Image.frombytes('P',(16,16),pixels)
        frame.putpalette(palette)
        if tile:
            board=Image.new('P',(48,48));board.putpalette(palette)
            for x in range(0,48,16):
                for y in range(0,48,16):
                    board.paste(frame,(x,y))
            frame=board
        images[n]=frame.resize((side,side),Image.Resampling.NEAREST)
    stream=BytesIO()
    images[0].save(stream,format='GIF',save_all=True,append_images=images[1:],loop=0,
                   duration=[ms for _,ms in seq],transparency=0,background=0,disposal=2,optimize=False)
    with Image.open(BytesIO(stream.getvalue())) as im:
        if im.info.get('loop')!=0 or im.n_frames!=len(seq):
            raise ValueError('GIF 循环或帧数与时序不符')
        for i,(_,ms) in enumerate(seq):
            im.seek(i)
            images[i].info['transparency']=0
            if im.info.get('duration')!=ms or visible(im)!=visible(images[i]):
                raise ValueError(f'GIF 第 {i} 步的透明度、颜色或时长异常')
    return stream.getvalue()


def review(frames,steps):
    cols=min(8,len(steps))
    board=Image.new('RGB',(128*cols,142*((len(steps)+cols-1)//cols)),'#15202C')
    pen=ImageDraw.Draw(board)
    for n,(idx,t) in enumerate(steps):
        x,y=128*(n%cols)+5,142*(n//cols)+4
        current=frames[idx];after=frames[steps[(n+1)%len(steps)][0]]
        pen.text((x,y),f'{n+1}  #{idx}  {t}t',fill='#F8E9BB')
        for k,bg in enumerate(('#25384A','#F9EED7')):
            xx=x+86;yy=y+18+24*k
            pen.rectangle((xx,yy,xx+21,yy+21),fill=bg)
            board.paste(current,(xx+3,yy+3),current)
        big=current.resize((80,80),Image.Resampling.NEAREST)
        pen.rectangle((x,y+18,x+79,y+97),fill='#344758')
        board.paste(big,(x,y+18),big)
        diff=changes(current,after)
        for cell in diff:
            xx=x+85+(cell%16)*2;yy=y+69+(cell//16)*2
            pen.rectangle((xx,yy,xx+1,yy+1),fill='#F3B751')
        label='WRAP' if n==len(steps)-1 else 'next'
        pen.text((x,y+107),f'{label}  {len(diff)} px',fill='#70DBD2' if label=='next' else '#FFD26B')
    return png(board)


def render(path,out,scale=12,tile=False):
    raw,meta,frames,steps,report=compile_source(path)
    if len(steps)>512:
        raise ValueError('逐步检查图最多支持 512 步')
    name=path.stem
    files={name+'.png':raw,name+'.png.mcmeta':meta}
    files[name+'.gif']=gif(frames,steps,scale,tile)
    files[name+'_proof.png']=review(frames,steps)
    report.update(scale=scale,tile=tile,gif_frames=len(runs(frames,steps)))
    files[name+'_check.json']=json.dumps(report,ensure_ascii=False,indent=2).encode()
    for filename in files:
        if (out/filename).exists():
            raise ValueError('已有输出，请换目录 '+str(out/filename))
    out.mkdir(exist_ok=True,parents=True)
    for filename,content in files.items():
        with (out/filename).open('xb') as stream:
            stream.write(content)
    return report


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path)
    cli.add_argument('--out',type=Path,required=True)
    cli.add_argument('--scale',type=int,default=12)
    cli.add_argument('--tile',action='store_true',help='GIF 预览 3×3 平铺')
    args=cli.parse_args()
    print(json.dumps(render(args.source,args.out,args.scale,args.tile),ensure_ascii=False,indent=2))


if __name__=='__main__':
    try:
        main()
    except (OSError,ValueError) as exc:
        sys.exit(str(exc))

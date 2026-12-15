"""Local-only 16px reference browser. The portable catalogue contains no source artwork."""
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, BadZipFile
import argparse
import json
import re
import runpy
import sys
from hashlib import sha256, sha512

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT/'references'/'collection.json'
CACHE = ROOT.parents[2]/'.narrafork'/'item-study' if len(ROOT.parents)>2 else None


def native_frames(data, meta):
    """Read a Java vertical 16×N strip with explicit animation metadata. Never rescale."""
    anim = meta.get('animation') if isinstance(meta,dict) else None
    if not isinstance(anim,dict):
        raise ValueError('需要 animation 对象')
    for field in ('width','height'):
        value=anim.get(field,16)
        if type(value) is not int or value!=16:
            raise ValueError('动画帧宽高必须均为 16')
    with Image.open(BytesIO(data)) as source:
        w,h=source.size
        if source.format!='PNG' or w!=16 or not 32<=h<=8192 or h%16 or source.n_frames!=1:
            raise ValueError('仅支持 16 像素宽、单帧高 16 的竖向 PNG 帧条')
        strip=source.convert('RGBA')
    frames=[strip.crop((0,top,16,top+16)) for top in range(0,h,16)]
    order=anim.get('frames',[])
    default=anim.get('frametime',1)
    interp=anim.get('interpolate',False)
    if not isinstance(order,list) or len(order)>4096 or type(interp) is not bool:
        raise ValueError('播放顺序或插值类型错误')
    if type(default) is not int or default<1:
        raise ValueError('默认停留时间须为正整数')
    steps=[]
    for obj in order or range(len(frames)):
        index=obj.get('index') if isinstance(obj,dict) else obj
        duration=obj.get('time',default) if isinstance(obj,dict) else default
        if type(index) is not int or not 0<=index<len(frames):
            raise ValueError('帧索引超出图像范围')
        if type(duration) is not int or duration<1:
            raise ValueError('单步停留时间须为正整数')
        steps.append((index,duration))
    return frames,steps,interp


def rgba_bytes(image):
    rgba=image.convert('RGBA')
    # Invisible RGB data must not count as changes or new sprite variants.
    rgba.paste((0,0,0,0),mask=rgba.getchannel('A').point([255]+[0]*255))
    return rgba.tobytes()


def motion_data(frames,steps,interpolate):
    cells=[list(zip(*[iter(rgba_bytes(frame))]*4)) for frame in frames]
    if len({tuple(cells[i]) for i,_ in steps})<2:
        raise ValueError('实际播放的帧没有可见变化')
    sequence=steps[1:]+steps[:1]
    diffs=[]; edges=[]; changed=set()
    for (current,_),(after,_) in zip(steps,sequence):
        pairs=list(zip(cells[current],cells[after]))
        altered={i for i,(a,b) in enumerate(pairs) if a!=b}
        changed.update(altered)
        diffs.append(len(altered))
        edges.append(sum((a[3]>0)!=(b[3]>0) for a,b in pairs))
    return dict(stored=len(frames),steps=len(steps),ticks=sum(t for _,t in steps),
                used_frames=len({i for i,_ in steps}),interpolate=interpolate,
                changed_cells=len(changed),peak_alpha_change=max(edges),
                wrap_change=diffs[-1],peak_change=max(diffs),
                opaque_or_clear=all(c[3] in (0,255) for row in cells for c in row))


def add_strip(board, y, title, frames, steps, label):
    d=ImageDraw.Draw(board)
    d.text((10,y+3),title,fill='#9FE5D8')
    # Sample authored steps, not the storage order or interpolated frames.
    count=min(8,len(steps))
    for j in range(count):
        pos=round(j*(len(steps)-1)/max(1,count-1));idx,duration=steps[pos]
        x=10+j*114
        art=frames[idx].resize((80,80),Image.Resampling.NEAREST)
        board.paste(art,(x,y+23),art)
        board.paste(frames[idx],(x+85,y+55),frames[idx])
        d.text((x,y+108),f'{pos+1}: {idx} / {duration}t' if label else f'{pos+1}',fill='#F6D998')


def save_image(board,dest):
    dest.parent.mkdir(exist_ok=True,parents=True)
    with dest.open('xb') as stream:board.save(stream,format='PNG')


def read_art(z, ident, animated=False):
    namespace,name=ident.split(':',1)
    path=f'assets/{namespace}/textures/item/{name}.png'
    def read(member,limit):
        if member not in z.NameToInfo or z.getinfo(member).file_size>limit:
            raise ValueError('缺失或超过大小限制 '+member)
        return z.read(member)
    raw=read(path,1048576)
    if animated:
        meta=json.loads(read(path+'.mcmeta',65536).decode('utf-8-sig'))
        return native_frames(raw,meta)
    with Image.open(BytesIO(raw)) as image:
        if image.size!=(16,16) or image.format!='PNG' or image.n_frames!=1:
            raise ValueError('静态样本必须是单帧 16×16 PNG')
        return image.convert('RGBA')


def browse(catalog, group, folder=None, sheet=None):
    record=catalog['groups'][group]
    kind=record['kind']; animated=kind=='animation'
    output={'group':group,'kind':kind,'title':record['title'],'focus':record['focus'],'exercise':record['exercise'],'items':[]}
    samples=[];checked=set()
    for idx,entry in enumerate(record['entries']):
        ident=entry['id']; namespace=ident.split(':')[0]; pack=catalog['sources'][namespace]
        item={'ref':ident,'release_id':pack['release_id'],'priority':idx<2 and kind!='state','measurements':entry['measures']}
        output['items'].append(item)
        if sheet is None:continue
        if folder:
            path=folder/pack['filename']
            if path not in checked:
                if not path.is_file() or sha512(path.read_bytes()).hexdigest()!=pack['sha512']:
                    raise ValueError('需要与索引匹配的发布包 '+pack['filename'])
                checked.add(path)
        else:
            archive=pack['slug']+('.motion.zip' if animated else '.study.zip')
            roots=(CACHE, CACHE.parent/'spark4-study') if CACHE else ()
            path=next((folder_path/archive for folder_path in roots if (folder_path/archive).is_file()),None)
            if not path:raise ValueError('缺少本地样本缓存。可省略 --sheet 读取离线笔记，或用 --jars 指向对应发布包目录。')
        with ZipFile(path) as z:art=read_art(z,ident,animated)
        if animated:
            frames,steps,interpolate=art
            digest=motion_hash(frames,steps,interpolate)
            item['timeline']=steps
        else:digest=sha256(rgba_bytes(art)).hexdigest()
        if digest!=entry['digest']:raise ValueError('本地样本与索引不符 '+ident)
        samples.append((ident,art))
    if sheet:
        if kind=='static':
            study=runpy.run_path(str(ROOT/'tools'/'study.py'))
            study['study_sheet']([(f'{j+1} '+n.split('/')[-1].split(':')[-1],im) for j,(n,im) in enumerate(samples)],sheet)
        else:
            board=Image.new('RGB',(924,128*(len(samples) if animated else 1)),'#393D49')
            if animated:
                for j,(name,(frames,steps,_)) in enumerate(samples):
                    add_strip(board,128*j,name,frames,steps,True)
            else:
                add_strip(board,0,group,[im for _,im in samples],[(j,1) for j in range(len(samples))],False)
            save_image(board,sheet)
        output['sheet']=str(sheet)
    return output


def motion_hash(frames,steps,interpolate):
    return sha256(b''.join(map(rgba_bytes,frames))+json.dumps([steps,interpolate],separators=(',',':')).encode()).hexdigest()


def routes():
    return json.loads(INDEX.with_name('routes.json').read_text(encoding='utf-8'))


def request_text(query):
    """Remove common delivery instructions and comma-delimited exclusions."""
    text=query.casefold().strip()
    if not text:raise ValueError('请给出物品名称或形状、材质、功能词')
    text=re.sub(r'透明背景|透明底|背景透明|透明通道',' ',text)
    # Keep the head noun in phrases like 不带玻璃的木杯.
    text=re.sub(r'(?:不带|不含|没有|无须)([^的，,；;。！!？?\n]+)的',' ',text)
    text=re.sub(r'(?:不要|不加|不带|不含|去掉|去除|删掉|排除|避免|禁止)'
                r'.*?(?=[，,；;。！!？?\n]|改用|改成|换成|保留|只要|但要|$)',' ',text)
    # Treat a material name followed by 色 as a colour cue, even inside long names.
    return re.sub(r'(?:奶油|琥珀|象牙|珍珠|蜂蜜|巧克力|胡桃木|青铜|黄铜|古铜|铜绿|铜|黄金|金|白银|银|铁|木|青瓷|翡翠|玫瑰金|玫瑰)色',' ',text)


def suggest(catalog, query, *, all_matches=False):
    """Match by position so a longer phrase only hides words inside that phrase."""
    text=request_text(query)
    result={}
    for facet,rows in routes().items():
        candidates=[]
        for row,(terms,groups,action) in enumerate(rows):
            for term in terms.split():
                word=term.casefold()
                if word not in text:continue
                for match in re.finditer(re.escape(word),text):
                    candidates.append((match.start(),match.end(),term,row))
        candidates.sort(key=lambda hit:(-len(hit[2]),hit[0]))
        spans=[];seen=set();hits=[]
        for start,end,term,row in candidates:
            if any(left<=start and end<=right for left,right in spans):continue
            spans.append((start,end))
            key=term if all_matches else row
            if key in seen:continue
            seen.add(key)
            _,groups,action=rows[row]
            hits.append({'命中':term,'组':groups.split(),'画法':action})
            if not all_matches and len(hits)==2:break
        result[facet]=hits
    named=[k for k,g in catalog['groups'].items() if text in (k,g['title'].casefold())]
    if named:result['同名组']=named
    if not any(result.values()):
        result['改写']='先画主块、连接处和缺口。再把专名改成可见特征查询，例如「圆环 玻璃 照明」或「薄片 纸 支付」。'
    return result


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('group',nargs='?')
    cli.add_argument('--find',metavar='描述',help='离线按外形、材质、功能找画法与参考组')
    cli.add_argument('--all-matches',action='store_true',help='与 --find 合用，保留同组的多个特征和第三项以后的匹配')
    cli.add_argument('--jars',type=Path)
    cli.add_argument('--sheet',type=Path)
    cli.add_argument('--strip',type=Path,help='own 16px vertical strip with .png.mcmeta')
    args=cli.parse_args()
    if args.all_matches and args.find is None:cli.error('--all-matches 需要 --find')
    if args.find is not None and (args.group or args.jars or args.sheet or args.strip):
        cli.error('--find 单独查询，出图时请改用返回的组名')
    if args.strip:
        if args.group or args.jars:cli.error('--strip 需单独使用')
        meta=args.strip.with_suffix('.png.mcmeta')
        if args.strip.stat().st_size>1048576 or meta.stat().st_size>65536:raise ValueError('帧条或元数据过大')
        art=native_frames(args.strip.read_bytes(),json.loads(meta.read_text(encoding='utf-8-sig')))
        data=motion_data(*art);data['timeline']=art[1]
        if args.sheet:
            board=Image.new('RGB',(924,128),'#393D49');add_strip(board,0,'16x16 | authored frames',art[0],art[1],True);save_image(board,args.sheet)
    else:
        library=json.loads(INDEX.read_text(encoding='utf-8'))
        if args.find is not None:data=suggest(library,args.find,all_matches=args.all_matches)
        elif not args.group:
            if args.sheet or args.jars:cli.error('请选择一个组')
            data={key:group['title'] for key,group in library['groups'].items()}
        elif args.group not in library['groups']:cli.error('组名无效，请省略组名列出可用项')
        else:data=browse(library,args.group,args.jars,args.sheet)
    print(json.dumps(data,ensure_ascii=False,indent=2))

if __name__=='__main__':
    try:main()
    except (OSError,ValueError,BadZipFile) as exc:sys.exit(str(exc))

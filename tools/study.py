"""Read selected 16×16 images from a local client or mod JAR. No code execution or extraction."""
import argparse
from collections import Counter
from io import BytesIO
import json
from pathlib import Path
from statistics import median
import sys
from zipfile import ZipFile, BadZipFile
from PIL import Image, ImageDraw

SETS = Path(__file__).resolve().parents[1] / 'references' / 'sets.json'


def measure(art):
    # The reference numbers refer to opaque colours only. Keep fractional alpha visible in the report.
    pixels = Counter(art.get_flattened_data() if hasattr(art,'get_flattened_data') else art.getdata())
    opaque = Counter({p[:3]:n for p,n in pixels.items() if p[3]==255})
    area = sum(opaque.values())
    if not area:
        return None
    x0,y0,x1,y1 = art.getbbox()
    return dict(width=x1-x0,height=y1-y0,area=area,colors=len(opaque),
                top3=round(sum(n for _,n in opaque.most_common(3))/area,3),
                partial=sum(n for p,n in pixels.items() if 0<p[3]<255))


def study_sheet(images, dest):
    canvas = Image.new('RGB',(832, ((len(images)+3)//4)*156),'#262C36')
    draw = ImageDraw.Draw(canvas)
    for i, (name, art) in enumerate(images):
        x, y = i%4*208, i//4*156
        draw.rectangle((x+6,y+6,x+201,y+149),fill='#474F5F')
        mono = Image.new('RGBA',(16,16),'#F5EACF')
        mono.putalpha(art.getchannel('A'))
        for im, dx, dy, scale in ((art,12,12,7),(mono,132,18,4),(art,134,95,1),(art,158,87,2)):
            tile=im.resize((16*scale,16*scale),Image.Resampling.NEAREST)
            canvas.paste(tile,(x+dx,y+dy),tile)
        draw.text((x+12,y+130),name,fill='#F4F5FC')
    dest.parent.mkdir(exist_ok=True,parents=True)
    with dest.open('xb') as output:
        canvas.save(output,format='PNG')


def analyze(archive, pack, group, sheet=None):
    images=[]
    presets=json.loads(SETS.read_text(encoding='utf-8'))[pack]
    groups=presets['groups']
    if group and group not in groups:
        raise ValueError('可选组 '+', '.join(groups))
    selected={group:groups[group]} if group else groups
    result={'preset':presets['edition'],'input':archive.name,'groups':{}}
    with ZipFile(archive) as jar:
        for key,names in selected.items():
            category='block' if key=='block' else 'item'
            rows={}
            for name in names.split():
                path=f"assets/{presets['namespace']}/textures/{category}/{name}.png"
                if path not in jar.NameToInfo:
                    raise ValueError(f'未找到 {path}，请核对来源与版本')
                if jar.getinfo(path).file_size>1_048_576:
                    raise ValueError('图像文件过大 '+path)
                with Image.open(BytesIO(jar.read(path))) as im:
                    if im.format!='PNG' or im.size!=(16,16) or im.n_frames!=1:
                        raise ValueError('预期为独立的 16×16 PNG '+path)
                    art=im.convert('RGBA')
                    values=measure(art)
                    if sheet:
                        images.append((name,art))
                if values is None:
                    raise ValueError('无可统计的不透明像素 '+path)
                rows[name]=values
            result['groups'][key]={'median':{k:median(row[k] for row in rows.values()) for k in ('width','height','area','colors','top3')},'samples':rows}
    if sheet:
        study_sheet(images,sheet)
    return result


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('archive',type=Path)
    cli.add_argument('--pack',choices=('vanilla','fd','kc'),default='vanilla')
    cli.add_argument('--group')
    cli.add_argument('--sheet',type=Path,help='optional local-only PNG study board')
    a=cli.parse_args()
    try: print(json.dumps(analyze(a.archive,a.pack,a.group,a.sheet),ensure_ascii=False,indent=2))
    except (ValueError, BadZipFile, OSError) as exc: sys.exit(str(exc))

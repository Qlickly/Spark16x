"""离线检索原生 16 格特效；仅从本地已核验的来源制作学习图板。"""
import argparse
from hashlib import sha512
import json
from pathlib import Path
import re
import runpy
import sys
from zipfile import BadZipFile, ZipFile
from PIL import Image

lib = runpy.run_path(str(Path(__file__).with_name('collection.py')))
INDEX = lib['INDEX'].with_name('effects.json')
CACHE = lib['CACHE'].parent / 'fx7-study' if lib['CACHE'] else None


def read_art(row, source, jars=None, checked=None):
    if jars:
        path = jars / source['filename']
        if checked is None or path not in checked:
            if not path.is_file() or sha512(path.read_bytes()).hexdigest() != source['sha512']:
                raise ValueError('需要与索引匹配的发布包 ' + path.name)
            if checked is not None:
                checked.add(path)
    else:
        path = CACHE / (row['mod'] + '.fx.zip') if CACHE else None
        if not path or not path.is_file():
            raise ValueError('缺少本地学习缓存，请省略 --sheet 或用 --jars 指定对应发布包目录')
    name = row['path']
    with ZipFile(path) as z:
        for member, limit in ((name,1048576), (name+'.mcmeta',65536)):
            if member not in z.NameToInfo or z.getinfo(member).file_size > limit:
                raise ValueError('缺失或超限 ' + member)
        art = lib['native_frames'](z.read(name), json.loads(z.read(name+'.mcmeta').decode('utf-8-sig')))
    if lib['motion_hash'](*art) != row['digest']:
        raise ValueError('本地条目与索引不符 ' + name)
    return art


def select(data, query=None, mod=None, variants=False):
    groups = data['groups']
    rows = data['entries']
    if mod:
        term = mod.casefold()
        rows = [r for r in rows if term in (r['mod'],data['sources'][r['mod']]['title'].casefold())]
        if not rows:
            raise ValueError('未收录该模组，使用 --mods 查看来源')
    if query is not None:
        term = lib['request_text'](query).strip()
        if not term:
            raise ValueError('请给出特效名、组名或编号')
        if re.fullmatch(r'f\d+',term):
            return [r for r in rows if r['id'].lower() == term]
        if term in groups:
            rows = [r for r in rows if r['group'] == term]
        else:
            matches = [(t,k) for k,g in groups.items() for t in g['tags'].split()+[g['title']] if t in term]
            tags = {k for t,k in matches if not any(t!=other and t in other for other,_ in matches)}
            if not tags:
                tags = {k for k,g in groups.items() if term in g['title']}
            def rank(row):
                return (row['group'] not in tags, row['id'])
            rows = sorted((r for r in rows if r['group'] in tags or term in r['path'].casefold() or term == r['mod']),key=rank)
    if variants:
        return rows
    unique = {}
    for r in rows:
        unique.setdefault(r['pattern'],r)
    return list(unique.values())


def sheet(data, rows, path, jars=None):
    board = Image.new('RGB',(924,128*len(rows)),'#303643')
    checked = set()
    for i,r in enumerate(rows):
        frames,steps,interp = read_art(r,data['sources'][r['mod']],jars,checked)
        title = f"{r['id']} | {r['mod']} | {r['path'].split('/textures/')[1]} | {r['ticks']}t" + (' | keyframes only' if interp else '')
        lib['add_strip'](board,i*128,title,frames,steps,True)
    lib['save_image'](board,path)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('query',nargs='?',help='中文特效、路径片段、组名或 F 编号')
    cli.add_argument('--mods',action='store_true',help='显示出处与核验值')
    cli.add_argument('--mod',help='slug 或完整模组名')
    cli.add_argument('--variants',action='store_true',help='保留同一变化区域序列的所有版本')
    cli.add_argument('--limit',type=int,default=8)
    cli.add_argument('--offset',type=int,default=0)
    cli.add_argument('--sheet',type=Path)
    cli.add_argument('--jars',type=Path)
    args=cli.parse_args()
    data=json.loads(INDEX.read_bytes())
    if args.jars and not args.sheet:
        cli.error('--jars 仅在制作 --sheet 时使用')
    if not 1 <= args.limit <= 64 or args.offset < 0:
        cli.error('每页 1 到 64 条，起点从 0 开始')
    if args.mods:
        if args.query or args.mod or args.sheet:
            cli.error('--mods 单独使用')
        result=data['sources']
    elif args.query is None and not args.mod:
        if args.sheet:
            cli.error('制作图板时先指定检索范围')
        result={k:{**group,'files':sum(r['group']==k for r in data['entries']),
                   'patterns':len(select(data,k))} for k,group in data['groups'].items()}
    else:
        rows=select(data,args.query,args.mod,args.variants)
        subset=rows[args.offset:args.offset+args.limit]
        if not subset:
            cli.error('没有匹配项，省略参数查看组名与关键词，或检查 --offset')
        specific = args.query and re.fullmatch(r'f\d+',args.query.strip().lower())
        result={'total':len(rows),'offset':args.offset,
                'focus':{r['group']:data['groups'][r['group']]['focus'] for r in subset},
                'items':[{**r,'source':data['sources'][r['mod']]} if specific else
                         {k:v for k,v in r.items() if k not in ('timeline','digest')} for r in subset]}
        if args.sheet:
            sheet(data,subset,args.sheet,args.jars)
            result['sheet']=str(args.sheet)
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':
    try:
        main()
    except (OSError,ValueError,BadZipFile) as exc:
        sys.exit(str(exc))

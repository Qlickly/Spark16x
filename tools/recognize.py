"""Two-pass recognition review. Keep draft guesses separate from the source and feature brief."""
import argparse
import hashlib
import json
from pathlib import Path
from random import SystemRandom
import runpy
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
critique = runpy.run_path(str(HERE / 'critique.py'))
proof = critique['proof']
subject_card = runpy.run_path(str(HERE / 'subjects.py'))['subject_card']


def save(path, data):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write('\n')


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def text(value):
    return isinstance(value, str) and bool(value.strip())


def words(entries, label):
    if not isinstance(entries, list) or not all(map(text, entries)):
        raise ValueError(f'{label} 需要非空字符串组成的列表')
    return [s.strip() for s in entries]


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_image(path, reference=False):
    if reference and path.suffix.lower() == '.png':
        with Image.open(path) as im:
            if im.format != 'PNG' or im.n_frames != 1 or max(im.size) > 256:
                raise ValueError('原图请提供最长边不超过 256 的单帧 PNG')
            if not im.convert('RGBA').getbbox():
                raise ValueError('原图为空白')
            return im.convert('RGBA')
    im = proof['load'](path)
    proof['split'](im)
    return im


def stamp(board, im, x, y, scale):
    tile = im.resize((scale*im.width, scale*im.height), Image.Resampling.NEAREST)
    board.paste(tile, (x - tile.width//2, y - tile.height//2), tile)


def panel(pictures, reveal=False):
    # Anonymous labels and two fixed backgrounds; no source names or diagnostic hints.
    side = max([128] + [max(im.size) for row in pictures.values() for im in row.values()]) if reveal else 0
    height = side + 22 if reveal else 76
    extra = 4*(side+14) if reveal else 0
    b = Image.new('RGB', (296+extra, 42+height*len(pictures)), '#1c2230')
    d = ImageDraw.Draw(b)
    d.text((46, 12), '1x      2x            1x      2x', fill='#e2e2ed')
    columns = ['source', 'baseline', 'draft', 'gray']
    if reveal:
        for j, title in enumerate(columns):
            d.text((296 + j*(side+14) + side//2, 18), title.upper(), fill='#82e2dc', anchor='mm')
    for j, (label, row) in enumerate(pictures.items()):
        cy = 36 + j*height + height//2
        d.text((12, cy), label, fill='#f4dc98', anchor='lm')
        for dx, bg in [(38, '#f5ebd8'), (162, '#101423')]:
            d.rectangle((dx, cy-30, dx+117, cy+29), fill=bg)
            stamp(b, row['draft'], dx+30, cy, 1)
            stamp(b, row['draft'], dx+80, cy, 2)
        if not reveal:
            continue
        gray = row['draft'].convert('L').convert('RGBA')
        gray.putalpha(row['draft'].getchannel('A'))
        for k, field in enumerate(columns):
            x = 296 + k*(side+14)
            im = gray if field == 'gray' else row.get(field)
            if im is None:
                d.text((x+side//2, cy), '-', fill='#9da7ae', anchor='mm')
                continue
            d.rectangle((x, cy-side//2, x+side-1, cy+side//2-1), fill='#777e8c')
            stamp(b, im, x+side//2, cy, side//max(im.size))
    return b


def matches_rejection(image, card):
    """Compare visible layout, ignoring palette changes, translation and horizontal flips."""
    if not card.get('rejected'):
        return False
    layout = critique['layout'](image, proof['split'](image))[:2]
    for source in card['rejected']:
        past = read_image(HERE.parent/source)
        for variant in (past, past.transpose(Image.Transpose.FLIP_LEFT_RIGHT)):
            if layout == critique['layout'](variant, proof['split'](variant))[:2]:
                return True
    return False


def check_symmetry(image, scope):
    if scope is False:
        return None
    mask = proof['split'](image)
    if scope is True:
        return proof['require_symmetry'](mask)
    if isinstance(scope,dict) and 'diagonal' in scope:
        if set(scope)-{'diagonal','joined'} or type(scope.get('joined',False)) is not bool:
            raise ValueError('斜向主体用 diagonal 和可选的布尔值 joined')
        result=proof['require_diagonal'](mask,scope['diagonal'])
        if scope.get('joined'):result['joined']=proof['require_joined'](mask)
        return result
    if not isinstance(scope, dict) or set(scope) - {'axis_x','rows'} or type(scope.get('axis_x')) not in (float,int):
        raise ValueError('symmetric 需要布尔值或指定 axis_x 和可选 rows 的对象')
    rows = scope.get('rows', [0,15])
    if (not isinstance(rows,list) or len(rows)!=2 or any(type(n) is not int for n in rows)
            or not 0 <= rows[0] <= rows[1] <= 15):
        raise ValueError('rows 需要从 0 到 15 的起止行')
    mask[:rows[0]] = False
    mask[rows[1]+1:] = False
    return dict(proof['require_symmetry'](mask, scope['axis_x']), rows=rows)


def preflight(image, card, symmetric=False):
    result = check_symmetry(image,symmetric)
    if matches_rejection(image, card):
        raise ValueError('与该题已退稿的轮廓和分色布局相同。' + card.get('reject','请重新安排主形和连接'))
    if card.get('dial'):
        proof['inspect_dial'](image,proof['split'](image),card['dial'])
    return result


def start(manifest, folder, *, independent=False):
    return start_entries(load(manifest), manifest.parent, folder, independent=independent)


def start_entries(entries, base, folder, *, independent=False):
    if not isinstance(entries, list) or not 1 <= len(entries) <= 12:
        raise ValueError('请提供 1 至 12 项的 JSON 数组')
    key, pictures, answers = {}, {}, {}
    for index, entry in enumerate(SystemRandom().sample(entries, len(entries))):
        code = chr(65+index)
        if not isinstance(entry, dict) or not text(entry.get('name')) or not text(entry.get('draft')):
            raise ValueError('每项需要 name 与 draft')
        name = entry['name'].strip()
        card = subject_card(name) or {}
        keep = words(entry.get('keep', card.get('keep', [])), 'keep')
        if not keep or len(keep) != len(set(keep)):
            raise ValueError('请指定可逐项观察且不重复的特征 keep')
        item = {'name': name, 'keep': keep, 'aliases': words(entry.get('aliases', []), 'aliases'), 'files': {}}
        combined = entry.get('combined',card.get('combined',False))
        symmetric = entry.get('symmetric',False)
        if type(combined) is not bool:
            raise ValueError('combined 需要布尔值')
        item['symmetric'] = symmetric
        item['reviewer'] = '独立复核' if independent else '自评'
        item['combined'] = combined
        answers[code] = {'guess':'','cue':''}
        if combined:
            answers[code].update(second='',alternative='',clear=None)
        pictures[code] = {}
        for field in ['draft', 'source', 'baseline']:
            if field not in entry:
                continue
            if not text(entry[field]):
                raise ValueError(f'{field} 路径为空')
            file = (base / entry[field]).resolve()
            pictures[code][field] = read_image(file, field == 'source')
            item['files'][field] = {'path': str(file), 'sha256': fingerprint(file)}
        draft = pictures[code]['draft']
        preflight(draft, card, symmetric)
        aperture=entry.get('aperture',card.get('aperture',False))
        if aperture is not False:
            rim=entry.get('rim',1)
            proof['check_aperture'](proof['split'](draft),aperture,rim)
            item.update(aperture=aperture,rim=rim)
        elif 'rim' in entry:
            raise ValueError('rim 需要指定 aperture 孔位')
        key[code] = item
    folder.mkdir(parents=True, exist_ok=False)
    panel(pictures).save(folder/'blind.png')
    save(folder/'key.json', key)
    save(folder/'answers.json', answers)
    save(folder/'initial.json', {name:fingerprint(folder/name) for name in ('blind.png','key.json')})
    return {'items': len(key), 'stage': '先看 blind.png，在 answers.json 记录第一眼和依据'}


def read_round(folder):
    key = load(folder/'key.json')
    answers = load(folder/'answers.json')
    if not isinstance(answers, dict) or set(answers) != set(key):
        raise ValueError('答案字母与本轮不一致')
    pictures = {}
    for label, item in key.items():
        answer = answers[label]
        if not isinstance(answer, dict) or not all(text(answer.get(k)) for k in ['guess','cue']):
            raise ValueError(f'{label} 缺少第一眼或依据；认不出时如实填未知')
        if item.get('combined'):
            if not text(answer.get('second')) or (answer['cue'].strip().casefold()==answer['second'].strip().casefold() and answer['cue'].strip()!='未知'):
                raise ValueError(f'{label} 第二处线索应独立描述，读不出请写未知')
            if not text(answer.get('alternative')) or type(answer.get('clear')) is not bool:
                raise ValueError(f'{label} 记录可能的误读，并用 clear 明确两处线索是否都清晰')
        pictures[label] = {}
        for field, record in item['files'].items():
            path = Path(record['path'])
            if fingerprint(path) != record['sha256']:
                raise ValueError(f'{label} 稿件或参照已经改变，另开一轮')
            pictures[label][field] = read_image(path, field == 'source')
    return key, answers, pictures


def reveal(folder):
    if not (folder/'initial.json').is_file():
        raise ValueError('缺少开轮记录，请另开一轮')
    initial = load(folder/'initial.json')
    for name in ('blind.png','key.json'):
        if initial.get(name) != fingerprint(folder/name):
            raise ValueError('开轮后匿名图板或对应表发生变化，请另开一轮')
    key, answers, pictures = read_round(folder)
    if (folder/'review.json').exists() or (folder/'compare.png').exists():
        raise FileExistsError('本轮已经揭题，改稿请另开一轮')
    review = {}
    for label, item in key.items():
        review[label] = {'name': item['name'], 'first': answers[label],
                         'features': {f: {'visible': None, 'evidence': ''} for f in item['keep']}}
        if 'baseline' in item['files']:
            review[label]['baseline'] = {'regressed': None, 'evidence': ''}
    panel(pictures, reveal=True).save(folder/'compare.png')
    save(folder/'review.json', review)
    save(folder/'snapshot.json', {name: fingerprint(folder/name) for name in ('blind.png','key.json','answers.json','compare.png')})
    return {'items': len(key), 'stage': '对照 compare.png 逐项记录 review.json'}


def check(folder):
    pinned = load(folder/'snapshot.json')
    for name in ('blind.png','key.json','answers.json','compare.png'):
        if pinned.get(name) != fingerprint(folder/name):
            raise ValueError('揭题后首读、图板或对应表发生变化，请另开一轮')
    key, answers, pictures = read_round(folder)
    review = load(folder/'review.json')
    if not isinstance(review,dict) or set(key) != set(review):
        raise ValueError('缺少审图条目')
    result = {}
    for label, item in key.items():
        row = review[label]
        if row['first'] != answers[label] or row['name'] != item['name'] or set(row['features']) != set(item['keep']):
            raise ValueError(f'{label} 首读或题面被改写')
        names = {s.casefold() for s in [item['name'], *item['aliases']]}
        issues = []
        card = subject_card(item['name']) or {}
        draft = pictures[label]['draft']
        if matches_rejection(draft, card):
            issues.append('与本题已退稿的布局相同')
        elif card.get('dial'):
            try:
                proof['inspect_dial'](draft,proof['split'](draft),card['dial'])
            except ValueError as exc:
                issues.append(str(exc))
        if isinstance(item.get('symmetric'),dict) and 'diagonal' in item['symmetric']:
            try:
                check_symmetry(draft,item['symmetric'])
            except ValueError as exc:
                issues.append(str(exc))
        if item.get('aperture'):
            try:
                proof['check_aperture'](proof['split'](draft),item['aperture'],item['rim'])
            except ValueError as exc:
                issues.append(str(exc))
        if answers[label]['guess'].strip().casefold() not in names:
            issues.append('首读误认')
        if item.get('combined'):
            answer=answers[label]
            if not answer['clear'] or any(answer[k].strip() in ('未知','没有','无','不清楚','看不出') for k in ('cue','second')):
                issues.append('原大仍有歧义')
        def assess(mark, field, expected, why):
            if not isinstance(mark, dict) or type(mark.get(field)) is not bool or not text(mark.get('evidence')):
                raise ValueError(f'{label} 缺少明确判断或画面依据：{why}')
            if mark[field] != expected:
                issues.append(why)
        for feature, mark in row['features'].items():
            assess(mark, 'visible', True, feature)
        if 'baseline' in item['files']:
            assess(row.get('baseline'), 'regressed', False, '相比基线退步')
        recorded = item.get('reviewer','复核') + '已记录'
        result[label] = {'status': '返工' if issues else recorded, 'issues': issues}
    return result


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='action',required=True)
    init=sub.add_parser('start');init.add_argument('manifest',type=Path)
    init.add_argument('folder',type=Path)
    init.add_argument('--independent',action='store_true',help='仅供未见题面和参考的独立审图者，默认自评')
    for name in ('reveal','check'):
        sub.add_parser(name).add_argument('folder',type=Path)
    args=parser.parse_args(argv)
    if args.action=='start': result=start(args.manifest,args.folder,independent=args.independent)
    elif args.action=='reveal': result=reveal(args.folder)
    else: result=check(args.folder)
    print(json.dumps(result,ensure_ascii=False))
    if args.action=='check' and any(v['issues'] for v in result.values()):
        raise SystemExit(1)


if __name__=='__main__':
    try: main()
    except (OSError,ValueError,KeyError,TypeError) as error: sys.exit(str(error))

import contextlib
import io
import json
from pathlib import Path
import runpy
import tempfile
import unittest

import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
review=runpy.run_path(str(ROOT/'tools/recognize.py'))
proof=review['proof']
atlas=runpy.run_path(str(ROOT/'tools/atlas.py'))


def art(name):
    return proof['load'](ROOT/'examples/form'/(name+'.txt'))


def dial(image,mode='wrist',fix=False):
    return proof['inspect_dial'](image,proof['split'](image),mode,recenter=fix)


def offset(dx,dy):
    # Preserve the outline and all other pixels so a silhouette-only check would pass.
    source=art('wrist')
    pixels=np.array(source)
    ink=pixels[7,7].copy()
    yy,xx=np.where((pixels==ink).all(2))
    pixels[yy,xx]=pixels[7,6]
    pixels[yy+dy,xx+dx]=ink
    return Image.fromarray(pixels)


class DialTests(unittest.TestCase):
    def test_old_silhouette_passes_but_face_and_pivot_fail(self):
        old=art('wrist_offset')
        proof['require_symmetry'](proof['split'](old),7.5)
        with self.assertRaisesRegex(ValueError,r'内盘.*针轴 \[8, 8\].*碰圈'):
            dial(old,fix=True)
        for image in (old,old.transpose(Image.Transpose.FLIP_LEFT_RIGHT)):
            with self.assertRaises(ValueError):dial(image)

    def test_translation_uses_local_center(self):
        for dx,dy in [(0,0),(1,1),(-2,1)]:
            im=Image.new('RGBA',(16,16));im.paste(art('wrist'),(dx,dy))
            record,_=dial(im)
            for key in ('case','pivot','center'):self.assertEqual(record[key],[7+dx,7+dy])
            self.assertEqual(record['lengths'],[2,3])
        self.assertEqual(dial(art('wrist').transpose(Image.Transpose.FLIP_LEFT_RIGHT))[0]['pivot'],[8,7])

    def test_detect_new_drift_and_repair_flat_face(self):
        for dx,dy in ((-1,0),(1,0),(0,1)):
            im=offset(dx,dy);expected=art('wrist')
            with self.assertRaisesRegex(ValueError,'偏心'):dial(im)
            if dy:
                # The shifted tip abuts the shadow at (9,9); only a flat-ground variant is safe.
                with self.assertRaisesRegex(ValueError,'分色'):dial(im,fix=True)
                for draft in (im,expected):draft.putpixel((9,9),draft.getpixel((6,6)))
            before=im.tobytes();record,fixed=dial(im,fix=True)
            self.assertEqual(record['shift'],[-dx,-dy]);self.assertEqual(before,im.tobytes())
            self.assertEqual(fixed.tobytes(),expected.tobytes())
            self.assertNotIn('shift',dial(fixed,fix=True)[0])

    def test_reject_geometry_breaks_instead_of_painting_over_them(self):
        im=art('wrist');im.putpixel((7,6),im.getpixel((6,6)))
        with self.assertRaises(ValueError):dial(im,fix=True)
        im=art('wrist');im.putpixel((4,0),im.getpixel((5,0)));im.putpixel((9,0),(0,0,0,0))
        with self.assertRaisesRegex(ValueError,'表带'):dial(im,fix=True)
        im=art('wrist');im.putpixel((3,4),(0,0,0,0));im.putpixel((11,4),(0,0,0,0))
        with self.assertRaisesRegex(ValueError,'表壳'):dial(im,fix=True)
        im=art('wrist');im.putpixel((4,4),im.getpixel((3,4)))
        with self.assertRaisesRegex(ValueError,'内盘'):dial(im,fix=True)
        im=offset(-1,0);im.putpixel((5,6),im.getpixel((7,11)))
        with self.assertRaisesRegex(ValueError,'分色'):dial(im,fix=True)
        im=art('wrist');im.putpixel((7,3),im.getpixel((7,7)))
        with self.assertRaisesRegex(ValueError,'碰圈'):dial(im)

    def test_default_export_and_editable_repair(self):
        with tempfile.TemporaryDirectory() as path:
            folder=Path(path);src=folder/'腕表_v5.png';out=folder/'new'
            offset(-1,0).save(src);raw=src.read_bytes()
            args=[str(src),'--out',str(out)]
            with self.assertRaisesRegex(ValueError,'偏心'):proof['main'](args)
            self.assertFalse(out.exists())
            with contextlib.redirect_stdout(io.StringIO()) as result:proof['main'](args+['--recenter'])
            self.assertEqual(json.loads(result.getvalue())['dial']['shift'],[1,0])
            self.assertEqual(src.read_bytes(),raw)
            for name in ('腕表_v5.png','腕表_v5_centered.txt'):
                self.assertEqual(proof['load'](out/name).tobytes(),art('wrist').tobytes())
            with self.assertRaisesRegex(ValueError,'已存在'):proof['main'](args+['--recenter'])

    def test_mixed_lineup_identifies_only_the_defective_item(self):
        with tempfile.TemporaryDirectory() as path:
            sheet=Path(path)/'candidates.png'
            args=[str(ROOT/'examples/form'/(name+'.txt')) for name in ('wrist','wrist_offset','cassette')]
            with self.assertRaisesRegex(ValueError,'盘面返工：B .*偏心'),contextlib.redirect_stdout(io.StringIO()):
                review['critique']['main'](args+['--out',str(sheet)])
            self.assertTrue(sheet.is_file())
            items=json.loads(sheet.with_suffix('.json').read_bytes())['items']
            self.assertEqual(items[0]['dial']['pivot'],[7,7])
            self.assertEqual([row['label'] for row in items if 'dial_issue' in row],['B'])
            self.assertNotIn('dial',items[2])

    def test_recognition_checks_by_topic_even_for_anonymous_files(self):
        for term in ('腕表','双铃闹钟','秒表','布谷鸟钟'):
            card=review['subject_card'](term)
            im=proof['load'](ROOT/card['study'])
            review['preflight'](im,card)
            with self.assertRaisesRegex(ValueError,'退稿'):
                review['preflight'](proof['load'](ROOT/card['rejected'][0]),card)
        with tempfile.TemporaryDirectory() as path:
            directory=Path(path);bad=directory/'x.png';offset(-1,0).save(bad)
            with self.assertRaisesRegex(ValueError,'偏心'):
                review['start_entries']([{'name':'wristwatch','draft':'x.png'}],directory,directory/'round')
            self.assertFalse((directory/'round').exists())
        review['preflight'](art('wrist_offset'),{'name':'其他题材'})

    def test_group_studies_and_complete_name_routing(self):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            atlas['main'](['--workflow','腕表','折叠日晷','机械蝴蝶怀表','星云苹果原型杯','--index','absent'])
        data=json.loads(output.getvalue());watch,unknown,mix,partial=data['逐件']
        self.assertIn('组图复查',data);self.assertIn('--dial wrist',watch['结构复检'])
        self.assertIn('闹钟',watch['近形候选']);self.assertNotIn('缺卡查证',watch)
        for item in (unknown,mix,partial):
            self.assertFalse(item['完整命中']);self.assertIn('检索词',item['缺卡查证'])
        self.assertEqual(mix['局部候选'],['蝴蝶','怀表']);self.assertIn('组合拆解',mix)
        self.assertIn('苹果',partial['局部候选'])
        for names in ('闹钟 秒表 手表 布谷鸟钟','相机 收音机 磁带 老式电视机','摩卡壶 法压壶 手摇磨豆机 咖啡滤杯'):
            cards=atlas['vocabulary']['contrast'](names.split())
            self.assertEqual(len({c['练习稿'] for c in cards.values()}),4)
        mask=proof['split'](art('cassette'))
        holes=proof['ndimage'].binary_fill_holes(mask)^mask
        self.assertEqual(np.where(holes)[1].tolist(),[4,5,10,11]*2)
        self.assertTrue(np.all(proof['split'](art('press'))[2:5,7:9]))

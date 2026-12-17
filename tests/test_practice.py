import contextlib
import io
import json
from pathlib import Path
import runpy
import tempfile
import unittest

import numpy as np
from PIL import Image, ImageColor

ROOT = Path(__file__).resolve().parents[1]
practice = runpy.run_path(str(ROOT/'tools/practice.py'))
review = practice['review']
proof = practice['proof']
collection = runpy.run_path(str(ROOT/'tools/collection.py'))


class PracticeTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.folder = Path(work.name)

    def cli(self, *args):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            practice['main'](list(map(str,args)))
        return output.getvalue()

    def submit(self, stem, image):
        pixels = np.asarray(image).tolist()
        rgb = sorted({tuple(c[:3]) for row in pixels for c in row if c[3]})
        names = {color: chr(ord('A') + i) for i,color in enumerate(rgb)}
        palette = [letter+' = #%02X%02X%02X'%color for color,letter in names.items()]
        rows = [''.join(names[tuple(p[:3])] if p[3] else '.' for p in row) for row in pixels]
        (self.folder/(stem+'.txt')).write_text('\n'.join([*palette,'---',*rows]),encoding='utf8')
        image.save(self.folder/(stem+'.png'))

    def test_questions_and_rubrics_are_separate_and_use_the_same_cards(self):
        paper = self.cli()
        rubric = self.cli('--rubric')
        cat = json.loads(collection['INDEX'].read_bytes())
        for code,task in practice['BANK'].items():
            self.assertIn(task['prompt'],paper)
            found = collection['suggest'](cat,task['prompt'],all_matches=True)
            names = [r['名称'] for r in found.get('题材提示',[])]
            rows = practice['rubric'](code)
            self.assertEqual(len(task['items']),len(rows))
            for item,row in zip(task['items'],rows):
                with self.subTest(code=code, name=item['name']):
                    self.assertIn(Path(row['draft']).stem,paper)
                    self.assertNotIn(item['look'],paper)
                    self.assertIn(item['look'],rubric)
                    self.assertEqual(len(set(row['keep'])),len(row['keep']))
                    card = item.get('card',item['name'])
                    if card:
                        self.assertIn(card,names)
                        self.assertEqual(row['keep'][:-1],review['subject_card'](card)['keep'])
        self.assertNotIn('06-1',self.cli('07'))
        self.assertIn('finish_glow.txt',self.cli('07'))

    def test_button_holes_must_be_open_and_separate(self):
        image = Image.new('RGBA',(16,16))
        image.paste('ivory',(2,2,14,14))
        image.paste((0,0,0,0),(5,7,7,9))
        image.paste((0,0,0,0),(9,7,11,9))
        self.submit('01-1',image)
        self.assertIn('01-1',practice['check']('01',self.folder))
        for box,color in [((7,7,9,9),(0,0,0,0)),((5,7,7,9),'black'),((5,0,7,7),(0,0,0,0))]:
            other = image.copy()
            other.paste(color,box)
            self.submit('01-1',other)
            with self.assertRaisesRegex(ValueError,'透孔'):
                practice['check']('01',self.folder)

    def test_button_polish_keeps_both_holes_and_removes_spots(self):
        old=proof['load'](ROOT/'examples/polish/button_spots.txt')
        clean=proof['load'](ROOT/'examples/polish/shell_button.txt')
        self.submit('01-1',old)
        with self.assertRaisesRegex(ValueError,'退稿'):
            practice['check']('01',self.folder)
        np.testing.assert_array_equal(proof['split'](old),proof['split'](clean))
        self.submit('01-1',clean)
        self.assertEqual(practice['check']('01',self.folder)['01-1']['可见格'],140)
        under=[(x,9) for x in (5,6,9,10)]
        self.assertTrue(all(clean.getpixel(pt)==clean.getpixel((7,9)) for pt in under))
        self.assertTrue(all(old.convert('L').getpixel(pt)>clean.convert('L').getpixel(pt) for pt in under))
        matte=proof['load'](ROOT/'examples/polish/button_matte.txt')
        self.submit('01-1',matte)
        with self.assertRaisesRegex(ValueError,'退稿'):
            practice['check']('01',self.folder)
        # Only these study sprites share an identical shape and palette target.
        def contrast(im):
            gray=np.asarray(im.convert('L'),dtype=int)
            return gray.max()-gray[9,7]
        self.assertGreater(contrast(clean),contrast(matte))
        gray=np.asarray(clean.convert('L'))
        shine=gray==gray.max()
        self.assertGreater(shine.sum(),1)
        self.assertFalse(shine[6:].any())
        self.assertFalse(shine[:,9:].any())
        self.assertEqual(practice['ndimage'].label(shine,np.ones((3,3)))[1],1)

    def test_button_peak_profile_and_misaligned_hole(self):
        profile=review['critique']['highlight_profile']
        for name,groups,spots,contrast in [('button_spots',3,4,0),('button_matte',1,0,15),('shell_button',1,0,41)]:
            im=proof['load'](ROOT/f'examples/polish/{name}.txt')
            stats=profile(im,proof['split'](im))
            self.assertEqual(stats['peak_groups'],groups)
            self.assertEqual(len(stats['peak_under_holes_xy']),spots)
            self.assertEqual(stats['peak_gap'],contrast)
        self.submit('01-1',im)
        passed=practice['check']('01',self.folder)['01-1']
        self.assertEqual(passed['亮部观察'],stats)
        self.assertEqual(passed['共轴']['side_counts'],[70,70])
        im.putpixel((5,7),(200,160,120,255))
        self.submit('01-1',im)
        with self.assertRaisesRegex(ValueError,'共轴.*1 格'):
            practice['check']('01',self.folder)
        solid=Image.new('RGBA',(16,16),'ivory')
        self.assertIsNone(profile(solid,proof['split'](solid))['peak_gap'])

    def test_triplet_rejects_translated_outline_and_wrong_palette(self):
        def square(i,x,n,color):
            image = Image.new('RGBA',(16,16))
            image.paste(ImageColor.getrgb(color),(x,4,x+n,9))
            self.submit('03-'+str(i),image)
        a,b,c,_ = practice['BANK']['03']['palette']
        square(1,1,6,a)
        square(2,4,6,b)
        square(3,1,8,c)
        with self.assertRaisesRegex(ValueError,'剪影'):
            practice['check']('03',self.folder)
        square(2,4,7,'#83F4AA')
        with self.assertRaisesRegex(ValueError,'色表'):
            practice['check']('03',self.folder)
        square(2,4,7,b)
        self.assertEqual(len(practice['check']('03',self.folder)),3)

    def test_front_stamp_rejects_half_pixel_drift_and_shifted_holes(self):
        old = proof['load'](ROOT/'examples/form/stamp_offset.txt')
        self.submit('04-1',old)
        with self.assertRaisesRegex(ValueError, r'04-1.*共轴.*7\.5.*7 格.*8.*7\.0'):
            practice['check']('04',self.folder)
        # A valid integer axis may be off the canvas center. Highlights are free.
        stamp = Image.new('RGBA',(16,16))
        stamp.paste('navy',(5,1,10,6))
        stamp.paste('blue',(6,6,9,10))
        stamp.paste('navy',(2,10,13,14))
        stamp.putpixel((5,2),(245,250,250,255))
        self.submit('04-1',stamp)
        self.submit('04-2',proof['load'](ROOT/'examples/garden/bud.txt'))
        self.submit('04-3',old)
        self.assertEqual(practice['check']('04',self.folder)['04-1']['共轴']['axis_x'],7)
        stamp.putpixel((6,4),(0,0,0,0))
        self.submit('04-1',stamp)
        with self.assertRaisesRegex(ValueError,'共轴.*1 格'):
            practice['check']('04',self.folder)

    def test_reworked_practice_examples(self):
        stamp = proof['load'](ROOT/'examples/form/stamp_centered.txt')
        mask = proof['split'](stamp)
        axis = review['preflight'](stamp,review['subject_card']('印章'),True)
        self.assertEqual(axis['axis_x'],7.5)
        self.assertEqual(axis['unpaired_xy'],[])
        self.assertTrue(np.array_equal(mask, mask[:,::-1]))
        for y in (8,13):
            band = np.flatnonzero(np.asarray(stamp)[y,:,0] > 200)
            self.assertEqual(band[0]+band[-1],15)
        pin = proof['load'](ROOT/'examples/fusion/rain_pin_study.txt')
        half = proof['load'](ROOT/'examples/form/clasp_half.txt')
        clasp = proof['source'](proof['mirror_half'](half,7.5,'left'))
        np.testing.assert_array_equal(proof['split'](pin)[:6],proof['split'](clasp)[:6])
        self.assertEqual(proof['require_symmetry'](proof['split'](pin),7.5)['unpaired_xy'],[])
        self.submit('09-1',pin)
        with self.assertRaisesRegex(ValueError,'退稿'):
            practice['check']('09',self.folder)
        folder=ROOT/'examples/fusion'
        base,weather,joined=[proof['load'](folder/f'rain_brooch{suffix}.txt') for suffix in ('_base','_weather','')]
        self.assertEqual(Image.alpha_composite(base,weather).tobytes(),joined.tobytes())
        exposed=proof['split'](base) & ~proof['split'](weather)
        for layer in [proof['split'](base),proof['split'](weather),exposed,proof['split'](joined)]:
            self.assertEqual(proof['require_symmetry'](layer,7.5)['unpaired_xy'],[])
        self.assertTrue(exposed[13,4:12].all())
        self.assertFalse(proof['split'](joined)[12,4:12].any())
        self.submit('09-1',joined)
        self.assertIn('09-1',practice['check']('09',self.folder))
        self.assertTrue(practice['rubric']('09')[0]['combined'])

    def test_known_rejected_pin_and_palette_swaps_do_not_return(self):
        old = proof['load'](ROOT/'examples/fusion/rain_pin_rejected.txt')
        for im in (old,old.transpose(Image.Transpose.FLIP_LEFT_RIGHT)):
            self.submit('09-1',im)
            with self.assertRaisesRegex(ValueError,'退稿'):
                practice['check']('09',self.folder)
        recolored = old.copy()
        for y in range(16):
            for x in range(16):
                r,g,b,a = old.getpixel((x,y))
                recolored.putpixel((x,y),(b,r,g,a))
        self.submit('09-1',recolored)
        with self.assertRaisesRegex(ValueError,'退稿'):
            practice['check']('09',self.folder)

    def test_ambiguous_combination_and_generic_guess_are_not_accepted(self):
        self.submit('09-1',proof['load'](ROOT/'examples/garden/bud.txt'))
        dest=self.folder/'round'
        self.cli('09','--check',self.folder,'--blind',dest)
        self.assertNotIn('雨滴胸针',(dest/'answers.json').read_text(encoding='utf8'))
        first={'guess':'胸针','cue':'横扣','second':'未知','alternative':'小包','clear':True}
        (dest/'answers.json').write_text(json.dumps({'A':first}),encoding='utf8')
        review['reveal'](dest)
        rows=review['load'](dest/'review.json')
        for k,mark in rows['A']['features'].items():mark.update(visible=True,evidence='画面 '+k)
        (dest/'review.json').write_text(json.dumps(rows),encoding='utf8')
        self.assertEqual(review['check'](dest)['A']['issues'],['首读误认','原大仍有歧义'])

    def test_source_png_and_transparency(self):
        image = proof['load'](ROOT/'examples/garden/bud.txt')
        self.submit('09-1',image)
        path = self.folder/'09-1.png'
        image.putpixel((0,0),(11,22,33,0))
        image.save(path)
        practice['check']('09',self.folder)
        for alpha,why in [(1,'半透明'),(255,'点阵与 PNG')]:
            image.putpixel((0,0),(11,22,33,alpha))
            image.save(path)
            with self.assertRaisesRegex(ValueError,why):
                practice['check']('09',self.folder)
        self.submit('09-1',Image.new('RGBA',(16,16),'navy'))
        with self.assertRaisesRegex(ValueError,'透明背景'):
            practice['check']('09',self.folder)
        Image.new('RGBA',(32,32)).save(path)
        with self.assertRaisesRegex(ValueError,'16×16'):
            practice['check']('09',self.folder)

    def test_coastal_submissions_are_native_and_checkable(self):
        for code,names in [('10',['round_specs','dive_mask']),('11',['icing_ring','lifebuoy']),
                           ('12',['juice_jug']),('13',['beacon_dark','beacon_lit'])]:
            for i,name in enumerate(names,1):
                self.submit(f'{code}-{i}',proof['load'](ROOT/f'examples/form/{name}.txt'))
            rows=practice['check'](code,self.folder)
            self.assertEqual(len(rows),len(names))
            if code=='11':
                self.assertEqual(rows['11-2']['孔位']['count'],3)
                self.assertGreater(rows['11-2']['孔位']['openings'][0]['area'],rows['11-1']['孔位']['openings'][0]['area'])
            if code=='13':self.assertGreater(rows['13-2']['亮芯最小增量'],0)
            self.assertNotIn('孔位',self.cli(code))

    def test_aperture_rejects_equal_area_misalignment_and_broken_bridge(self):
        check=proof['check_aperture']
        body=np.zeros((16,16),bool);body[4:12,1:13]=True
        body[6:9,3:6]=False;body[6:9,8:11]=False
        self.assertEqual(check(body,'pair')['body_center'],[6.5,7.5])
        shifted=body.copy();shifted[6,8:11]=True;shifted[9,8:11]=False
        with self.assertRaisesRegex(ValueError,'双孔'):check(shifted,'pair')
        skew=body.copy();skew[6,3]=True;skew[8,10]=True
        with self.assertRaisesRegex(ValueError,'双孔'):check(skew,'pair')
        broken=proof['split'](proof['load'](ROOT/'examples/form/round_specs.txt'))
        broken[:,7]=False
        with self.assertRaisesRegex(ValueError,'断开'):check(broken,'pair')
        with self.assertRaisesRegex(ValueError,'2×2'):
            narrow=body.copy();narrow[6:8,:]=body[5,:];check(narrow,'pair')

    def test_center_uses_local_bounds_and_rim_sees_the_canvas_edge(self):
        check=proof['check_aperture']
        m=np.zeros((16,16),bool);m[0:10,2:12]=True;m[2:8,4:10]=False
        result=check(m,'center',2)['openings'][0]
        self.assertEqual((result['center'],result['rim']),([6.5,4.5],2))
        with self.assertRaisesRegex(ValueError,'最薄'):check(m,'center',3)
        shifted=m.copy();shifted[2,4:10]=True;shifted[8,4:10]=False
        with self.assertRaisesRegex(ValueError,'偏心'):check(shifted,'center')
        m[2,4]=True
        with self.assertRaisesRegex(ValueError,'台阶'):check(m,'center')
        jug=proof['split'](proof['load'](ROOT/'examples/form/juice_jug.txt'))
        self.assertEqual(check(jug,'right')['count'],1)
        with self.assertRaisesRegex(ValueError,'right'):check(jug[:,::-1],'right')
        self.assertEqual(check(jug[:,::-1],'left')['count'],1)

    def test_declared_edge_floor_and_proof_flags(self):
        src=ROOT/'examples/form/juice_jug.txt';edges=ROOT/'examples/form/juice_edges.txt'
        image=proof['load'](src);plan=proof['load'](edges);mask=proof['split'](image)
        for stem in ('juice_values','juice_jug'):
            candidate=proof['load'](ROOT/f'examples/form/{stem}.txt')
            self.assertGreaterEqual(proof['check_edges'](candidate,mask,plan,24)['min_gap'],24)
        image.putpixel((5,8),(181,181,181,255));image.putpixel((5,9),(180,180,180,255))
        self.assertEqual(proof['check_edges'](image,mask,plan)['min_gap'],1)
        with self.assertRaisesRegex(ValueError,'灰度差'):proof['check_edges'](image,mask,plan,24)
        args=[str(src),'--out',str(self.folder)]
        for option in (['--rim','2'],['--min-gap','24'],['--aperture','left'],['--aperture','right','--rim','0']):
            with self.assertRaises(ValueError):proof['main'](args+option)
        self.assertFalse(list(self.folder.iterdir()))
        with contextlib.redirect_stdout(io.StringIO()) as data:
            proof['main'](args+['--aperture','right','--keep-edges',str(edges),'--min-gap','24'])
        self.assertEqual(json.loads(data.getvalue())['aperture']['count'],1)

    def test_body_mask_must_not_hide_a_filled_hole(self):
        body=ROOT/'examples/form/round_specs.txt'
        closed=proof['load'](body);closed.putpixel((3,7),(10,20,30,255))
        src=self.folder/'closed.png';closed.save(src)
        with self.assertRaisesRegex(ValueError,'遮住'):
            proof['main']([str(src),'--body',str(body),'--aperture','pair','--out',str(self.folder/'out')])
        self.assertFalse((self.folder/'out').exists())

    def test_card_preflight_and_override_for_a_different_view(self):
        wrong=proof['load'](ROOT/'examples/form/juice_jug.txt').transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        wrong.save(self.folder/'anonymous.png')
        entry={'name':'凉水壶','draft':'anonymous.png'}
        with self.assertRaisesRegex(ValueError,'right'):
            review['start_entries']([entry],self.folder,self.folder/'wrong')
        self.assertFalse((self.folder/'wrong').exists())
        entry.update(aperture='left',rim=1)
        review['start_entries']([entry],self.folder,self.folder/'left')
        item=review['load'](self.folder/'left/key.json')['A']
        self.assertEqual((item['aperture'],item['rim']),('left',1))

    def test_near_shapes_and_specialized_lookup(self):
        atlas=runpy.run_path(str(ROOT/'tools/atlas.py'))
        entries=atlas['workflow'](['圆框眼镜','玻璃冷水壶','灯塔','甜甜圈','手表','泳镜'])['逐件']
        for entry,neighbor in zip(entries,['潜水面镜','量壶','烟囱','救生圈','闹钟','圆框眼镜']):
            self.assertIn(neighbor,entry['近形候选'])
        self.assertIn('pair',entries[0]['结构复检'])
        self.assertIn('right',entries[1]['结构复检'])
        self.assertIn('--dial wrist',entries[4]['结构复检'])
        self.assertNotIn('结构复检',entries[-1])
        for term in ('round glasses','潜水镜','街机','观剧镜','蛙鞋','单片眼镜'):
            self.assertIsNotNone(review['subject_card'](term))

    def test_ring_holes_compared_as_a_set(self):
        donut=proof['load'](ROOT/'examples/form/icing_ring.txt')
        self.submit('11-1',donut)
        # Same number of holes as the buoy, but the two small ones lie above and below.
        wrong=proof['load'](ROOT/'examples/form/lifebuoy.txt').transpose(Image.Transpose.ROTATE_90)
        self.submit('11-2',wrong)
        with self.assertRaisesRegex(ValueError,'绳隙'):practice['check']('11',self.folder)
        wrong=proof['load'](ROOT/'examples/form/lifebuoy.txt')
        wrong.paste('red',(5,5,11,11));wrong.paste((0,0,0,0),(7,7,9,9))
        self.submit('11-2',wrong)
        with self.assertRaisesRegex(ValueError,'主孔'):practice['check']('11',self.folder)

    def test_tower_rejects_brightening_the_wrong_part(self):
        dark=proof['load'](ROOT/'examples/form/beacon_dark.txt');self.submit('13-1',dark)
        off=dark.copy();off.putpixel((6,4),(255,255,255,255));self.submit('13-2',off)
        with self.assertRaisesRegex(ValueError,'灯芯'):practice['check']('13',self.folder)
        outside=proof['load'](ROOT/'examples/form/beacon_lit.txt');outside.putpixel((8,11),(255,255,255,255))
        self.submit('13-2',outside)
        with self.assertRaisesRegex(ValueError,'超出'):practice['check']('13',self.folder)

    def test_masks_are_disjoint_and_inside_the_sample(self):
        shape, wear, glow = [proof['split'](proof['load'](ROOT/f'examples/materials/finish_{key}.txt'))
                             for key in ('shape','wear','glow')]
        self.assertEqual([int(m.sum())for m in (shape,wear,glow)],[152,10,17])
        self.assertFalse(np.any((wear|glow) & ~shape))
        self.assertFalse(np.any(wear & glow))

    def test_wear_locks_outline_and_reports_outside_pixels(self):
        panel = proof['load'](ROOT/'examples/materials/finish_shape.txt')
        self.submit('06-1',panel)
        self.submit('06-2',panel)
        with self.assertRaisesRegex(ValueError,'画面'):
            practice['check']('06',self.folder)
        panel.putpixel((13,11),(234,167,63,255))
        self.submit('06-2',panel)
        self.assertEqual(practice['check']('06',self.folder)['06-2']['改动格'],1)
        panel.putpixel((8,8),(188,193,200,255))
        self.submit('06-2',panel)
        with self.assertRaisesRegex(ValueError,r'超出.*8, 8'):
            self.cli('06','--check',self.folder,'--blind',self.folder/'blind')
        self.assertFalse((self.folder/'blind').exists())
        panel.putpixel((3,4),(222,222,222,255))
        self.submit('06-1',panel)
        with self.assertRaisesRegex(ValueError,r'锁形.*3, 4'):
            practice['check']('06',self.folder)

    def test_glow_direction_and_duplicate_state(self):
        a = proof['load'](ROOT/'examples/materials/finish_shape.txt')
        b = a.copy()
        b.paste('#9BF1EB',(6,8,11,9))
        self.submit('07-1',a)
        self.submit('07-2',b)
        self.assertEqual(practice['check']('07',self.folder)['07-2']['改动格'],5)
        self.submit('07-1',b)
        self.submit('07-2',a)
        with self.assertRaisesRegex(ValueError,'平均灰度'):
            practice['check']('07',self.folder)

    def test_growth_uses_supplied_base_and_blind_flow(self):
        for i,stem in enumerate(('bud','bloom'),1):
            self.submit(f'05-{i}',proof['load'](ROOT/f'examples/garden/{stem}.txt'))
        results=json.loads(self.cli('05','--check',self.folder))['格式与题设检查']
        self.assertEqual([r['改动格'] for r in results.values()],[18,27])
        dest = self.folder/'review'
        status = self.cli('05','--check',self.folder,'--blind',dest)
        self.assertNotIn('花苞',status)
        self.assertNotIn('盛开',(dest/'answers.json').read_text(encoding='utf8'))
        self.assertFalse((dest/'review.json').exists())
        with self.assertRaisesRegex(ValueError,'第一眼'):
            review['reveal'](dest)
        key = review['load'](dest/'key.json')
        self.assertEqual({row['name'] for row in key.values()},{'花苞','盛开'})
        with self.assertRaises(FileExistsError):
            self.cli('05','--check',self.folder,'--blind',dest)
        self.submit('05-1',proof['load'](ROOT/'examples/garden/sprout.txt'))
        with self.assertRaisesRegex(ValueError,'底稿'):
            practice['check']('05',self.folder)

    def test_unsafe_combinations_do_not_open_a_round(self):
        with contextlib.redirect_stderr(io.StringIO()):
            for args in [('00',),('--check',self.folder),('07','--blind',self.folder),
                         ('06','--check',self.folder,'--rubric')]:
                with self.assertRaises(SystemExit):
                    self.cli(*args)


if __name__ == '__main__':
    unittest.main()

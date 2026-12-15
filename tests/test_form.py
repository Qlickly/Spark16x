"""Geometry fixtures independent of any specific artist's idea of good art."""
from pathlib import Path
import contextlib
import io
import json
import runpy
import tempfile
import unittest

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
proof = runpy.run_path(str(ROOT / 'tools' / 'proof.py'))


class FormTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.folder = Path(work.name)

    def review(self, arr, *args):
        path = self.folder/'sprite.png'
        Image.fromarray(arr).save(path)
        with contextlib.redirect_stdout(io.StringIO()) as log:
            proof['main']([str(path),'--out',str(self.folder/'out'),'--form',*map(str,args)])
        with Image.open(self.folder/'out/sprite.png') as saved:
            self.assertTrue(np.array_equal(arr,np.asarray(saved)))
        with Image.open(self.folder/'out/sprite_form.png') as sheet:
            self.assertGreater(sheet.width,256)
        return json.loads(log.getvalue())['form']

    def test_symmetric_block_has_body_and_unbroken_sides(self):
        arr=np.zeros((16,16,4),np.uint8)
        arr[4:12,3:13]=[63,101,120,255]
        form=self.review(arr,'--axis',7.5,4,7.5,11)
        self.assertEqual(form['whole']['center'],[7.5,7.5])
        self.assertEqual(form['whole']['solid_core'],48)
        self.assertEqual(form['whole']['widest_solid_run'],8)
        self.assertEqual(form['whole']['widths'],[0]*4+[10]*8+[0]*4)
        self.assertEqual(form['whole']['contrast_centers']['dark'],[7.5,7.5])
        for cut in form['sections']:
            self.assertEqual(cut['sides'],[5,5])
            self.assertEqual(cut['gap'],0)

    def test_negative_space_changes_bulk_without_changing_symmetry(self):
        arr=np.zeros((16,16,4),np.uint8)
        arr[2:14,2:14]=[70,110,156,255]
        arr[8:14,6:10]=0
        form=self.review(arr,'--spine',7.5,2,7.5,13)
        self.assertEqual(form['whole']['widest_solid_run'],6)
        self.assertEqual(form['whole']['widths'][10],12)
        self.assertEqual(form['whole']['row_ink'][10],8)
        self.assertEqual(form['sections'][-1]['gap'],4)
        self.assertEqual(form['sections'][-1]['sides'],[6,6])

    def test_equal_silhouette_can_lean_in_opposite_directions(self):
        arr=np.zeros((16,16,4),np.uint8)
        arr[4:12,4:8]=[255,255,255,255]
        arr[4:12,8:12]=[15,15,15,255]
        form=self.review(arr)['whole']
        self.assertEqual(form['center'],[7.5,7.5])
        self.assertLess(form['contrast_centers']['dark'][0],6)
        self.assertGreater(form['contrast_centers']['light'][0],9)

    def test_diagonal_cross_sections_and_reverse(self):
        x,y=np.meshgrid(np.arange(16),np.arange(16))
        mask=abs(y-x)<=1
        spine=proof['form_tools']['sections']
        a=spine(mask,(2,2,13,13)); b=spine(mask,(13,13,2,2))
        for left,right in zip(a,reversed(b)):
            self.assertAlmostEqual(left['sides'][0],left['sides'][1],places=2)
            self.assertEqual(left['sides'],right['sides'][::-1])
        mask[5:12,6:13] |= ((x-y)==2)[5:12,6:13]
        skew=spine(mask,(2,2,13,13))
        self.assertTrue(any(l!=r for l,r in (v['sides'] for v in skew)))

    def test_restricted_body_and_empty_sections(self):
        arr=np.zeros((16,16,4),np.uint8)
        arr[5:11,4:12]=[170,73,26,255]
        arr[0:3,13:16]=[255,255,255,255]
        form=self.review(arr,'--rows',5,10,'--spine',7.5,0,7.5,15)
        self.assertEqual(form['body']['center'],[7.5,7.5])
        self.assertNotEqual(form['body']['center'],form['whole']['center'])
        self.assertIsNone(form['sections'][0]['sides'])
        self.assertEqual(form['sections'][2]['sides'],[4,4])

    def test_synchronous_bend_needs_straightness_check(self):
        mask=np.zeros((16,16),bool)
        for x in range(2,14):
            y=4+int(6<=x<=9)*2
            mask[y:y+5,x]=True
        self.assertEqual(proof['rails'](mask,(2,13,0,4))['check_columns'],[])
        line=proof['form_tools']['rail_chords'](mask,(2,13,0,4))
        self.assertEqual(line['upper']['max_distance'],2)
        self.assertEqual(line['lower']['max_distance'],2)
        self.assertEqual(line['upper']['peak_xy'][0],[6,6])

    def test_bad_spines(self):
        for axis in [(0,0,0,0),(0,2,float('nan'),3),(-1,0,15,1)]:
            with self.assertRaises(ValueError):
                proof['form_tools']['sections'](np.ones((16,16),bool),axis)

    def test_background_matched_ink(self):
        arr=np.zeros((16,16,4),np.uint8)
        arr[3:12,3:12]=[20,23,34,255]
        whole=self.review(arr)['whole']
        self.assertIsNone(whole['contrast_centers']['dark'])
        self.assertEqual(whole['contrast_centers']['light'],[7,7])

    def test_compare_distinguishes_color_position_and_real_change(self):
        compare=runpy.run_path(str(ROOT/'tools'/'compare.py'))['compare']
        paths=[]
        for i, (x,w,color) in enumerate([(2,5,'red'),(2,5,'blue'),(3,5,'blue'),(2,4,'blue')]):
            image=Image.new('RGBA',(16,16))
            image.paste(color,(x,2,x+w,6))
            path=self.folder/f'v{i}.png'
            image.save(path)
            paths.append(path)
        out=self.folder/'compare.png'
        rows=compare(paths,out)
        self.assertEqual([r['same_shape_as'] for r in rows],[None,'A','A',None])
        self.assertEqual([r['shape_delta_vs_a'] for r in rows],[0,0,8,4])
        with self.assertRaises(FileExistsError):compare(paths,out)
        with self.assertRaises(ValueError):compare(paths[:1],self.folder/'one.png')

    def test_compare_distinguishes_detached_and_diagonal_parts(self):
        compare=runpy.run_path(str(ROOT/'tools'/'compare.py'))['compare']
        paths=[]
        for i,point in enumerate(((9,9),(7,7),(6,7))):
            im=Image.new('RGBA',(16,16))
            im.paste('white',(2,2,7,7))
            im.putpixel((4,4),(0,0,0,0))
            im.putpixel(point,(255,255,255,255))
            src=self.folder/f'part{i}.png'
            im.save(src);paths.append(src)
        rows=compare(paths,self.folder/'parts.png')
        self.assertEqual([r['groups4'] for r in rows],[2,2,1])
        self.assertEqual([r['islands8'] for r in rows],[[24,1],[25],[25]])
        self.assertTrue(all(r['enclosed_clear_xy']==[[4,4]] for r in rows))

    def test_bundled_lessons(self):
        examples=ROOT/'examples'/'form'
        def load(stem):return proof['load'](examples/(stem+'.txt'))
        masks=[proof['split'](load(stem)) for stem in ('helm_open','helm_values','dawn_helm')]
        self.assertTrue(all(np.array_equal(mask,masks[0]) for mask in masks))
        self.assertEqual(int(masks[0].sum()),102)
        self.assertEqual(proof['form_tools']['weight_study'](load('dawn_helm'),masks[0])['widest_solid_run'],2)
        canopy=proof['split'](load('canopy_mask'))
        self.assertFalse(np.any(canopy & ~proof['split'](load('hanna_umbrella'))))
        self.assertEqual(proof['mirror'](canopy,(13,2,7,8))['unpaired_xy'],[])
        cover=proof['split'](load('cover_mask'))
        self.assertFalse(np.any(cover & ~proof['split'](load('tide_tome'))))
        self.assertEqual(proof['rails'](cover,(1,10,4,6))['offset_errors'],[0]*10)

    def test_whale_handle_and_spout(self):
        ex=ROOT/'examples/form'
        def image(stem):return proof['load'](ex/(stem+'.txt'))
        mask=proof['split'](image('whale_handle'))
        for stem in ('whale_glaze_values','whale_glaze'):
            img=image(stem)
            self.assertTrue(np.array_equal(proof['split'](img),mask))
            metrics=proof['diagnostics'](img,mask)
            self.assertEqual(metrics['groups4'],1)
            self.assertEqual(metrics['enclosed_clear_xy'],[[13,6],[12,7],[13,7],[12,8],[13,8]])
        low=image('whale_low')
        self.assertEqual(len(proof['diagnostics'](low,proof['split'](low))['enclosed_clear_xy']),1)
        self.assertGreater(mask.sum(),proof['split'](low).sum())

    def test_gramophone_negative_space_and_lock(self):
        ex=ROOT/'examples/form'
        def mask(stem):return proof['split'](proof['load'](ex/(stem+'.txt')))
        a,b,c=[mask('gramophone_'+s) for s in 'abc']
        self.assertTrue(a[8,7] and not b[8,7] and not c[8,7])
        self.assertFalse(c[8,3:11].any())
        self.assertTrue(c[4,11])
        self.assertTrue(np.array_equal(c,mask('gramophone_values')))
        self.assertTrue(np.array_equal(c,mask('brass_gramophone')))
        self.assertTrue(np.array_equal(c,mask('gramophone_flat')))
        img=proof['load'](ex/'brass_gramophone.txt')
        flat=proof['load'](ex/'gramophone_flat.txt')
        self.assertNotEqual(img.getpixel((4,4)),flat.getpixel((4,4)))
        img.putpixel((11,4),(0,0,0,0))
        wrong=self.folder/'missing.png'
        img.save(wrong)
        with self.assertRaisesRegex(ValueError,r'\[11, 4\]'):
            proof['main']([str(wrong),'--lock',str(ex/'gramophone_c.txt'),'--out',str(self.folder/'bad')])

    def test_form_rgb_preview_separates_only_diagnostic_background(self):
        art=np.zeros((16,16,4),dtype=np.uint8)
        art[2:6,2:6]=[255,255,255,255]
        source=self.folder/'in.png'
        Image.fromarray(art).save(source)
        with contextlib.redirect_stdout(io.StringIO()):
            proof['main']([str(source),'--form','--bg','2B211B','--out',str(self.folder/'result')])
        with Image.open(self.folder/'result/in.png') as final:
            self.assertEqual(final.getpixel((0,0)),(43,33,27))
        with Image.open(self.folder/'result/in_form.png') as diagnostic:
            self.assertEqual(diagnostic.getpixel((15,275)),(239,230,218))
            self.assertEqual(diagnostic.getpixel((155,275)),(20,23,34))

    def test_transfer_exercise_and_nearest_preview(self):
        ex=ROOT/'examples/form'
        options=['--form','--axis','7','0','7','9','--rows','0','9','--lock',ex/'chime_flared.txt']
        for stem in ('chime_values','celadon_chime'):
            with contextlib.redirect_stdout(io.StringIO()) as log:
                proof['main'](list(map(str,[ex/(stem+'.txt'),'--out',self.folder,'--preview',4,*options])))
            result=json.loads(log.getvalue())
            self.assertEqual(result['axis']['unpaired_xy'],[])
            self.assertEqual(result['visible'],93)
            self.assertEqual(result['form']['body']['occupied'],75)
            with Image.open(self.folder/(stem+'.png')) as original,Image.open(self.folder/(stem+'_preview.png')) as expanded:
                self.assertTrue(np.array_equal(np.asarray(expanded),np.asarray(original).repeat(4,0).repeat(4,1)))

    def test_default_is_self_contained(self):
        from unittest.mock import patch
        path=ROOT/'examples'/'star_dial.txt'
        with patch('runpy.run_path',side_effect=AssertionError('External parser called')):
            self.assertEqual(proof['load'](path).size,(16,16))
        args=[str(path),'--out',str(self.folder),'--form']
        with self.assertRaisesRegex(ValueError,'倍率'):
            proof['main'](args+['--preview','0'])
        with self.assertRaisesRegex(ValueError,'平铺'):
            proof['main'](args+['--kind','tile'])

    def test_no_extra_sheet_without_request(self):
        p=ROOT/'examples'/'dawn_helm.txt'
        with contextlib.redirect_stdout(io.StringIO()) as log:
            proof['main']([str(p),'--out',str(self.folder)])
        self.assertNotIn('form',json.loads(log.getvalue()))
        self.assertFalse((self.folder/'dawn_helm_form.png').exists())

if __name__=='__main__':unittest.main()

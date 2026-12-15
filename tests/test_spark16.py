import contextlib
import io
import json
from pathlib import Path
import runpy
import tempfile
import unittest

import numpy as np
from PIL import Image

BASE = Path(__file__).resolve().parents[1]
TOOLS = runpy.run_path(str(BASE/'tools'/'proof.py'))
EX = BASE/'examples'


class SparkTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def render(self, path, *options):
        with contextlib.redirect_stdout(io.StringIO()) as log:
            TOOLS['main']([str(path), '--out', str(self.dir/'out'), *map(str,options)])
        return json.loads(log.getvalue())

    def sprite(self, name, rows):
        path = self.dir/(name+'.txt')
        path.write_text('X = #DB5E24\no = #423249\n---\n'+'\n'.join(rows)+'\n', encoding='utf-8')
        return path

    def test_three_colours_lock_and_native_output(self):
        self.render(EX/'rice_values.txt','--max-colors',3,'--lock',EX/'rice_shape_b.txt')
        result = self.render(EX/'braised_rice.txt','--kind','food','--lock',EX/'rice_shape_b.txt')
        self.assertEqual(result['visible'],115)
        with Image.open(self.dir/'out'/'braised_rice.png') as im:
            self.assertEqual((im.size,im.mode),((16,16),'RGBA'))
            self.assertEqual(im.getpixel((10,3)),(173,203,71,255))
            self.assertEqual(im.getpixel((0,0))[3],0)
            self.assertEqual({v for _,v in im.getchannel('A').getcolors()},{0,255})
        with self.assertRaisesRegex(ValueError,'目标已存在'):
            self.render(EX/'braised_rice.txt')

    def test_restricted_region_and_lock(self):
        def src(name,line):return self.sprite(name,[line.ljust(16,'.')]+['.'*16]*15)
        base=src('base','XXX');area=src('area','.X.X')
        with self.assertRaisesRegex(ValueError,r'超出允许区域.*\[2, 0\]'):
            self.render(src('wrong','Xoo'),'--lock',base,'--edit-only',base,area)
        with self.assertRaisesRegex(ValueError,'剪影改变'):
            self.render(src('shape','X.Xo'),'--edit-only',base,area,'--lock',base)
        self.assertFalse((self.dir/'out').exists())
        data=self.render(src('good','XoX'),'--lock',base,'--edit-only',base,area)['edit_only']
        self.assertEqual(data,{'allowed':2,'changed':1,'changes':{'recolored':[[1,0]],'added':[],'removed':[]}})
        data=self.render(src('shift','X.Xo'),'--edit-only',base,area)['edit_only']
        self.assertEqual(data['changes'],{'added':[[3,0]],'removed':[[1,0]],'recolored':[]})

    def test_restricted_area_and_visibility(self):
        check=TOOLS['check_region']
        base=Image.new('RGBA',(16,16),(0,0,0,0));base.putpixel((0,0),(15,42,50,255))
        area=Image.new('RGBA',(16,16));area.putpixel((1,0),(0,0,0,255))
        draft=base.copy();draft.putpixel((4,4),(22,33,44,0))
        self.assertEqual(check(base,draft,area)['changed'],0)
        draft.putpixel((2,0),(255,255,255,255))
        self.assertEqual(check(base,draft,area,(255,255,255))['changed'],0)
        with self.assertRaisesRegex(ValueError,r'\[2, 0\]'):check(base,draft,area)
        with self.assertRaisesRegex(ValueError,r'\[2, 0\]'):check(draft,base,area)
        for color in [(0,0,0,0),(0,0,0,128),(0,0,0,255)]:
            with self.assertRaises(ValueError):check(base,base,Image.new('RGBA',(16,16),color))

    def test_fixed_glass_and_live_growth(self):
        garden=EX/'garden'
        baseline=garden/'sprout.txt'
        mask=garden/'growth_mask.txt'
        shell=garden/'dome_wide.txt'
        for stem,count in [('sprout',0),('bud',18),('bloom',27)]:
            record=self.render(garden/(stem+'.txt'),'--edit-only',baseline,mask,'--lock',shell)
            self.assertEqual(record['edit_only']['allowed'],38)
            self.assertEqual(record['edit_only']['changed'],count)
            self.assertEqual(record['visible'],148)
        wrong=TOOLS['load'](garden/'bloom.txt')
        wrong.putpixel((7,0),(240,0,0,255))
        wrong.save(self.dir/'changed.png')
        with self.assertRaisesRegex(ValueError,r'\[7, 0\]'):
            self.render(self.dir/'changed.png','--edit-only',baseline,mask,'--lock',shell)
        self.assertFalse((self.dir/'out/changed.png').exists())

    def test_garden_forms_match_the_selected_silhouettes(self):
        for candidates,shape in [('can can_plain can_values','can_lift'),
                                 ('packet packet_paper packet_values','packet_lean'),('dome_values','dome_wide')]:
            for name in candidates.split():
                args=['--max-colors',3] if name.endswith('_values') else []
                record=self.render(EX/'garden'/(name+'.txt'),'--lock',EX/'garden'/(shape+'.txt'),*args)
                self.assertEqual(record['islands8'],[record['visible']])

    def test_bad_grid_and_wrong_shape(self):
        rows=['X'*16]*16
        for i,row in enumerate(['X'*15,'X'*17,'X'*15+'?', 'X'*15+' ']):
            with self.subTest(row=row), self.assertRaises(ValueError):
                self.render(self.sprite(str(i),[row]+rows[1:]))
        with self.assertRaisesRegex(ValueError,'剪影改变'):
            self.render(EX/'braised_rice.txt','--lock',EX/'rice_shape_a.txt')
        with self.assertRaisesRegex(ValueError,'超出'):
            self.render(EX/'braised_rice.txt','--max-colors',3)
        self.assertFalse((self.dir/'out').exists())

    def test_bad_png_and_soft_alpha(self):
        for mode,dims,color in [('RGB',(32,32),'red'),('RGBA',(16,16),(1,2,3,127)),('RGBA',(16,16),(1,2,3,0))]:
            text = self.dir/'bad.png'
            Image.new(mode,dims,color).save(text)
            with self.assertRaises(ValueError): self.render(text)

    def test_rgb_padding_and_round_trip(self):
        rows=['.'*16]*2+['..'+'X'*12+'..']*12+['.'*16]*2
        result=self.render(self.sprite('test',rows),'--bg','2B211B','--max-colors',2)
        self.assertEqual(result['bounds'],[2,2,13,13])
        self.assertEqual(result['export_colors'],2)
        with Image.open(self.dir/'out'/'test.png') as im:
            self.assertEqual(im.mode,'RGB')
            self.assertEqual(im.getpixel((0,0)),(43,33,27))
            self.assertEqual(im.getpixel((9,10)),(219,94,36))

    def test_shape_and_axis(self):
        rows=['.'*16]*3+['..'+'X'*12+'..']*10+['.'*16]*3
        body=self.sprite('body',rows)
        rows[10]='..'+'X'*11+'...'
        result=self.render(self.sprite('outline',rows),'--body',body,'--axis',7.5,0,7.5,15)
        self.assertEqual(result['body_missing_xy'],[[13,10]])
        self.assertEqual(result['axis']['unpaired_xy'],[[2,10]])
        tilt=np.eye(16,dtype=bool)
        tilt[2,6]=True
        self.assertEqual(TOOLS['mirror'](tilt,(0,0,15,15))['unpaired_xy'],[[6,2]])
        with self.assertRaises(ValueError): TOOLS['mirror'](tilt,(1,1,1,1))

    def test_parallel_and_bent_edges(self):
        mask=np.zeros((16,16),dtype=bool)
        for x in range(16): mask[8-x//2:13-x//2,x]=True
        self.assertEqual(TOOLS['rails'](mask,(0,13,2,3))['check_columns'],[])
        mask[9,8]=True
        self.assertEqual(TOOLS['rails'](mask,(0,13,2,3))['check_columns'],[6])

    def test_tile_seam_axes(self):
        rows=['o'+'X'*15]*16
        result=self.render(self.sprite('stripe',rows),'--kind','tile')
        self.assertGreater(result['left_right']['seam'],result['left_right']['interior_median'])
        self.assertEqual(result['top_bottom']['seam'],0)
        with Image.open(self.dir/'out'/'stripe_proof.png') as board:
            for i in range(3):
                for j in range(3):
                    self.assertEqual(board.getpixel((212+64*i,31+64*j)),(66,50,73))

    def test_read_local_reference_group(self):
        from zipfile import ZipFile
        study=runpy.run_path(str(BASE/'tools'/'study.py'))
        config=json.loads((BASE/'references'/'sets.json').read_text(encoding='utf-8'))
        fixture=self.dir/'study.jar'
        image=io.BytesIO()
        Image.new('RGB',(16,16),(33,44,55)).save(image,format='PNG')
        with ZipFile(fixture,'w') as z:
            for entry in config.values():
                for key,items in entry['groups'].items():
                    for name in items.split():
                        folder='block' if key=='block' else 'item'
                        z.writestr(f"assets/{entry['namespace']}/textures/{folder}/{name}.png",image.getvalue())
        for pack in config:
            path=self.dir/(pack+'.png')
            data=study['analyze'](fixture,pack,None,path)
            self.assertTrue(path.is_file())
            for group in data['groups'].values():
                self.assertEqual(len(group['samples']),8)
                self.assertEqual(group['median']['area'],256)
        with self.assertRaises(ValueError):study['analyze'](fixture,'vanilla','unknown')

    def test_cli_example_folder(self):
        for name in ('sesame_mochi','peach_slice','berry_tart'):
            data=self.render(EX/(name+'.txt'),'--kind','food')
            self.assertEqual(data['islands8'],[data['visible']])
            self.assertEqual(data['enclosed_clear_xy'],[])


if __name__=='__main__':unittest.main()

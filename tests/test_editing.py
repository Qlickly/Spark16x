from pathlib import Path
from PIL import Image
import json
import runpy
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
lib=runpy.run_path(str(ROOT/'tools/compare.py'))
compare=lib['compare']


class EditTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder=Path(tmp.name)
        self.inputs=[]
        for i in range(2):
            img=Image.new('RGBA',(16,16),(100*i,0,0,0))
            img.paste('green',(3,3,9,10))
            if i:
                img.putpixel((3,3),(100,80,30,0))
                img.putpixel((2,4),(23,40,90,255))
                img.putpixel((4,4),(100,120,200,255))
            src=self.folder/str(i)/'sample.png'
            src.parent.mkdir()
            img.save(src)
            self.inputs.append(src)
        self.out=self.folder/'sheet.png'

    def test_visible_edits(self):
        rows=compare(self.inputs,self.out,diff=True,max_changes=3)
        self.assertEqual(rows[1]['shape_delta_vs_a'],2)
        self.assertEqual(rows[1]['changed_vs_a'],3)
        self.assertEqual(rows[1]['changes'],dict(added=[[2,4]],removed=[[3,3]],recolored=[[4,4]]))
        self.assertEqual(rows[0]['changed_vs_a'],0)

    def test_materials_keep_shape_but_redraw_light(self):
        examples=ROOT/'examples/materials'
        image=lib['proof']['load']
        mask=lib['proof']['split'](image(examples/'cup_shape.txt'))
        self.assertEqual(int(mask.sum()),138)
        arrangements=set()
        for name in 'celadon jade glass frost walnut woven patina brass basalt amethyst'.split():
            art=image(examples/(name+'.txt'))
            self.assertTrue((lib['proof']['split'](art)==mask).all(),name)
            self.assertEqual(len(lib['proof']['diagnostics'](art,mask)['enclosed_clear_xy']),5)
            # A palette swap alone preserves the first-use ordering of the colour classes.
            mapping={}
            arrangements.add(tuple(mapping.setdefault(art.getpixel((x,y)),len(mapping))
                                   for y in range(16) for x in range(16)))
        self.assertEqual(len(arrangements),10)

    def test_polish_deltas(self):
        source=ROOT/'examples'
        for n,(bad,good) in enumerate([('eye','whale_glaze'),('loop','celadon_chime'),('clasp','wayfarer_bag'),
                                       ('horn','brass_gramophone'),('pages','tide_tome')],1):
            before=source/'polish'/(bad+'.txt')
            after=source/'form'/(good+'.txt')
            rows=compare([before,after],self.folder/(bad+'.png'),max_changes=n)
            self.assertEqual(rows[1]['changed_vs_a'],n)
            self.assertEqual(rows[1]['shape_delta_vs_a'],int(n==2))

    def test_fusion_lessons(self):
        folder=ROOT/'examples/fusion'
        load=lambda stem:lib['proof']['load'](folder/(stem+'.txt'))
        for family,chosen,variants in [('jelly','drift',['jelly_glare','jelly_lamp','jelly_amber']),
                                       ('watch','open',['watch_enamel','butterfly_watch'])]:
            silhouette=load(family+'_'+chosen)
            values=load(family+'_values')
            self.assertEqual(len(values.getcolors()),4)
            for art in [values,*map(load,variants)]:
                self.assertEqual(art.getchannel('A').tobytes(),silhouette.getchannel('A').tobytes())
                mask=lib['proof']['split'](art)
                self.assertEqual(len(lib['proof']['diagnostics'](art,mask)['islands8']),1)
            if family=='watch':self.assertEqual(lib['proof']['mirror'](mask,(7.5,0,7.5,14))['unpaired_xy'],[])

    def test_lineup_same_scale_same_gray_and_unshifted(self):
        inputs=[]
        for j in range(9):
            image=Image.new('RGBA',(16,16),'white')
            image.putpixel((j,4),(110,110,110,255))
            image.putpixel((15,15),(10+20*j,)*3+(255,))
            path=self.folder/f'line{j}.png';image.save(path);inputs.append(path)
        rows=lib['lineup'](inputs,self.out,(255,255,255))
        self.assertEqual(rows[-1]['label'],'I')
        self.assertTrue(all(row['occupied']==2 for row in rows))
        with Image.open(self.out) as sheet:
            for j in range(9):
                left=151+90*j
                self.assertEqual(sheet.getpixel((left-8+j,41)),(110,)*3)
                self.assertEqual(sheet.getpixel((left-32+j*4,298)),(110,)*3)
                self.assertEqual(sheet.getpixel((left+31,426)),(233,223,208))
        for count in (1,10):
            with self.assertRaises(ValueError):lib['lineup']([inputs[0]]*count,self.folder/'bad.png')
        with self.assertRaises(FileExistsError):lib['lineup'](inputs,self.out)

    def test_background_key(self):
        a=Image.new('RGBA',(16,16),'white');a.putpixel((7,6),(22,33,44,255))
        b=a.copy();b.putpixel((6,7),(22,33,44,255))
        self.assertEqual(lib['delta'](a,b,(255,255,255)),dict(added=[[6,7]],removed=[],recolored=[]))

    def test_limit_before_export(self):
        for options in [dict(max_changes=2),dict(max_changes=-1),dict(blind=self.out,diff=True),dict(blind=self.out)]:
            with self.assertRaises(ValueError):compare(self.inputs,self.out,**options)
            self.assertFalse(self.out.exists())

    def test_blind_keeps_mapping_separate(self):
        key=self.folder/'key.json'
        rows=compare(self.inputs,self.out,blind=key)
        self.assertEqual(rows,[{'label':'A'},{'label':'B'}])
        mapping=json.loads(key.read_bytes())
        self.assertCountEqual(mapping.values(),list(map(str,self.inputs)))
        self.assertEqual(set(mapping),{'A','B'})
        with Image.open(self.out) as sheet:
            for i,letter in enumerate('AB'):
                with Image.open(mapping[letter]) as original:
                    # The enlarged COLOR column preserves ink even for single-colour drafts.
                    self.assertEqual(sheet.getpixel((702+4*9,43+175*i+11+4*9)),original.getpixel((4,4))[:3])
        other=self.folder/'other.png'
        with self.assertRaises(FileExistsError):compare(self.inputs,other,blind=key)
        self.assertFalse(other.exists())
        with self.assertRaises(FileExistsError):compare(self.inputs,self.out,blind=self.folder/'unused.json')
        self.assertFalse((self.folder/'unused.json').exists())


if __name__=='__main__':unittest.main()

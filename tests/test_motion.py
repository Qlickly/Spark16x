from hashlib import sha512
from pathlib import Path
from zipfile import ZipFile
import json
import runpy
import tempfile
import unittest
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
loops=ROOT/'examples/loops'
fx=runpy.run_path(str(ROOT/'tools/effects.py'))
anim=runpy.run_path(str(ROOT/'tools/animate.py'))
lib=fx['lib']
data=json.loads(fx['INDEX'].read_bytes())


class EffectTests(unittest.TestCase):
    def test_catalog(self):
        rows=data['entries']
        self.assertEqual(len(rows),689)
        self.assertEqual(len({(r['mod'],r['path']) for r in rows}),len(rows))
        self.assertEqual(len({r['id'] for r in rows}),len(rows))
        self.assertEqual(len({r['digest'] for r in rows}),654)
        self.assertEqual(len(fx['select'](data)),452)
        self.assertEqual(sum(r['legacy'] for r in rows),23)
        self.assertEqual({r['group'] for r in rows},set(data['groups']))
        self.assertEqual({r['mod'] for r in rows},set(data['sources']))
        self.assertEqual(len(data['sources']),29)
        self.assertEqual(len(data['groups']),20)
        for row in rows:
            timeline=row['timeline']
            self.assertEqual(row['steps'],len(timeline))
            self.assertEqual(row['ticks'],sum(t for _,t in timeline))
            self.assertEqual(row['used_frames'],len({i for i,_ in timeline}))
            self.assertTrue(all(0<=i<row['stored'] and t>0 for i,t in timeline))
            self.assertTrue(2<=row['states']<=row['used_frames']<=row['stored'])
            self.assertTrue(2<=row['moves']<=row['steps'])
            self.assertTrue(0<=row['wrap_change']<=row['peak_change']<=row['changed_cells']<=256)
            src=data['sources'][row['mod']]
            self.assertRegex(src['sha512'],r'^[0-9a-f]{128}$')
            self.assertTrue(src['page'].endswith(src['release_id']))

    def test_terms_and_variants(self):
        for q,k in [('气泡','pop'),('旋风','eddy'),('传送带','belt'),('不要闪电，只要烛火','wick'),('魔法阵','overlay'),('水晶扫光','glint')]:
            self.assertEqual({r['group'] for r in fx['select'](data,q)},{k})
        self.assertEqual(len(fx['select'](data,'pop','spectrum')),2)
        self.assertEqual(len(fx['select'](data,'pop','spectrum',True)),3)
        self.assertEqual(fx['select'](data,'f544')[0]['ticks'],5)
        self.assertEqual(fx['select'](data,'F297')[0]['used_frames'],4)
        self.assertEqual(fx['select'](data,'F635')[0]['timeline'][0],[0,12])
        self.assertEqual(fx['select'](data,'F636')[0]['timeline'][0],[7,12])
        self.assertEqual(fx['select'](data,'F544','create'),[])
        self.assertRaises(ValueError,fx['select'],data,None,'missing')

    def test_verified_local_sheet(self):
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td);src=folder/'study.jar';name='assets/demo/textures/particle/example.png'
            raw,meta,frames,steps,_=anim['compile_source'](loops/'burst.json')
            with ZipFile(src,'w') as z:
                z.writestr(name,raw);z.writestr(name+'.mcmeta',meta)
            source={'filename':src.name,'sha512':sha512(src.read_bytes()).hexdigest()}
            row=dict(mod='demo',path=name,digest=lib['motion_hash'](frames,steps,False),id='F000',ticks=32)
            fx['sheet']({'sources':{'demo':source}},[row],folder/'ok.png',folder)
            self.assertTrue((folder/'ok.png').exists())
            self.assertRaises(ValueError,fx['read_art'],dict(row,digest='wrong'),source,folder)
            self.assertRaises(ValueError,fx['read_art'],row,dict(source,sha512='wrong'),folder)


class LoopTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.folder=Path(temp.name);self.path=self.folder/'demo.json'
        self.base=str(loops/'spark.txt')

    def write(self,**options):
        self.path.write_text(json.dumps({'base':self.base,'frames':[[],[[7,7,'.']]],**options}),encoding='utf8')
        return self.path

    def test_examples_roundtrip(self):
        cycles={'crystal_glint':40,'burst':32,'water':24,'flame':16,'greenhouse':50,'relay_pulse':30,'vial_spark':25}
        self.assertEqual(set(cycles),{p.stem for p in loops.glob('*.json')})
        for stem,ticks in cycles.items():
            with self.subTest(stem=stem):
                report=anim['render'](loops/(stem+'.json'),self.folder,2,stem=='water')
                self.assertEqual(report['ticks'],ticks)
                self.assertEqual(report['unused'],[])
                self.assertEqual(report['transitions'][-1],report['wrap_change'])
                strip=self.folder/(stem+'.png');meta=json.loads(strip.with_suffix('.png.mcmeta').read_bytes())
                frames,steps,interp=lib['native_frames'](strip.read_bytes(),meta)
                self.assertEqual(report['timeline'],steps)
                self.assertTrue(report['opaque_or_clear'] and not interp)
                with Image.open(strip.with_suffix('.gif')) as gif:
                    self.assertEqual(gif.info['loop'],0)
                    for i,(idx,t) in enumerate(steps):
                        gif.seek(i);self.assertEqual(gif.info['duration'],t*50)
                        tile=frames[idx].resize((32,32),Image.Resampling.NEAREST)
                        for x in range(0,gif.width,32):
                            for y in range(0,gif.height,32):
                                self.assertEqual(lib['rgba_bytes'](gif.crop((x,y,x+32,y+32))),lib['rgba_bytes'](tile))

    def test_empty_hold_and_order(self):
        p=self.write(frames=[[],[[7,7,'.']],[[0,0,'m']]],animation={'frametime':2,'frames':[1,1,{'index':0,'time':7},1],'interpolate':True})
        r=anim['render'](p,self.folder,1)
        self.assertEqual(r['holds'],[0,3]);self.assertEqual(r['unused'],[2]);self.assertEqual(r['gif_frames'],3)
        self.assertEqual(r['preview'],'authored steps only')
        with Image.open(self.folder/'demo.gif') as im:
            for i,(time,alpha) in enumerate([(200,0),(350,255),(100,0)]):
                im.seek(i);self.assertEqual(im.info['duration'],time)
                self.assertEqual(im.convert('RGBA').getpixel((7,7))[3],alpha)

    def test_independent_patches(self):
        _,_,frames,_,_=anim['compile_source'](self.write(frames=[[[7,7,'.']],[[0,0,'wl']],[]]))
        self.assertIsNone(frames[0].getbbox());self.assertEqual(frames[1].getpixel((7,7)),frames[2].getpixel((7,7)))
        self.assertEqual(frames[2].getpixel((0,0))[3],0)

    def test_reject_malformed(self):
        for frames in [[[]],[[],[[16,2,'w']]],[[],[[2,0,'m'],[2,0,'w']]],[[],[[7,7,'z']]],[[],[]]]:
            self.assertRaises(ValueError,anim['compile_source'],self.write(frames=frames))
        for a in [{'frames':[True,0]},{'frames':[1,2]},{'frametime':0},{'frames':[{'index':0,'duration':3},1]},{'interpolate':1}]:
            self.assertRaises(ValueError,anim['compile_source'],self.write(animation=a))

    def test_fixed_region_including_unused(self):
        p=self.write(mask=self.base,frames=[[],[[7,7,'.']],[[6,7,'w']]],animation={'frames':[0,1]})
        with self.assertRaisesRegex(ValueError,'超出允许区域'):
            anim['compile_source'](p)
        self.assertEqual(anim['compile_source'](self.write(mask=self.base))[-1]['allowed_cells'],1)

    def test_no_overwrite(self):
        p=self.write();out=self.folder/'out';out.mkdir();reserved=out/'demo.gif';reserved.write_bytes(b'keep')
        self.assertRaises(ValueError,anim['render'],p,out)
        self.assertEqual(list(out.iterdir()),[reserved]);self.assertEqual(reserved.read_bytes(),b'keep')

    def test_semitransparency(self):
        Image.new('RGBA',(16,16),(1,2,3,254)).save(self.folder/'bad.png')
        self.assertRaises(ValueError,anim['compile_source'],self.write(frames=[[],'bad.png']))

    def test_limits(self):
        self.assertRaises(ValueError,anim['render'],self.write(),self.folder,0)
        self.assertRaises(ValueError,anim['render'],self.write(animation={'frametime':14000}),self.folder)
        self.assertFalse((self.folder/'demo.png').exists())


if __name__=='__main__':
    unittest.main()

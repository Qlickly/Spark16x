from io import BytesIO
import json
from pathlib import Path
import runpy
import tempfile
import unittest
from zipfile import ZipFile
from hashlib import sha256, sha512
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
lib=runpy.run_path(str(ROOT/'tools'/'collection.py'))
frames=lib['native_frames']
metrics=lib['motion_data']


def fixture(w=16,h=48):
    art=Image.new('RGBA',(w,h))
    for k in range(h//16):
        art.putpixel((4,16*k+5),(255,k,90,255))
    out=BytesIO()
    art.save(out,format='PNG')
    return out.getvalue()


class StudyTests(unittest.TestCase):
    def test_all_static_entries_and_priorities(self):
        cat=json.loads(lib['INDEX'].read_text(encoding='utf-8'))
        self.assertEqual(cat['frame'],[16,16])
        seen=set()
        for key,group in cat['groups'].items():
            study=lib['browse'](cat,key)
            self.assertTrue(study['focus'] and study['exercise'])
            if group['kind']=='state':
                self.assertIsNone(study['items'][0]['measurements']['changed_vs_previous'])
                continue
            self.assertEqual([p['priority'] for p in study['items']].count(True),2)
            if group['kind']=='animation':
                self.assertEqual(len(group['entries']),4)
                self.assertTrue(all(s['measures']['changed_cells']>0 for s in group['entries']))
                continue
            self.assertEqual(len(group['entries']),8)
            for entry in group['entries']:
                self.assertNotIn(entry['digest'],seen)
                seen.add(entry['digest'])
                self.assertGreater(entry['measures']['area'],0)
        for key in ['short','hook','tools','ring','parts','quest','garden','travel','motion-timing','state-mana']:
            self.assertIn(key,cat['groups'])

    def test_routes_cover_reference_groups(self):
        cat=json.loads(lib['INDEX'].read_bytes())
        routes=lib['routes']()
        self.assertEqual(set(routes),{'外形','材质','功能'})
        keys=set()
        for facet,rows in routes.items():
            for terms,groups,action in rows:
                self.assertTrue(terms and groups and action)
                keys.update(groups.split())
                for query in terms.split():
                    hits=lib['suggest'](cat,query)[facet]
                    self.assertTrue(any(h['组']==groups.split() for h in hits),query)
        self.assertEqual(keys,set(cat['groups']))
        self.assertTrue({'instruments','insect','commerce','porcelain','letters','ritual','workshop'}<=keys)

    def test_find_combined_and_unknown(self):
        cat=json.loads(lib['INDEX'].read_bytes())
        lookup=lambda text:lib['suggest'](cat,text)
        data=lookup('发光玻璃八音盒')
        self.assertIn('digital',data['外形'][0]['组'])
        self.assertEqual({row['命中'] for row in data['材质']},{'玻璃','发光'})
        self.assertIn('music',data['功能'][0]['组'])
        self.assertEqual(lookup('圆环')['外形'][0]['命中'],'圆环')
        teapot=lookup('鲸鱼造型的蓝釉茶壶，透明背景')
        self.assertEqual([h['命中'] for h in teapot['材质']],['釉'])
        self.assertIn('kitchen',teapot['功能'][0]['组'])
        self.assertEqual({h['命中'] for h in teapot['外形']},{'鱼','壶'})
        self.assertIn('motion-orbit',lookup('旋转动画')['功能'][0]['组'])
        self.assertEqual(lookup('弦乐与吹管')['同名组'],['instruments'])
        self.assertIn('改写',lookup('缥缈之息'))
        with self.assertRaises(ValueError):lookup('   ')

    def test_find_borrowed_shapes(self):
        cat=json.loads(lib['INDEX'].read_bytes())
        checks=[('机械蝴蝶怀表','外形',{'蝴蝶','怀表'}),('草莓冰淇淋','外形',{'草莓','冰淇淋'}),
                ('绿宝石戒指','外形',{'戒指'}),('草莓面包','外形',{'草莓','面包'}),
                ('云朵书签','外形',{'书签','云朵'}),('古董照相机','功能',{'相机'}),
                ('云海巡游券','功能',{'券'}),('透明底黑曜石磁带','材质',{'黑曜石'})]
        for text,facet,words in checks:
            with self.subTest(query=text):
                hits=lib['suggest'](cat,text)[facet]
                self.assertEqual({h['命中'] for h in hits},words)

    def test_combination_analogies(self):
        cat=json.loads(lib['INDEX'].read_bytes())
        for title,expected in [('松果造型的铜提灯',('松果','提灯','铜')),('青瓷香炉',('青瓷','香炉')),
                               ('胡桃木扶手椅',('胡桃木','扶手椅')),('铜绿收音机',('铜绿','收音机')),
                               ('藤编热气球',('藤编','热气球')),('蜗牛背包',('蜗牛','背包')),
                               ('朱漆纸鹤',('朱漆','纸鹤'))]:
            result=lib['suggest'](cat,title)
            hits={r['命中'] for k in ('外形','材质','功能') for r in result[k]}
            self.assertTrue(set(expected)<=hits,(title,hits))

    def test_request_constraints_and_color_words(self):
        cat=json.loads(lib['INDEX'].read_bytes())
        def hits(q,facet='材质',**kw):return [r['命中'] for r in lib['suggest'](cat,q,**kw)[facet]]
        self.assertEqual(hits('奶油色贝壳纽扣'),['贝壳'])
        self.assertEqual(hits('松果造型的铜提灯，琥珀色灯芯'),['铜'])
        self.assertIn('琥珀',hits('琥珀吊坠'))
        self.assertIn('奶油',hits('奶油蛋糕'))
        self.assertEqual(hits('藤编热气球，不要玻璃，透明底'),['藤编'])
        self.assertEqual(hits('不要玻璃和金属，改用青瓷'),['青瓷'])
        self.assertEqual(hits('木壳，不加金属扣，保留玻璃盖'),['玻璃','木'])
        self.assertEqual(hits('不锈钢茶壶'),['不锈钢'])
        self.assertEqual(hits('不带玻璃的木杯'),['木'])
        self.assertEqual(hits('不带玻璃的木杯','外形'),['杯'])
        self.assertIn('磨砂玻璃',hits('胡桃木底座上的磨砂玻璃气压计'))
        self.assertIn('气压计',hits('胡桃木底座上的磨砂玻璃气压计','功能'))
        self.assertEqual(hits('木壳手摇缝纫机','外形'),['缝纫机'])
        self.assertIn('躺椅',hits('红蓝相间的折叠躺椅','外形'))

    def test_multiple_terms_and_overlapping_names(self):
        cat=json.loads(lib['INDEX'].read_bytes())
        search=lambda query:lib['suggest'](cat,query,all_matches=True)
        postal=search('同一邮局的印章、邮筒、邮票')['外形']
        self.assertTrue({'印章','邮筒','邮票'}<={h['命中'] for h in postal})
        self.assertEqual({h['命中'] for h in search('双耳青铜香炉，三足')['外形']},{'香炉','双耳','三足'})
        self.assertEqual({h['命中'] for h in search('青铜壶，铜把手，玻璃盖')['材质']},{'青铜','铜','玻璃'})
        self.assertEqual([h['命中'] for h in search('青铜壶')['材质']],['青铜'])
        self.assertEqual(len(lib['suggest'](cat,'青铜壶，铜把手，玻璃盖')['材质']),2)

    def test_timing_repeat_and_wrap(self):
        meta={'animation':{'frames':[1,0,{'index':2,'time':8},1],'frametime':3,'interpolate':True}}
        data=frames(fixture(),meta)
        self.assertEqual(data[1],[(1,3),(0,3),(2,8),(1,3)])
        m=metrics(*data)
        self.assertEqual((m['stored'],m['steps'],m['ticks'],m['wrap_change']),(3,4,17,0))
        self.assertEqual((m['changed_cells'],m['peak_alpha_change']),(1,0))
        self.assertTrue(m['interpolate'])

    def test_new_examples_and_selected_silhouette(self):
        proof=runpy.run_path(str(ROOT/'tools'/'proof.py'))
        for key in ('karambit','dawn_helm','night_vial','tide_tome','frost_wand','wayfarer_bag','relay_core','glow_bloom','guild_wrench','crystal_cluster','star_dial','sunstone_ring'):
            image=proof['load'](ROOT/'examples'/(key+'.txt'))
            mask=proof['split'](image)
            self.assertEqual(image.size,(16,16))
            if key=='karambit':
                chosen=proof['split'](proof['load'](ROOT/'examples'/'karambit_b_shape.txt'))
                self.assertEqual(int(mask.sum()),84)
                self.assertEqual(mask.tolist(),chosen.tolist())
                self.assertEqual(proof['diagnostics'](image,mask)['enclosed_clear_xy'],[[5,4],[4,5],[5,13],[6,13],[6,14]])

    def test_shape_and_metadata_rejection(self):
        for dims,meta in [((16,16),{}),((32,64),{}),((16,33),{}),((16,48),{'height':32}),((16,48),{'frames':[3]}),((16,48),{'frames':[False]}),((16,48),{'frametime':0}),((16,48),{'frames':[{'index':0,'time':-1}]})]:
            with self.subTest(dims=dims,meta=meta),self.assertRaises(ValueError):
                frames(fixture(*dims),{'animation':meta})
        with self.assertRaises(ValueError):frames(fixture(),{})

    def test_invisible_rgb_is_not_animation(self):
        empty=Image.new('RGBA',(16,16),(0,0,0,0))
        other=Image.new('RGBA',(16,16),(85,22,4,0))
        with self.assertRaises(ValueError):metrics([empty,other],[(0,1),(1,1)],False)
        with self.assertRaises(ValueError):metrics(*frames(fixture(),{'animation':{'frames':[0,0]}}))

    def test_local_archive_and_tampered_digest(self):
        with tempfile.TemporaryDirectory() as path:
            directory=Path(path); archive=directory/'pack.jar'; sheet=directory/'study.png';data=fixture(16,16)
            with ZipFile(archive,'w') as z:z.writestr('assets/study/textures/item/sample.png',data)
            digest=sha256(lib['rgba_bytes'](Image.open(BytesIO(data)))).hexdigest()
            cat={'groups':{'mini':{'kind':'static','title':'Test','focus':'Shape','exercise':'Value','entries':[{'id':'study:sample','measures':{},'digest':digest}]}},'sources':{'study':{'release_id':'local','filename':archive.name,'sha512':sha512(archive.read_bytes()).hexdigest()}}}
            lib['browse'](cat,'mini',directory,sheet)
            self.assertTrue(sheet.is_file())
            cat['groups']['mini']['entries'][0]['digest']='changed'
            with self.assertRaises(ValueError):lib['browse'](cat,'mini',directory,directory/'wrong.png')
            self.assertFalse((directory/'wrong.png').exists())

    def test_moving_transparency(self):
        a=Image.new('RGBA',(16,16))
        b=a.copy()
        a.putpixel((2,2),(255,255,255,255))
        b.putpixel((2,3),(255,255,255,255))
        m=metrics([a,b],[(0,1),(1,1)],False)
        self.assertEqual((m['peak_alpha_change'],m['changed_cells'],m['wrap_change']),(2,2,2))

if __name__=='__main__':unittest.main()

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

    def test_surface_finish_and_lens_routes(self):
        cat=json.loads(lib['INDEX'].read_bytes())
        def actions(query):
            return {hit['命中']:hit['画法'] for hit in lib['suggest'](cat,query,all_matches=True)['材质']}
        steel=actions('拉丝钢、抛光钢、哑光金属')
        self.assertEqual(set(steel),{'拉丝钢','抛光钢','哑光金属'})
        self.assertEqual(len(set(steel.values())),3)
        glass=actions('透明底，金属框的玻璃镜片，不要磨砂玻璃')
        self.assertEqual(set(glass),{'金属框','玻璃镜片'})
        self.assertIn('透底',glass['玻璃镜片'])
        self.assertIn('亮弧',glass['金属框'])
        self.assertEqual(set(actions('磨砂玻璃、玻璃弹珠、玻璃冷水壶')),{'磨砂玻璃','玻璃弹珠','玻璃'})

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

    def test_specific_subjects_follow_the_brief(self):
        catalog = json.loads(lib['INDEX'].read_bytes())
        def hits(text):
            return lib['suggest'](catalog, text, all_matches=True)
        for text, names in [('纸垂、神楽鈴和注連縄', ['纸垂','神乐铃','注连绳']),
                            ('不要团扇，改用折扇，另加一把折纸扇', ['折扇']),
                            ('带金色装饰的夹式摄像头与壁装摄像头', ['夹式摄像头','摄像头']),
                            ('泡棉耳塞、三层伞裙耳塞和定制耳塞', ['泡棉耳塞','三层伞裙耳塞','耳塞']),
                            ('银色的 REED DIFFUSER、jade cong', ['藤条扩香瓶','玉琮']),
                            ('玉串珠、玉串、玉珠串', ['玉珠串','玉串']),
                            ('飞羽和绒羽', ['羽毛','绒羽'])]:
            with self.subTest(text=text):
                self.assertEqual([r['名称'] for r in hits(text)['题材提示']],names)
        self.assertNotIn('题材提示', hits('beetle，coffee_bee_mug，透明底'))
        self.assertNotIn('题材提示', hits('蝴蝶结，去掉折扇和蜜蜂'))
        self.assertEqual(hits('夹式摄像头')['外形'][0]['命中'],'夹式摄像头')
        self.assertNotEqual(hits('团扇')['外形'][0]['画法'],hits('折扇')['外形'][0]['画法'])

    def test_color_and_topic_ambiguities(self):
        cat = json.loads(lib['INDEX'].read_bytes())
        def names(text):
            return [r['名称'] for r in lib['suggest'](cat,text,all_matches=True).get('题材提示',[])]
        self.assertEqual(names('金色票券、金色折扇，不要门禁卡'),['金票','折扇'])
        self.assertEqual(names('橙子色护身符、玫瑰色围巾'),['护身符','围巾'])
        self.assertEqual(names('绿宝石戒指'),['宝石戒指'])
        self.assertEqual(names('地球仪和地球，满月、日环食'),['地球仪','地球','满月','日环食'])
        self.assertEqual(names('番茄炒蛋和另一个番茄'),['番茄炒蛋','番茄'])
        self.assertEqual(names('杯中放一颗行星，不要土星，改成木星'),['木星'])

    def test_new_subjects_respect_compounds_and_color_descriptions(self):
        catalog = json.loads(lib['INDEX'].read_bytes())
        def result(text):
            return lib['suggest'](catalog,text,all_matches=True)
        for text, names in [
            ('日字扣、腰带扣、燕尾夹，不要耳钉', ['背带调节扣','腰带扣','长尾夹']),
            ('珍珠母贝壳纽扣与珍珠色发箍，另加珍珠耳钉', ['贝壳纽扣','发箍','珍珠','耳钉']),
            ('苹果绿的玻璃珠和柠檬黄色花盆，去掉樱桃', ['玻璃弹珠','花盆']),
            ('苹果、苹果汁杯、苹果切片、毒苹果', ['苹果','苹果汁杯','苹果切片','毒苹果']),
            ('orange slice, orange backpack, apple slice', ['橙子切片','苹果切片']),
            ('花槽和吊盆里的盆栽仙人掌，不要玻璃花房', ['花槽','吊盆','盆栽仙人掌'])]:
            self.assertEqual([row['名称'] for row in result(text)['题材提示']], names,text)
        self.assertEqual([r['名称'] for r in result('珍珠奶茶')['题材提示']],['珍珠奶茶'])
        self.assertNotIn('珍珠',[r['命中'] for r in result('珍珠奶茶')['材质']])
        self.assertEqual([x['命中']for x in result('珍珠母纽扣')['材质']],['珍珠母'])
        self.assertNotIn('珍珠',[x['命中'] for x in result('珍珠母纽扣')['外形']])

    def test_new_common_names_keep_specific_and_unrelated_words_separate(self):
        catalog = json.loads(lib['INDEX'].read_bytes())
        def lookup(text):
            return lib['suggest'](catalog,text,all_matches=True)
        for text,expected in [
            ('猫和狗、猫头鹰、熊猫、奶牛猫', ['家猫','家犬','猫头鹰','熊猫','奶牛猫']),
            ('ORANGE JUICE, orange tabby cat, orange ceramic mug', ['果汁杯','橘猫','陶杯']),
            ('鲸鱼造型的蓝釉茶壶',['鲸鱼','茶壶']),
            ('发光玻璃八音盒',['八音盒']),
            ('冷光面具、金属手柄的雨伞和游戏手柄',['面具','洋伞','游戏手柄']),
            ('一匹马和一只羊，去掉牛',['家马','绵羊']),
            ('蝴蝶结发夹与蝴蝶，去掉蝴蝶结',['蝴蝶结发夹','蝴蝶']),
            ('鹦鹉螺和海马、龙虾、鹦鹉',['鹦鹉螺','海马','龙虾','虎皮鹦鹉']),
            ('台式电脑、笔记本电脑和笔记本',['台式电脑','笔记本电脑','笔记本']),
            ('羽毛球拍与羽毛球、羽毛',['羽毛球拍','羽毛球','羽毛']),
            ('绿宝石戒指和绿宝石',['宝石戒指','绿宝石']),
            ('三脚架上的摄影机、投影仪，不要相机',['三脚架','摄影机','投影仪'])]:
            self.assertEqual([row['名称'] for row in lookup(text)['题材提示']],expected,text)
        for text in ['马赛克','牛仔布','羊毛线','门槛','象征意义','coffee_bee_mug']:
            result = lookup(text)
            self.assertNotIn('题材提示',result,text)
            self.assertFalse({'马','牛','羊','门','象'} & {r['命中'] for r in result['外形']},text)

    def test_shape_is_not_an_accidental_material_or_use(self):
        catalog = json.loads(lib['INDEX'].read_bytes())
        def words(text,facet):
            return [r['命中'] for r in lib['suggest'](catalog,text,all_matches=True)[facet]]
        self.assertEqual(words('银杏叶、木星、龟背竹叶、南天竹果','材质'),[])
        self.assertEqual(words('银杏叶造型银器','材质'), ['银器'])
        self.assertEqual(words('木星和木船','材质'),['木'])
        self.assertEqual(words('栾树灯笼果、喇叭口觚','功能'),[])
        self.assertEqual(words('flowering dogwood fruit','材质'),[])
        self.assertEqual(words('flowering dogwood fruit','外形'),[])
        self.assertIn('玻璃',words('结霜的玻璃瓶','材质'))
        self.assertIn('结霜',words('结霜的玻璃瓶','材质'))
        self.assertIn('开盖',words('开盖提篮','功能'))

    def test_families_have_distinct_and_reachable_routes(self):
        routes = lib['routes']()
        for facet, rows in routes.items():
            terms = [term.casefold() for words,_,_ in rows for term in words.split()]
            self.assertEqual(len(terms),len(set(terms)),facet)
        catalog = json.loads(lib['INDEX'].read_bytes())
        for brief, expected in [('银杏叶、折扇、扇贝',['银杏叶','折扇','扇贝']),
                                ('梅瓶、天球瓶、玉壶春瓶',['梅瓶','天球瓶','玉壶春瓶']),
                                ('充能法典和开盖提篮，去掉热茶杯',['充能法典','开盖提篮']),
                                ('章鱼、鱿鱼和乌贼',['章鱼','鱿鱼','乌贼']),
                                ('望远镜前的土星和地球仪',['双筒望远镜','土星','地球仪'])]:
            hints = lib['suggest'](catalog,brief,all_matches=True)['题材提示']
            self.assertEqual([r['名称'] for r in hints],expected,brief)
            self.assertEqual(len({tuple(r['复查']) for r in hints}),len(expected))

    def test_instruments_are_not_size_or_color_modifiers(self):
        catalog = json.loads(lib['INDEX'].read_bytes())
        def selection(brief):
            return lib['suggest'](catalog,brief,all_matches=True)
        result = selection('大号背包和小号陶杯')
        self.assertEqual([row['名称'] for row in result['题材提示']],['陶杯'])
        self.assertIn('背包', [row['命中'] for row in result['外形']])
        self.assertFalse({'大号','小号'} & {r['命中'] for r in result['外形']})
        self.assertEqual([row['名称'] for row in selection('小号和大号，另加长号')['题材提示']],['小号','大号','长号'])
        self.assertEqual([row['名称'] for row in selection('小号的提篮')['题材提示']],['提篮'])
        self.assertEqual([row['名称'] for row in selection('小号图标')['题材提示']],['小号'])
        for brief, expected in [('小号红色背包和大号玻璃提篮',['提篮']),
                                ('大号铜制小号与小号的喇叭口',['小号']),
                                ('小号的金色票券和大号竹篮',['金票']),
                                ('小号的扩口和大号的阀键',['小号','大号']),
                                ('大号的黄铜管身',['大号']),
                                ('小号的金色折扇',['折扇']),
                                ('orange fruit, orange.png',['橙子']),
                                ('orange backpack, orange ceramic mug',['陶杯'])]:
            with self.subTest(brief=brief):
                self.assertEqual([row['名称'] for row in selection(brief).get('题材提示',[])],expected)
        self.assertIn('玻璃',[row['命中'] for row in selection('大号玻璃提篮')['材质']])

    def test_walnut_wood_does_not_request_a_nut(self):
        cat=json.loads(lib['INDEX'].read_bytes())
        for phrase in ('核桃木底座','胡桃木底座','walnut wood base'):
            result=lib['suggest'](cat,phrase,all_matches=True)
            self.assertFalse({'核桃','胡桃','walnut'} & {r['命中'] for r in result['外形']})
            self.assertNotIn('核桃',[r['名称'] for r in result.get('题材提示',[])])
            later=lib['suggest'](cat,phrase+'，再画一颗胡桃',all_matches=True)
            self.assertIn('核桃',[r['名称'] for r in later['题材提示']])

    def test_practice_cards_keep_separate_shape_and_material_clues(self):
        cat=json.loads(lib['INDEX'].read_bytes())
        for brief,name,parts in [
            ('松果造型的铜提灯','松果提灯',{'松果','提灯','铜'}),
            ('木壳手摇缝纫机','手摇缝纫机',{'木','缝纫机'}),
            ('双耳青铜香炉，三足','双耳香炉',{'双耳','香炉','三足','青铜'}),
            ('胡桃木底座上的磨砂玻璃气压计','玻璃气压计',{'胡桃木','磨砂玻璃','气压计'}),
            ('奶油色贝壳纽扣','贝壳纽扣',{'贝壳','纽扣'}),
            ('虚构枪械涂装，夜航枪皮，哑光金属和局部磨损，不要发光','夜航涂装',{'枪械涂装','哑光金属','局部磨损'}),
            ('极光涂装，锁形，只画亮灭两态','极光涂装',{'锁形','亮灭'})]:
            with self.subTest(brief=brief):
                result=lib['suggest'](cat,brief,all_matches=True)
                self.assertEqual([r['名称'] for r in result['题材提示']],[name])
                hits={r['命中'] for facet in ('外形','材质','功能') for r in result[facet]}
                self.assertTrue(parts<=hits,hits)
                self.assertNotIn('发光',hits)

    def test_project_card_and_shape_choose_the_same_variant(self):
        cat=json.loads(lib['INDEX'].read_bytes())
        for name in ('灵光鱼','时刻表','邮筒','印章'):
            hits=lib['suggest'](cat,name)
            self.assertEqual(hits['外形'][0]['画法'],lib['vocabulary']['subject_card'](name)['draw'])
        result=lib['suggest'](cat,'列车时刻表与日程表盘',all_matches=True)
        self.assertEqual([r['名称'] for r in result['题材提示']],['班次表','时刻表'])

    def test_project_files_distinguish_states_and_deduplicate_shared_shapes(self):
        catalog = json.loads(lib['INDEX'].read_bytes())
        for brief, expected in [
            ('tablet.png、tablet_unread.png、flashlight、flashlight_on',['待机平板','未读平板','手电筒']),
            ('banana_peel 和 banana，去掉 poison_apple',['香蕉皮','香蕉']),
            ('yellowed_wallpaper_arrow_ne、yellowed_wallpaper_arrow_s',['转向墙纸']),
            ('rift_gate_swirl_oval / rift_gate / rift_gate_frame',['裂隙旋涡','裂隙门']),
            ('time_stealer_pocket_watch、time_stealer_gift_watch、dying_watch',['怀表','礼物怀表','濒毁怀表']),
            ('cologne、perfume_essence、zephyr_perfume',['古龙水','香水精华','西风香水'])]:
            with self.subTest(brief=brief):
                result = lib['suggest'](catalog,brief,all_matches=True)
                self.assertEqual([r['名称'] for r in result['题材提示']],expected)

    def test_each_card_and_alias_agree_with_the_drawing_brief(self):
        catalog = json.loads(lib['INDEX'].read_bytes())
        cards = json.loads(lib['INDEX'].with_name('subjects.json').read_bytes())
        for name,card in cards.items():
            self.assertTrue(lib['suggest'](catalog,name)['外形'],name)
            for alias in [name,*card['aliases']]:
                with self.subTest(name=name,alias=alias):
                    hints=lib['suggest'](catalog,alias,all_matches=True)['题材提示']
                    self.assertEqual(hints,[{'名称':name,'辨别':card['cue'],'复查':card['keep']}])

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

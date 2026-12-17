import contextlib
import io
import json
from pathlib import Path
import runpy
import tempfile
import unittest

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
review = runpy.run_path(str(ROOT / 'tools' / 'recognize.py'))
crit = runpy.run_path(str(ROOT / 'tools' / 'critique.py'))
atlas = runpy.run_path(str(ROOT / 'tools' / 'atlas.py'))


class ReferenceTests(unittest.TestCase):
    def test_subjects_and_aliases(self):
        cards = json.loads((ROOT / 'references' / 'subjects.json').read_bytes())
        self.assertTrue(set('洋伞 耳塞 触发器 摄像头 病毒 香薰 羽毛 御币'.split()) <= set(cards))
        for name, data in cards.items():
            self.assertGreaterEqual(len(set(data['keep'])), 2)
            for alias in [name, *data['aliases']]:
                self.assertEqual(atlas['subject_card'](alias)['name'], name)
            if 'baseline' in data:
                self.assertTrue((ROOT / data['baseline']).is_file())
            if 'exercise' in data:
                self.assertEqual(set(data['exercise']), {'edges','values','color'})
                for path in data['exercise'].values():
                    self.assertTrue((ROOT/path).is_file(), path)
        self.assertIsNone(atlas['subject_card']('完全未登记的物品'))

    def test_subject_guide_is_offline_and_separate_from_the_atlas(self):
        def directory(*args):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                atlas['main'](['--subjects',*args])
            return json.loads(out.getvalue())
        cards = json.loads((ROOT/'references/subjects.json').read_bytes())
        self.assertEqual(directory(), {family: {n:d['cue'] for n,d in cards.items() if d['family']==family}
                                      for family in {v['family'] for v in cards.values()}})
        self.assertEqual(directory('海绵耳塞'),directory('耳塞与耳机'))
        self.assertTrue({'玉璧','玉玦','玉璜','玉琮','玉珠串'} <= set(directory('玉器')['玉器']))
        self.assertEqual(directory('玉串珠'),directory('玉器'))
        self.assertEqual(directory('玉串'),directory('神社器物'))
        with self.assertRaises(ValueError):directory('不存在的类别')
        with self.assertRaises(SystemExit),contextlib.redirect_stderr(io.StringIO()):
            directory('--blind','unused.json')

    def test_browse_and_contrast_do_not_need_pixel_data(self):
        def run(*args):
            with contextlib.redirect_stdout(io.StringIO()) as output:
                atlas['main']([*args, '--index','absent.json.gz','--reviews','absent.json'])
            return json.loads(output.getvalue())
        families = run('--families')
        self.assertEqual(sum(families.values()),len(atlas['subjects']()))
        selection = run('--contrast','玉串珠','神楽鈴','玉珠串','豆娘')
        self.assertEqual(list(selection),['玉珠串','神乐铃','豆娘'])
        self.assertEqual(selection['神乐铃']['复查'],atlas['subject_card']('神乐铃')['keep'])
        with self.assertRaises(ValueError):run('--contrast','豆娘','damselfly')
        with self.assertRaises(ValueError):run('--contrast','蜜蜂','虚构词条不存在')
        with self.assertRaises(SystemExit),contextlib.redirect_stderr(io.StringIO()):
            run('--contrast','豆娘','蜻蜓','--blind','unused.json')

    def test_scene_coverage_uses_whole_names_and_counts_aliases_once(self):
        def run(*args):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                atlas['main']([*args,'--index','absent.json.gz','--reviews','absent.json'])
            return json.loads(out.getvalue())
        result = run('--coverage','苹果','Apple','APPLE','苹果切片','星云苹果原型杯')
        self.assertEqual(result, {'查词数':4, '命中词数':3, '不同题材数':2,
                         '正名与别名':{'苹果':'苹果','Apple':'苹果','苹果切片':'苹果切片'}, '待补':['星云苹果原型杯']})
        groups = atlas['vocabulary']['scenes']()
        summary = run('--coverage')
        self.assertEqual(set(summary['场景']),set(groups))
        self.assertEqual(summary['查词数'],len({w.casefold() for words in groups.values() for w in words}))
        self.assertEqual(summary['查词数'],summary['命中词数']+len(summary['待补']))
        for name,words in groups.items():
            self.assertEqual(len(words),len(set(words)),name)
            row = run('--scene',name)
            self.assertEqual(set(row['正名与别名']) | set(row['待补']),set(words))
            self.assertEqual(set(row['题材']),set(row['正名与别名'].values()))
            self.assertEqual(summary['场景'][name]['待补'],row['待补'])
        for args in [('--scene','不存在的场景'),('--coverage','--grade','精选'),('--coverage','--subjects')]:
            with self.assertRaises(SystemExit),contextlib.redirect_stderr(io.StringIO()):
                run(*args)

    def test_scene_cards_keep_sources_and_actionable_contrasts(self):
        data = atlas['load']()
        atlas['reviewed'](data, json.loads(atlas['REVIEWS'].read_bytes())['items'])
        groups=atlas['vocabulary']['scenes']()
        self.assertTrue({'书桌','球场与运动','幻想与游戏','天文与气象','街道与交通'} <= set(groups))
        terms = {term for words in groups.values() for term in words}
        self.assertGreaterEqual(len(terms),650)
        self.assertEqual(atlas['vocabulary']['coverage'](terms)['待补'],[])
        for group in ('书桌','衣帽间','厨房','宠物与牧场','幻想与游戏'):
            for term in groups[group]:
                card = atlas['subject_card'](term)
                self.assertTrue(card['cue'] and card['draw'] and card['reject'],term)
                self.assertGreaterEqual(len(set(card['keep'])),3,term)
                if '局部观察取自' in card['basis'] and card['basis'].startswith('原创构图。'):
                    self.assertEqual(atlas['local_studies'](data,card,limit=1)[0]['name'],card['reference'],term)

    def test_sources_and_distinguishing_features(self):
        data = atlas['load']()
        atlas['reviewed'](data, json.loads(atlas['REVIEWS'].read_bytes())['items'])
        cards = json.loads((ROOT/'references/subjects.json').read_bytes())
        for name,card in cards.items():
            self.assertTrue(all(card[k].strip() for k in ('family','cue','basis','draw','reject')),name)
            if name not in ('病毒','触发器'):
                self.assertTrue(card['sources'] and all(s.startswith('https://') for s in card['sources']),name)
            self.assertTrue(atlas['local_studies'](data,card),name)
        for a,b in [('团扇','折扇'),('玉玦','玉璧'),('羽毛','绒羽'),('摄像头','夹式摄像头'),
                    ('耳塞','泡棉耳塞'),('蜜蜂','食蚜蝇'),('玉串','御币')]:
            self.assertEqual(cards[a]['family'],cards[b]['family'])
            self.assertNotEqual(cards[a]['keep'],cards[b]['keep'])

    def test_course_sources_are_resolvable(self):
        refs = ROOT/'references'
        catalog = json.loads((refs/'collection.json').read_bytes())
        sets = json.loads((refs/'sets.json').read_bytes())
        by_id = {e['id']:catalog['sources'][e['id'].split(':')[0]]['release_id']
                 for g in catalog['groups'].values() for e in g['entries']}
        for items in sets.values():
            if 'release_id' in items:
                for group in items['groups'].values():
                    for item in group.split():
                        by_id[items['namespace']+':'+item] = items['release_id']
        index = atlas['load']()
        approved = {(r['name'],r['digest']) for r in json.loads(atlas['REVIEWS'].read_bytes())['items'] if r['grade']=='精选'}
        for item in index['entries']:
            if (item['name'],item['digest']) in approved:
                by_id.setdefault(item['name'],index['sources'][item['source']]['release'])
        for name,card in atlas['subjects']().items():
            if 'groups' in card:
                self.assertLessEqual(set(card['groups'].split()),set(catalog['groups']),name)
            if 'reference' in card:
                key=card['reference']
                self.assertIn(key,by_id,name)
                self.assertTrue(any(u.endswith('/'+by_id[key]) for u in card['sources']),name)

    def test_counterexample_does_not_become_a_positive_match(self):
        data = atlas['load']()
        atlas['reviewed'](data, json.loads(atlas['REVIEWS'].read_bytes())['items'])
        negatives = atlas['query'](data,'耳塞',level='反例')
        self.assertIn('iceandfire:earplugs', [x['name'] for x in negatives])
        self.assertFalse(any(r in negatives for r in atlas['query'](data,'耳塞')))
        near = atlas['local_studies'](data,atlas['subject_card']('御幣'))
        self.assertTrue(near and all(x['use'] for x in near))
        self.assertNotIn('御币', [x['name'] for x in near])

    def test_alias_adds_tagged_examples_without_importing_the_whole_category(self):
        data = atlas['load']()
        atlas['reviewed'](data, json.loads(atlas['REVIEWS'].read_bytes())['items'])
        query = atlas['query']
        for name, alias, level in [('羽毛', '归羽', '精选'), ('羽毛', 'HOMING_FEATHER', '专项'),
                                   ('耳塞', '定制耳塞', '反例')]:
            expected = query(data, name, level=level)
            self.assertTrue(expected)
            self.assertEqual(query(data, alias, level=level), expected)
        self.assertNotIn('miners_delight:bat_wing', [r['name'] for r in query(data, '羽毛', level='专项')])
        self.assertFalse(query(data, '定制耳塞'))
        self.assertFalse(query(data, '归羽', color='无匹配色'))

    def test_component_tags_are_not_standalone_subjects(self):
        data = atlas['load']()
        records = json.loads(atlas['REVIEWS'].read_bytes())['items']
        atlas['reviewed'](data,records)
        for term,part in [('书签','guide_book'),('皮革','large_backpack'),('面具','armor_silver_metal_helmet'),
                          ('眼镜','alchemists_crown'),('吊坠','electrum_amulet'),('戒指','ruby_ring')]:
            self.assertFalse(any(r['name'].endswith(part) for r in atlas['query'](data,term)),term)
            self.assertTrue(any(r['name'].endswith(part) for r in atlas['query'](data,term,local=True)),term)
        self.assertTrue(atlas['query'](data,'宝石戒指'))
        self.assertTrue(atlas['query'](data,'guide_book'))
        with self.assertRaises(ValueError):
            atlas['reviewed'](data,[dict(records[0],local_only=['未登记标签'])])
        with contextlib.redirect_stdout(io.StringIO()) as stream:
            atlas['main'](['bookmark'])
        result = json.loads(stream.getvalue())
        self.assertNotIn('items',result)
        self.assertIn('mysticalagriculture:guide_book',[r['name'] for r in result['仅借局部']])

    def test_compound_filenames_are_not_whole_fruit(self):
        data = atlas['load']()
        atlas['reviewed'](data, json.loads(atlas['REVIEWS'].read_bytes())['items'])
        for term, wrong in [('apple','apple_juice'), ('STRAWBERRY','strawberry_tea_cup'),
                            ('banana','banana_bread'), ('wheel','cheese_wheel')]:
            self.assertFalse(any(r['name'].endswith(wrong) for r in atlas['query'](data,term)),term)
        for term, slug in [('wrench','configurator_wrench'), ('necklace','necklace_of_blissful_harmony'),
                           ('amulet','electrum_amulet')]:
            self.assertTrue(any(r['name'].endswith(slug) for r in atlas['query'](data,term)),term)
        self.assertTrue(atlas['query'](data,'apple_juice'))

    def test_studies_use_the_cited_review_and_ship_with_the_card(self):
        data = atlas['load']()
        atlas['reviewed'](data, json.loads(atlas['REVIEWS'].read_bytes())['items'])
        groups = '夹具与扣件 发饰与耳饰 圆珠与球面 小块与切面 鲜果外形 果蔬切片 园艺容器与工具 桌面陈设'.split()
        for group in groups:
            names = list(atlas['subject_guide'](group)[group])
            self.assertGreaterEqual(len(names),6)
            for name in names:
                card = atlas['subject_card'](name)
                sample = atlas['local_studies'](data,card,limit=1)[0]
                self.assertEqual(sample['name'],card['reference'],name)
                self.assertEqual(sample['grade'],'精选')
                self.assertIn(sample['observation'],card['basis'])
                self.assertEqual(len(set(card['keep'])),3)
        compare = atlas['vocabulary']['contrast'](['珍珠','glass marble','木球'])
        self.assertEqual(compare['玻璃弹珠']['练习稿'],'examples/materials/marble.txt')

    def test_current_empty_topic_still_provides_brief(self):
        with contextlib.redirect_stdout(io.StringIO()) as stream:
            atlas['main'](['御幣'])
        response = json.loads(stream.getvalue())
        self.assertEqual(response['题材卡']['name'],'御币')
        self.assertTrue(response['题材卡']['sources'])
        self.assertNotIn('items', response)
        self.assertTrue(response['仅借局部'])


class BalanceTests(unittest.TestCase):
    def test_symmetric_shape_and_unbalanced_shading(self):
        yy, xx = np.indices((16,16))
        rgb = np.zeros((16,16,4), dtype=np.uint8)
        rgb[xx >= yy] = [246,246,236,255]
        rgb[xx < yy] = [20,23,34,255]
        im = Image.fromarray(rgb)
        result = crit['inspect']([im], axis_line=[0,0,15,15])['items'][0]
        self.assertIn('tone_shift', result['flags'])
        self.assertNotIn('asymmetry',result['flags'])
        bal = result['colour']['balance']
        self.assertEqual(bal['sides'],[120,120]);self.assertAlmostEqual(bal['area_offset'],0)
        self.assertLess(bal['contrast_offsets']['light'],0)
        self.assertGreater(bal['contrast_offsets']['dark'],0)
        other=crit['balance'](im, np.ones((16,16),dtype=bool), [15,15,0,0])
        self.assertEqual(other['contrast_offsets']['dark'], -bal['contrast_offsets']['dark'])

    def test_unchanged_outline_does_not_prove_detail(self):
        form = ROOT/'examples'/'form'
        image = crit['proof']['load'](form/'hanna_umbrella.txt')
        body = crit['proof']['split'](crit['proof']['load'](form/'canopy_mask.txt'))
        bare = Image.new('RGBA',image.size,'#268755');bare.putalpha(image.getchannel('A'))
        study = crit['inspect']([image,bare],body=body,axis_line=[13,2,7,8])
        a,b=[item['colour']['balance'] for item in study['items']]
        self.assertEqual(a['unpaired_xy'],b['unpaired_xy'])
        self.assertNotEqual(a['contrast_offsets'],b['contrast_offsets'])
        self.assertEqual(study['pairs'][0]['relation'],'same_shape')

    def test_zero_contrast_and_invalid_axes(self):
        im=Image.new('RGBA',(16,16), '#141722')
        result=crit['inspect']([im],axis=7.5)['items'][0]
        self.assertIsNone(result['colour']['balance']['contrast_offsets']['dark'])
        for axis in ([0,0,0,0],[16,1,1,1],[0,0,float('nan'),3],[2,3,5]):
            with self.assertRaises(ValueError):crit['inspect']([im],axis_line=axis)
        with self.assertRaises(ValueError):crit['inspect']([im],axis=7.5,axis_line=[0,0,2,2])


class RecognitionTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.dir=Path(temp.name);self.dest=self.dir/'pass';self.manifest=self.dir/'brief.json'
        self.ref=ROOT/'examples'/'form'/'hanna_umbrella.txt'
        self.pic=self.dir/'private-name.png'
        raw=review['proof']['load'](self.ref)
        raw.save(self.pic)
        raw.resize((64,64),Image.Resampling.NEAREST).save(self.dir/'ref64.png')
        self.item={'draft':self.pic.name,'name':'洋伞','source':'ref64.png','aliases':['伞'],'baseline':str(self.ref)}

    def begin(self):
        self.manifest.write_text(json.dumps([self.item]),encoding='utf8')
        return review['start'](self.manifest,self.dest)

    def write(self,name,data):
        (self.dest/name).write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')

    def first(self,guess='伞'):
        self.begin()
        self.write('answers.json',{'A':{'guess':guess,'cue':'拱顶连着弯柄'}})
        review['reveal'](self.dest)
        row=review['load'](self.dest/'review.json')['A']
        for k,mark in row['features'].items():mark.update(visible=True,evidence='请看伞沿：'+k)
        row['baseline'].update(regressed=False,evidence='柄的转弯处保留')
        return row

    def result(self,row):
        self.write('review.json',{'A':row});return review['check'](self.dest)['A']

    def test_leaf_scope_is_fixed_before_review_and_ignores_light(self):
        image=review['proof']['load'](ROOT/'examples/form/ginkgo.txt')
        scope={'axis_x':7.5,'rows':[0,9]}
        self.item={'draft':self.pic.name,'name':'银杏叶','symmetric':scope}
        image.putpixel((2,4),(190,200,150,255))
        image.save(self.pic)
        self.begin()
        self.assertEqual(review['load'](self.dest/'key.json')['A']['symmetric'],scope)
        self.assertEqual(set(review['load'](self.dest/'answers.json')['A']),{'guess','cue'})
        self.dest=self.dir/'miss'
        image.putpixel((2,4),(0,0,0,0))
        image.save(self.pic)
        with self.assertRaisesRegex(ValueError,'共轴.*1 格'):
            self.begin()
        self.assertFalse(self.dest.exists())

    def test_invalid_symmetry_scope_cannot_skip_review(self):
        self.item={'draft':self.pic.name,'name':'银杏叶'}
        review['proof']['load'](ROOT/'examples/form/ginkgo.txt').save(self.pic)
        for value in [{},{'rows':[0,9]},{'axis_x':7.5,'row':[0,9]},
                      {'axis_x':True},{'axis_x':7.2},{'axis_x':7.5,'rows':[2,1]},
                      {'axis_x':7.5,'rows':[0,False]},{'axis_x':7.5,'rows':[0,0]},
                      {'axis_x':7.5,'rows':None},{'axis_x':7.5,'rows':[0,16]}]:
            self.item['symmetric']=value
            with self.subTest(value=value), self.assertRaises(ValueError):self.begin()
        self.assertFalse(self.dest.exists())

    def test_no_hints_before_reveal(self):
        self.assertNotIn('洋伞',str(self.begin()))
        self.assertFalse((self.dest/'compare.png').exists())
        self.assertNotIn(b'private-name',(self.dest/'blind.png').read_bytes())
        self.assertNotIn('洋伞',(self.dest/'answers.json').read_text(encoding='utf8'))
        with self.assertRaisesRegex(ValueError,'第一眼'):review['reveal'](self.dest)
        with self.assertRaises(FileExistsError):self.begin()

    def test_guess_hit_but_lost_identity_or_baseline(self):
        row=self.first();self.assertFalse(self.result(row)['issues'])
        feat=next(iter(row['features']))
        row['features'][feat]['visible']=False;row['baseline']['regressed']=True
        result=self.result(row)
        self.assertEqual(result['status'],'返工');self.assertEqual(result['issues'],[feat,'相比基线退步'])
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as ex:
            review['main'](['check',str(self.dest)])
        self.assertEqual(ex.exception.code,1)

    def test_project_id_uses_card_features_without_widening_accepted_guesses(self):
        self.item = {'draft':self.pic.name, 'name':'FLASHLIGHT_ON', 'aliases':['手电筒']}
        self.begin()
        self.write('answers.json', {'A':{'guess':'手电', 'cue':'前端较宽的灯头'}})
        review['reveal'](self.dest)
        row = review['load'](self.dest/'review.json')['A']
        self.assertEqual(list(row['features']), atlas['subject_card']('手电筒')['keep'])
        for k,mark in row['features'].items():
            mark.update(visible=True,evidence=k)
        self.assertEqual(self.result(row)['issues'],['首读误认'])

    def test_camera_name_alone_misses_wall_mount(self):
        # Replay the recorded verdict without shipping private artwork.
        self.item = {'draft': self.pic.name, 'name': '摄像头'}
        self.begin()
        self.write('answers.json', {'A': {'guess': '摄像头', 'cue': '蓝色单眼和矮底座'}})
        review['reveal'](self.dest)
        row = review['load'](self.dest/'review.json')['A']
        missing = '支架回到安装面，架下有空隙'
        for feature, mark in row['features'].items():
            mark.update(visible=feature != missing, evidence='下方是桌面底座' if feature == missing else feature)
        self.assertEqual(self.result(row), {'status': '返工', 'issues': [missing]})

    def test_umbrella_regressed_even_when_every_feature_is_present(self):
        row = self.first('洋伞')
        row['baseline'].update(regressed=True, evidence='伞骨仍在，浅底上分瓣更难读')
        self.assertEqual(self.result(row), {'status': '返工', 'issues': ['相比基线退步']})

    def test_failure_even_with_all_features_checked(self):
        self.assertEqual(self.result(self.first('树叶'))['issues'],['首读误认'])

    def test_preserve_guess_and_feature_list(self):
        row=self.first();mark=next(iter(row['features'].values()));mark['evidence']=''
        with self.assertRaisesRegex(ValueError,'依据'):self.result(row)
        row['features'].clear()
        with self.assertRaisesRegex(ValueError,'题面'):self.result(row)
        self.write('answers.json',{'A':{'guess':'伞','cue':'改口'}})
        with self.assertRaisesRegex(ValueError,'首读'):review['check'](self.dest)
        with self.assertRaises(FileExistsError):review['reveal'](self.dest)

    def test_changed_draft_or_reference_requires_new_round(self):
        row=self.first();self.pic.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'改变'):self.result(row)

    def test_key_and_blind_board_stay_fixed_before_reveal(self):
        self.begin()
        self.write('answers.json',{'A':{'guess':'伞','cue':'拱顶连着弯柄'}})
        for name in ['blind.png','key.json']:
            path=self.dest/name
            original=path.read_bytes()
            path.write_bytes(original+b' ')
            with self.assertRaisesRegex(ValueError,'开轮'):
                review['reveal'](self.dest)
            path.write_bytes(original)
        self.assertFalse((self.dest/'compare.png').exists())

    def test_combination_requires_separate_first_clues_without_leaking_names(self):
        self.item={'draft':self.pic.name,'name':'组合练习','keep':['相接'],'combined':True}
        self.begin()
        blank=review['load'](self.dest/'answers.json')['A']
        self.assertNotIn('组合练习',str(blank))
        self.assertIn('second',blank)
        answer={'guess':'组合练习','cue':'上方圆弧'}
        self.write('answers.json',{'A':answer})
        with self.assertRaisesRegex(ValueError,'第二'):
            review['reveal'](self.dest)
        answer.update(second='上方圆弧',alternative='手袋',clear=False)
        self.write('answers.json',{'A':answer})
        with self.assertRaisesRegex(ValueError,'第二'):
            review['reveal'](self.dest)
        answer.update(second='右侧金环')
        self.write('answers.json',{'A':answer})
        review['reveal'](self.dest)
        row=review['load'](self.dest/'review.json')['A']
        row['features']['相接'].update(visible=True,evidence='金环贴上缘')
        self.assertEqual(self.result(row)['issues'],['原大仍有歧义'])

    def test_two_unknown_clues_record_uncertainty(self):
        self.item={'draft':self.pic.name,'name':'组合练习','keep':['相接'],'combined':True}
        self.begin()
        first={'guess':'组合练习','cue':'未知','second':'未知','alternative':'吊坠','clear':False}
        self.write('answers.json',{'A':first})
        review['reveal'](self.dest)
        row=review['load'](self.dest/'review.json')['A']
        row['features']['相接'].update(visible=True,evidence='放大后看到两块接在一起')
        self.assertEqual(self.result(row)['issues'],['原大仍有歧义'])

    def test_self_report_and_independent_report_are_distinct(self):
        self.assertEqual(self.result(self.first())['status'],'自评已记录')
        self.dest=self.dir/'external'
        review['start_entries']([self.item],self.dir,self.dest,independent=True)
        self.write('answers.json',{'A':{'guess':'伞','cue':'弧面与柄'}})
        review['reveal'](self.dest)
        row=review['load'](self.dest/'review.json')['A']
        for k,mark in row['features'].items():mark.update(visible=True,evidence='冠顶至伞沿 '+k)
        row['baseline'].update(regressed=False,evidence='柄与骨都在')
        self.assertEqual(self.result(row)['status'],'独立复核已记录')

    def test_other_subject_needs_its_own_brief(self):
        self.item={'draft':self.pic.name,'name':'自定义'}
        with self.assertRaisesRegex(ValueError,'keep'):self.begin()
        self.item['keep']=['伞杆接点']
        self.begin();self.write('answers.json',{'A':{'guess':'未知','cue':'中心模糊'}})
        review['reveal'](self.dest)
        row=review['load'](self.dest/'review.json')['A']
        self.assertNotIn('baseline',row)
        self.assertEqual(set(row['features']),{'伞杆接点'})

if __name__=='__main__':unittest.main()

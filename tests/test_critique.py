import contextlib
import io
import json
from pathlib import Path
import runpy
import tempfile
import unittest

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[1]
art = runpy.run_path(str(ROOT/'tools'/'critique.py'))
lib = runpy.run_path(str(ROOT/'tools'/'atlas.py'))


def blob(widths, offset=0):
    im=Image.new('RGBA',(16,16))
    for j,w in enumerate(widths):
        for x in range(8-w//2,8-w//2+w):im.putpixel((x,j+offset),((80,40,70,255),(180,100,60,255),(250,200,120,255))[j%3])
    return im


class Critique(unittest.TestCase):
    def test_subject_studies_keep_their_internal_openings(self):
        load=art['proof']['load']
        def image(name):
            return load(ROOT/lib['subject_card'](name)['study'])
        for name,card in lib['subjects']().items():
            if 'study' in card:
                self.assertEqual(image(name).size,(16,16),name)
        for name,count,area in [('长尾夹',1,26),('腰带扣',1,45),('日字扣',2,48),('吊盆',1,21)]:
            shape=art['proof']['split'](image(name))
            holes=ndi.binary_fill_holes(shape) ^ shape
            self.assertEqual((ndi.label(holes)[1],int(holes.sum())),(count,area),name)
        frame=art['proof']['split'](image('腰带扣'))
        self.assertEqual(frame[7,3:13].tolist(),[True]*8+[False]*2)
        self.assertEqual(frame[8,3:13].tolist(),[True]*7+[False]*3)
        frame[7:9,3:13]=False
        art['proof']['require_symmetry'](frame,7.5)
        for name,first in [('长尾夹',0),('日字扣',0),('花盆',0),('花槽',6),('盆栽仙人掌',8),('梨子',3),('桃子',3)]:
            self.assertFalse(art['inspect']([image(name)],axis=7.5,rows=(first,15))['items'][0]['colour']['unpaired_xy'],name)
        sling=art['proof']['split'](image('吊盆'))
        sling[5:8,5:11]=False
        art['proof']['require_symmetry'](sling,7.5)

    def test_shared_outlines_change_material_and_cut(self):
        def image(name):
            return art['proof']['load'](ROOT/lib['subject_card'](name)['study'])
        beads=[image(name) for name in ('珍珠','玻璃弹珠','木球')]
        self.assertEqual([r['relation'] for r in art['inspect'](beads)['pairs']],['same_shape']*3)
        for im in beads:
            mask=art['proof']['split'](im)
            art['proof']['require_symmetry'](mask,7.5)
            self.assertEqual(int(mask.sum()),112)
            self.assertFalse(np.array_equal(np.asarray(im),np.asarray(im)[:,::-1]))
        whole,cut=map(image,['苹果','苹果切片'])
        self.assertEqual(art['inspect']([whole,cut])['pairs'],[{'pair':'AB','relation':'same_shape'}])
        for im in (whole,cut):
            body=art['proof']['split'](im)
            body[:3]=False
            body[3,7:9]=False
            self.assertEqual(int(body.sum()),128)
            art['proof']['require_symmetry'](body,7.5)
        # Check the seed pair inside the core, excluding the shaded peel and transparent corners.
        seeds=np.asarray(cut.convert('L'))[8:10,4:12]<80
        np.testing.assert_array_equal(seeds,[[0,0,1,0,0,1,0,0],[0,1,1,0,0,1,1,0]])
        art['proof']['require_symmetry'](art['proof']['split'](image('橙子切片')),7.5)

    def test_surface_runs_stop_at_mask_and_transparency(self):
        for dx,dy in ((1,0),(0,1),(1,1),(-1,1)):
            image=Image.new('RGBA',(16,16))
            for k in range(6):
                image.putpixel((7+k*dx,2+k*dy),(50+k%2*140,40,80,255))
            regions=art['proof']['split'](image)
            item=art['inspect']([image],surface=regions)['items'][0]
            self.assertEqual(item['surface']['alternating_runs'],[[[7,2],[7+5*dx,2+5*dy]]])
            cut=regions.copy();cut[2+2*dy,7+2*dx]=False
            self.assertFalse(art['surface_profile'](image,regions,cut)['alternating_runs'])
            image.putpixel((7+2*dx,2+2*dy),(50,40,80,0))
            part=art['inspect']([image],surface=regions)['items'][0]
            self.assertFalse(part['surface']['alternating_runs'])
            self.assertEqual(part['surface']['clear'],1)
            self.assertNotIn('missing_body',part['flags'])

    def test_loupe_surfaces_are_independent_of_the_structural_mask(self):
        proof=art['proof']; load=proof['load']; split=proof['split']
        def half(name):
            part=load(ROOT/'examples/materials'/name)
            return proof['source'](proof['diagonal_half'](part,(0,15,15,0),'left'))
        rim=split(half('rim_half.txt')); lens=half('lens_half.txt')
        frame_file=ROOT/'examples/form/loupe.txt'  # 细柄透孔练习，保留原有杂色反例
        frame=load(frame_file); occupied=split(frame)
        np.testing.assert_array_equal(split(lens),ndi.binary_fill_holes(occupied) & ~occupied)
        np.testing.assert_array_equal(split(lens),ndi.binary_fill_holes(rim) & ~rim)
        self.assertFalse((rim & ~occupied).any())
        measured=art['inspect']([frame],surface=rim)['items'][0]['surface']
        self.assertEqual((measured['cells'],measured['colors'],len(measured['isolated'])),(53,8,20))
        self.assertIn([[6,9],[10,9]],measured['alternating_runs'])
        # Synthetic highlights: a lens can be entirely clear or have ink separate from its support.
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            output=Path(tmp)/'compare.png'; mask=Path(tmp)/'lens.png'; lens.save(mask)
            point=frame.copy(); point.putpixel((10,4),(190,230,250,255))
            probe=Path(tmp)/'probe.png'; point.save(probe)
            art['main']([str(frame_file),str(probe),'--surface',str(mask),'--body',str(frame_file),
                         '--axis-line','0','15','15','0','--require-diagonal','--joined','--out',str(output)])
            result=json.loads(output.with_suffix('.json').read_bytes())['items']
            self.assertEqual([r['surface']['clear'] for r in result],[37,36])
            self.assertEqual([r['surface']['visible'] for r in result],[0,1])
            self.assertEqual(result[1]['surface']['isolated'],[[10,4]])
            self.assertFalse(any(r['missing'] for r in result))
            with Image.open(output) as board:
                self.assertGreater(board.width,764)

    def test_selected_loupe_separates_glass_from_its_frame(self):
        plans=lib['workflow'](['放大镜','金锭','钢珠','玻璃弹珠','玻璃冷水壶'])['逐件']
        plan=plans[0]
        self.assertEqual(plan['练习稿'],'examples/materials/loupe_a6.txt')
        self.assertIn('--body examples/materials/loupe_a6_values.txt',plan['结构复检'])
        self.assertIn('examples/form/loupe.txt',plan['选形对照'])
        load=art['proof']['load']; split=art['proof']['split']
        draft=ROOT/plan['练习稿']; image=load(draft)
        body=split(load(ROOT/lib['subject_card']('放大镜')['surface_body']))
        rim=split(load(draft.with_name('loupe_a6_rim.txt')))
        lens=split(load(draft.with_name('loupe_a6_lens.txt')))
        np.testing.assert_array_equal(lens,ndi.binary_fill_holes(rim) & ~rim)
        np.testing.assert_array_equal(body,split(image) & ~lens)
        self.assertFalse((rim & ~body).any())
        item=art['inspect']([image],body=body,axis_line=(0,15,15,0),surface=rim)['items'][0]
        self.assertEqual(item['groups4'],1)
        self.assertFalse(item['colour']['unpaired_xy'])
        metal=item['surface']
        self.assertEqual((metal['cells'],metal['colors']),(60,4))
        self.assertFalse(metal['isolated'] or metal['alternating_runs'])
        glass=art['surface_profile'](image,split(image),lens)
        self.assertEqual((glass['cells'],glass['clear'],glass['visible']),(52,44,8))
        self.assertEqual(ndi.label(lens & split(image),np.ones((3,3)))[1],2)
        self.assertFalse((ndi.binary_dilation(rim) & lens & split(image)).any())

    def test_material_studies_resolve_from_workflow(self):
        plans=lib['workflow'](['放大镜','金锭','钢珠','玻璃弹珠','玻璃冷水壶'])['逐件']
        guide=(ROOT/'references/materials.md').read_text(encoding='utf8')
        for item in plans:
            self.assertIn('references/materials.md#',item['材质练习'])
            anchor=item['材质练习'].split('#')[-1].rstrip('。')
            self.assertIn('## '+anchor+'\n',guide)
        partial=lib['workflow'](['银框放大镜','不画放大镜，画手表'])['逐件']
        self.assertIn('材质练习',partial[0])
        self.assertNotIn('材质练习',partial[1])

    def test_arc_not_merely_mirrored(self):
        ball=blob([4,8,10,10,12,12,12,12,10,10,8,4])
        diamond=blob([2,4,6,8,10,12,12,10,8,6,4,2])
        result=art['inspect']([ball,diamond],axis=7.5,rounding='all')['items']
        self.assertFalse(any(k.startswith('tip:')for k in result[0]['flags']))
        self.assertTrue({'tip:bottom','tip:top'}<=set(result[1]['flags']))
        self.assertFalse(result[1]['colour']['unpaired_xy'])
        self.assertNotIn('tip:bottom',art['inspect']([diamond])['items'][0]['flags'])

    def test_real_rejection_profiles_and_control(self):
        for spans in ([4,6,8,10,12],[2,4,6,6,6],[2,4,6,8,8]):
            # The vials widen to eight cells above the five-row base.
            shape=blob(list(spans)+[max(8, max(spans))]*3+list(reversed(spans)))
            self.assertIn('tip:top',art['inspect']([shape],rounding='top')['items'][0]['flags'])
        round_clock=blob([4,8,10,12,12,12,12,12,12,10,8,4])
        self.assertNotIn('tip:bottom',art['inspect']([round_clock],rounding='bottom')['items'][0]['flags'])

    def test_body_separates_decoration(self):
        im=blob([4,8,10,12,12,12,12,10,8,4],2);mask=np.array(im.getchannel('A'))>0
        im.putpixel((10,0),(55,41,21,255))
        self.assertIn('asymmetry',art['inspect']([im],axis=7.5)['items'][0]['flags'])
        for args in ({'rows':(2,11)},{'body':mask}):
            self.assertNotIn('asymmetry',art['inspect']([im],axis=7.5,**args)['items'][0]['flags'])
        mask[0,2]=1
        self.assertEqual(art['inspect']([im],body=mask)['items'][0]['missing'],[[2,0]])
        with self.assertRaises(ValueError):art['inspect']([im],rows=(15,15))
        with self.assertRaises(ValueError):art['inspect']([im],axis=7.25)

    def test_candidate_check_catches_six_misaligned_clasps_and_keeps_board(self):
        # Reuse the actual six upper silhouettes. A has equal area on both sides.
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            folder=Path(tmp)
            files=[]
            for i in range(6):
                rows=['.XXX.......XXXX.' if i in (1,2,5) else '.XXX........XXX.',
                      'XXXXXXXXXXXXXXXX','X.XXXXXXXXXXXXXX' if i==0 else 'X..XXXXXXXXXXXXX',
                      'X.XX........XXXX' if i==0 else 'X..X........XXXX',
                      'XXXXXXXXXXXXXXX.', '.XXXXXXXXXXXXX..']+['.'*16]*10
                f=folder/f'{i}.txt'
                f.write_text('X = #345678\n---\n'+'\n'.join(rows),encoding='utf8')
                files.append(str(f))
            files.append(str(ROOT/'examples/fusion/rain_pin_study.txt'))
            out=folder/'clasps.png'
            with self.assertRaisesRegex(ValueError,'共轴.*A.*F'):
                art['main']([*files,'--axis','7.5','--rows','0','5','--require-symmetry','--out',str(out)])
            data=json.loads(out.with_suffix('.json').read_bytes())
            self.assertTrue(out.is_file())
            self.assertEqual(data['blocked_symmetry'],list('ABCDEF'))
            self.assertEqual([len(i['colour']['unpaired_xy']) for i in data['items']],[4,7,7,6,6,7,0])
            self.assertEqual(data['items'][0]['colour']['balance']['sides'],[36,36])

    def test_recolour_and_translation(self):
        im=blob([6]*6);moved=blob([6]*6,3);shift=moved.copy();shift.putpixel((0,0),(12,34,56,0))
        swap=moved.copy();swap.paste((43,233,155,255),(5,3,11,4));swap.paste((43,233,155,255),(5,6,11,7))
        changed=swap.copy();changed.putpixel((6,3),(25,30,42,255))
        pairs=art['inspect']([im,moved,swap,changed,shift])['pairs'];d={r['pair']:r['relation']for r in pairs}
        self.assertEqual(d['AB'],'same_pixels');self.assertEqual(d['AE'],'same_pixels')
        self.assertEqual(d['AC'],'recolour_only');self.assertEqual(d['AD'],'same_shape')
        with tempfile.TemporaryDirectory()as tmp,contextlib.redirect_stdout(io.StringIO()):
            p=Path(tmp);im.save(p/'a.png');swap.save(p/'b.png');changed.save(p/'c.png')
            for key,other in [('shapes','c'),('layouts','b')]:
                out=p/(key+'.png')
                with self.assertRaisesRegex(ValueError,'候选差异'):
                    art['main']([str(p/'a.png'),str(p/(other+'.png')),'--distinct-'+key,'--out',str(out)])
                self.assertTrue(out.exists());self.assertEqual(json.loads(out.with_suffix('.json').read_bytes())['blocked_pairs'],['AB'])
            art['main']([str(p/'a.png'),str(p/'c.png'),'--distinct-layouts','--out',str(p/'ok.png')])
            with self.assertRaisesRegex(ValueError,'新'):art['main']([str(p/'a.png'),'--out',str(p/'ok.png')])

    def test_highlights_are_observations_within_selected_rows(self):
        pic = art['proof']['load'](ROOT/'examples/polish/button_spots.txt')
        note = art['inspect']([pic],axis=7.5)['items'][0]
        self.assertEqual(note['colour']['highlights']['peak_under_holes_xy'],
                         [[5,9],[6,9],[9,9],[10,9]])
        self.assertNotIn('asymmetry',note['flags'])
        top = art['inspect']([pic],rows=(0,6))['items'][0]
        self.assertNotIn('highlights',top['colour'])

    def test_hue_competition_and_broken_lights(self):
        im=blob([12]*8)
        for j,c in enumerate(['red','lime','blue']):im.paste(c,(2+j*4,0,6+j*4,8))
        self.assertIn('competing_hues',art['inspect']([im])['items'][0]['flags'])
        im.paste('#333333',(2,0,14,8))
        self.assertNotIn('low_span',art['inspect']([im])['items'][0]['flags'])  # silhouette
        im.paste('#444444',(3,1,6,4))
        self.assertIn('low_span',art['inspect']([im])['items'][0]['flags'])
        for x in (3,10):im.paste('white',(x,2,x+2,4))
        self.assertIn('split_focus',art['inspect']([im])['items'][0]['flags'])


class Atlas(unittest.TestCase):
    def test_admission_and_dedup(self):
        pic=blob([6]*6);move=blob([6]*6,4);swap=pic.copy()
        for y in (0,3):swap.paste('lime',(5,y,11,y+1))
        a,b,c=(lib['signature'](im,'t:sample')for im in (pic,move,swap))
        self.assertEqual(a['digest'],b['digest']);self.assertNotEqual(a['digest'],c['digest'])
        self.assertEqual(a['layout'],c['layout']);self.assertEqual(a['outline'],c['outline'])
        for im in [Image.new('RGBA',(32,32)),Image.new('RGBA',(16,16),'blue'),blob([4]),blob([4]*2)]:
            self.assertIsNone(lib['signature'](im,'t:bad'))
        pic.putpixel((1,0),(0,0,0,100));self.assertIsNone(lib['signature'](pic,'t:bad'))
        for key in ('jar_overlay','tool/parts/rod','depth_gauge_01','test','mask_layer','image_underlay'):
            self.assertTrue(lib['SKIP'].search(key),key)

    def test_review_provenance_and_tiering(self):
        row={'name':'demo:orange','digest':'a','subject':'水果','outline':'aa'}
        data={'entries':[row,dict(row,name='demo:peel',digest='b')]}
        note=dict(digest='a',name='demo:orange',grade='精选',tags=['圆润'],observation='短弧',recheck='看底')
        self.assertEqual(lib['query'](data,'水果'),[])
        for bad in [dict(note,digest='stale'),dict(note,tags=[]),dict(note,grade='普通'),dict(note,observation='')]:
            with self.assertRaises(ValueError):lib['reviewed'](data,[bad])
        with self.assertRaises(ValueError):lib['reviewed'](data,[note,note])
        lib['reviewed'](data,[note]);self.assertEqual(lib['query'](data,'圆润'),[row]);self.assertEqual(lib['query'](data,'peel'),[])
        self.assertEqual(len(lib['query'](data,'水果',level='待审')),1)

    def test_blind_board_hides_labels_and_verifies_art(self):
        from zipfile import ZipFile
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);out=root/'blind.png';key=root/'reveal.json'
            pic=blob([4,6,8,8,6,4]);buf=io.BytesIO();pic.save(buf,format='PNG')
            row=dict(lib['signature'](pic,'mod:secret'),name='mod:secret',source=0)
            sources=[{'slug':'mod','filename':'local.jar','release':'R'}]
            with ZipFile(root/'mod.study.zip','w') as z:z.writestr('assets/mod/textures/item/secret.png',buf.getvalue())
            lib['sheet']([row],sources,root,out,blind_key=key)
            self.assertEqual(json.loads(key.read_bytes())['A']['name'],'mod:secret')
            self.assertNotIn(b'mod:secret',out.read_bytes())
            with self.assertRaises(ValueError):lib['sheet']([row],sources,root,out,blind_key=key)
            with self.assertRaisesRegex(ValueError,'不符'):
                lib['sheet']([dict(row,digest='wrong')],sources,root,root/'mismatch.png')
            self.assertFalse((root/'mismatch.png').exists())

    def test_full_index(self):
        d=lib['load']();n=d['counts'];rows=d['entries'];groups=d['groups']
        self.assertEqual(n['screened']-sum(n['excluded'].values()),len(rows))
        self.assertEqual(n['retained'],len({r['digest']for r in rows}));self.assertEqual(n['outlines'],len({r['outline']for r in rows}))
        self.assertEqual(n['sets'],len(groups));self.assertGreaterEqual(n['sets'],800);self.assertGreaterEqual(n['retained'],8000)
        visited=set()
        for topic,keys in groups:
            self.assertEqual(len(keys),8);self.assertEqual({rows[q]['subject'] for q in keys},{topic})
            self.assertGreaterEqual(len({rows[q]['outline'] for q in keys}),4)
            self.assertTrue(visited.isdisjoint(keys));visited.update(keys)
        self.assertEqual(len(visited),len(groups)*8)
        counts=lib['reviewed'](d,json.loads(lib['REVIEWS'].read_bytes())['items'])
        for level in lib['GRADES']:self.assertGreater(counts[level],0)
        for term in ['圆润','试剂','金属','玻璃','手帕']:
            self.assertEqual({lib['grade'](r) for r in lib['query'](d,term)},{'精选'})
        self.assertEqual(lib['query'](d,'nonexistent'),[])

if __name__=='__main__':unittest.main()

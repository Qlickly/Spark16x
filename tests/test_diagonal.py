import contextlib
import io
import json
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
practice=runpy.run_path(str(ROOT/'tools/practice.py'))
review=practice['review']
proof=practice['proof']
forms=ROOT/'examples/form'
axis=[0,15,15,0]
flags=['--axis','0','15','15','0','--require-diagonal','--joined']


class DiagonalTests(unittest.TestCase):
    def setUp(self):
        temp=TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.folder=Path(temp.name)

    def render(self,src,*args):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            proof['main']([str(src),*args,'--out',str(self.folder/'out')])
        return json.loads(out.getvalue())

    def submit(self,code,stem,transform=None):
        im=proof['load'](forms/(stem+'.txt'))
        if transform:im=transform(im)
        colors={pixel:chr(65+i) for i,pixel in enumerate(sorted({color for count,color in im.getcolors() if color[3]}))}
        palette=[f'{letter} = #%02X%02X%02X'%pixel[:3] for pixel,letter in colors.items()]
        lines=[''.join(colors.get(im.getpixel((x,y)),'.') for x in range(16)) for y in range(16)]
        (self.folder/(code+'.txt')).write_text('\n'.join([*palette,'---',*lines]),encoding='utf8')
        im.save(self.folder/(code+'.png'))

    def test_exact_half_from_either_side_on_both_slopes(self):
        for line,left,right in [([0,15,15,0],(3,10),(5,12)),([1,0,15,14],(3,4),(5,2)),
                               ([2,10,12,0],(3,7),(5,9))]:
            for side,point in [('left',left),('right',right)]:
                half=Image.new('RGBA',(16,16));half.putpixel(point,(200,30,60,255))
                sprite=proof['source'](proof['diagonal_half'](half,line,side))
                mask=proof['split'](sprite)
                self.assertEqual(set(map(tuple,proof['points'](mask))),{left,right})
                self.assertEqual(proof['require_diagonal'](mask,line)['side_counts'],[1,1])
                self.assertEqual(proof['diagonal_half'](half,line,side),proof['diagonal_half'](half,line[2:]+line[:2],side))

    def test_bad_axes_and_wrong_half_fail_before_export(self):
        source=self.folder/'half.txt'
        mask=np.zeros((16,16),bool);mask[3,10:13]=True
        source.write_text(proof['shape_text'](mask),encoding='utf8')
        for line in ([0,0,15,11],[0,0,0,0],[0,.5,10,10.5],[-1,0,3,4],[0,0,float('nan'),4]):
            with self.assertRaises(ValueError):proof['diagonal_line'](line)
        with self.assertRaisesRegex(ValueError,'另一半'):self.render(source,*flags,'--mirror-half','right')
        with self.assertRaisesRegex(ValueError,'斜轴'):self.render(source,'--require-diagonal')
        with self.assertRaisesRegex(ValueError,'严格斜轴'):self.render(source,*flags,'--require-symmetry')
        with self.assertRaisesRegex(ValueError,'平铺'):self.render(source,*flags,'--kind','tile')
        half=Image.new('RGBA',(16,16));half.putpixel((0,0),(255,255,255,255))
        with self.assertRaisesRegex(ValueError,'画布'):proof['diagonal_half'](half,[15,2,2,15],'left')
        self.assertFalse((self.folder/'out').exists())

    def test_half_export_and_lighting(self):
        source=forms/'loupe_half.txt';before=source.read_bytes()
        result=self.render(source,*flags,'--mirror-half','left')
        self.assertTrue(result['joined']);self.assertFalse(result['symmetry']['unpaired_xy'])
        self.assertEqual(sum(result['symmetry']['spans']),result['visible'])
        lock=self.folder/'out/loupe_half_shape.txt'
        self.render(forms/'loupe.txt',*flags,'--lock',str(lock),'--form')
        self.assertEqual(before,source.read_bytes())
        self.assertEqual(proof['load'](self.folder/'out/loupe.png').tobytes(),proof['load'](forms/'loupe.txt').tobytes())

    def test_symmetric_but_touching_only_at_a_corner(self):
        mask=np.zeros((16,16),bool);mask[4,11]=mask[5,10]=True
        self.assertEqual(proof['require_diagonal'](mask,axis)['spans'],[1,0,1])
        with self.assertRaisesRegex(ValueError,'角接'):proof['require_joined'](mask)
        mask[4,10]=True
        with self.assertRaisesRegex(ValueError,'未配对'):proof['require_diagonal'](mask,axis)
        mask[5,11]=True
        self.assertTrue(proof['require_joined'](mask))
        self.assertEqual(proof['require_diagonal'](mask,axis)['spans'],[1,2,1])

    def test_bad_join_is_located_in_a_lineup_and_anonymous_round(self):
        broken=self.folder/'anonymous.txt'
        mask=np.zeros((16,16),bool);mask[3,12]=mask[4,11]=True
        broken.write_text(proof['shape_text'](mask),encoding='utf8')
        sheet=self.folder/'audit.png'
        with self.assertRaisesRegex(ValueError,'连接.*B'),contextlib.redirect_stdout(io.StringIO()):
            review['critique']['main']([str(forms/'loupe.txt'),str(broken),'--axis-line',*map(str,axis),'--require-diagonal','--joined','--out',str(sheet)])
        report=json.loads(sheet.with_suffix('.json').read_bytes())
        self.assertIn('broken_joint',report['items'][1]['flags'])
        self.assertEqual(report['blocked_symmetry'],['B'])
        entry=dict(name='画笔',draft=broken.name,symmetric={'diagonal':axis,'joined':True})
        with self.assertRaisesRegex(ValueError,'角接'):
            review['start_entries']([entry],self.folder,self.folder/'round')
        self.assertFalse((self.folder/'round').exists())

    def test_studies_match_their_prompts(self):
        for code,stems in [('14',['loupe','paddle']),('15',['swirl','mic']),('16',['pencil','brush']),('17',['torch_off','torch_on'])]:
            for i,stem in enumerate(stems,1):self.submit(f'{code}-{i}',stem)
            answers=practice['check'](code,self.folder)
            for item in answers.values():self.assertTrue(item['共轴']['joined'])
        self.assertGreater(answers['17-2']['中心增量'],0)
        plan=proof['load'](forms/'brush_edges.txt')
        for stem in ('brush','brush_values'):
            im=proof['load'](forms/(stem+'.txt'))
            self.assertGreaterEqual(proof['check_edges'](im,proof['split'](im),plan,24)['min_gap'],24)

    def test_shape_and_width_cannot_be_replaced_by_different_colours(self):
        def fill(im):
            a=np.array(im);m=proof['split'](im)
            a[proof['ndimage'].binary_fill_holes(m)&~m]=(180,50,60,255)
            return Image.fromarray(a)
        self.submit('14-1','loupe');self.submit('14-2','loupe',fill)
        with self.assertRaisesRegex(ValueError,'剪影'):practice['check']('14',self.folder)
        self.submit('15-1','mic');self.submit('15-2','swirl')
        with self.assertRaisesRegex(ValueError,'过细'):practice['check']('15',self.folder)

    def test_feedback_variants_and_rejected_art(self):
        for name,stems in [('麦克风',['mic_returned','mic_second']),('铅笔',['pencil_returned','pencil_second']),
                           ('手电筒',['torch_off_returned','torch_on_returned','torch_off_second','torch_on_second']),
                           ('乒乓球拍',['paddle_returned']),('放大镜',['loupe_returned']),('画笔',['brush_returned'])]:
            for stem in stems:
                with self.subTest(stem=stem),self.assertRaisesRegex(ValueError,'退稿'):
                    review['preflight'](proof['load'](forms/(stem+'.txt')),review['subject_card'](name))
        for name,kind,why in [('mic_second','mic','过细|边缘'),('paddle_returned','paddle','短柄'),('torch_off_second','torch_off','边缘')]:
            im=proof['load'](forms/(name+'.txt'))
            with self.assertRaisesRegex(ValueError,why):practice['check_profile'](im,proof['split'](im),kind)

    def test_same_outline_lost_glass_rim_and_nib_notch(self):
        for stem,point,why in [('torch_off',(14,4),'镜圈'),('torch_off',(11,4),'玻璃'),('pencil',(12,3),'木楔|笔尖')]:
            im=proof['load'](forms/(stem+'.txt'))
            im.putpixel(point,im.getpixel((13,4)) if point==(14,4) else (26,22,32,255))
            with self.subTest(point=point),self.assertRaisesRegex(ValueError,why):
                practice['check_profile'](im,proof['split'](im),stem)

    def test_feedback_stage_and_short_handle_remain_in_the_skill(self):
        instructions=(ROOT/'SKILL.md').read_text(encoding='utf8')
        for term in ('AskUserQuestion','局部修改','暂留待审','乒乓球拍一定画短柄'):
            self.assertIn(term,instructions)
        self.assertIn('短柄',review['subject_card']('乒乓球拍')['draw'])

    def test_light_cannot_drift_or_recolour_the_grip(self):
        def wrong(im):
            im.putpixel((11,4),(19,19,19,255));return im
        def outside(im):
            im.putpixel((4,11),(255,20,10,255));return im
        self.submit('17-1','torch_off')
        for change,expect in [(wrong,'灯芯'),(outside,'超出')]:
            self.submit('17-2','torch_on',change)
            with self.assertRaisesRegex(ValueError,expect):practice['check']('17',self.folder)

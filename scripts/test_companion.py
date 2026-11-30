"""Exercise optional media paths with the real, opt-in case; no online services."""
import base64
import gzip
import hashlib
import json
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / 'examples/xiaoqin'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def run(script, *args, ok=True):
    result = subprocess.run([sys.executable, '-X', 'utf8', str(ROOT / 'scripts' / script), *map(str, args)],
                            capture_output=True, encoding='utf-8', errors='replace')
    if (result.returncode == 0) != ok:
        raise AssertionError(result.stdout + result.stderr)
    return result


class CompanionTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.r = Path(self.temp.name) / '我的相册'
        shutil.copytree(CASE, self.r)
        self.m = read(self.r / 'manifest.json')
        self.site = self.r / 'publish' / 'v1'

    def build(self, ok=True):
        (self.r / 'manifest.json').write_text(json.dumps(self.m, ensure_ascii=False), encoding='utf-8')
        result = run('album.py', 'build', '--project', self.r, '--output', self.site, ok=ok)
        if not ok:
            self.assertFalse(self.site.exists(), result.stderr)
            return
        page = (self.site / 'index.html').read_text(encoding='utf-8')
        return json.JSONDecoder().raw_decode(page.split('const DATA=', 1)[1])[0]

    def test_real_case_with_frames_and_model(self):
        c = self.build()['companion']
        action, = c['actions']
        self.assertEqual(action['durations_ms'], [140, 140, 140, 280])
        with Image.open(self.site / action['src']) as im:
            self.assertEqual((im.size, im.n_frames, im.mode), ((192, 208), 4, 'RGBA'))
            for i, duration in enumerate(action['durations_ms']):
                im.seek(i); im.load(); self.assertEqual(im.info['duration'], duration)
        model = c['model']; folder = (self.site / model['viewer']).parent
        encoded = sorted((folder / 'parts').glob('*.js'))
        self.assertGreater(len(encoded), 1)
        packed = b''.join(base64.b64decode(f.read_text('ascii').split('"')[1], validate=True) for f in encoded)
        self.assertEqual(gzip.decompress(packed), (self.r / self.m['companion']['model']).read_bytes())
        self.assertFalse((self.site / 'design').exists())
        self.assertFalse(list(self.site.rglob('*.glb')))
        run('album.py', 'verify', '--folder', self.site)
        encoded[0].write_bytes(encoded[1].read_bytes())  # file still exists, contents no longer match
        run('album.py', 'verify', '--folder', self.site, ok=False)

    def test_preencoded_animation_only(self):
        self.m['companion'] = {'actions': [{'id':'wave', 'title':'<挥手>', 'animation':'actions/waving-hd.gif'}]}
        c = self.build()['companion']; action, = c['actions']
        self.assertFalse(c.get('model')); self.assertFalse((self.site / 'companion/model').exists())
        self.assertEqual((self.site / action['src']).read_bytes(), (self.r / 'actions/waving-hd.gif').read_bytes())
        self.assertEqual(action['frames'], 4)
        with Image.open(self.site / action['poster']) as im: self.assertEqual(im.size, (479, 719))
        (self.site / action['poster']).unlink(); run('album.py','verify','--folder',self.site,ok=False)

    def test_bad_action_does_not_publish(self):
        a = self.m['companion']['actions'][0]; del self.m['companion']['model']
        for changes in ({'durations_ms':[140]}, {'id':'../outside'}, {'frames':['actions/waving/00.png']*4},
                        {'animation':'actions/waving-hd.webp'}, {'frames':['../escape.png']*4}):
            self.m['companion']['actions'] = [a | changes]; self.build(ok=False)
        self.m['companion']['actions'] = [{'id':'still','title':'静帧','animation':'actions/waving-hd-still.webp'}]
        self.build(ok=False)

    def test_model_only_and_bad_model(self):
        glb = self.r / self.m['companion']['model']; orig = glb.read_bytes(); del self.m['companion']['actions']
        glb.write_bytes(b'not a model'); self.build(ok=False)
        # Valid container with a texture left outside the GLB is not an offline deliverable.
        size = struct.unpack_from('<I', orig, 12)[0]; j = json.loads(orig[20:20+size]); j['images'][0]['uri']='elsewhere.png'
        chunk=json.dumps(j).encode(); chunk+=b' '*(-len(chunk)%4); rest=orig[20+size:]
        glb.write_bytes(struct.pack('<4sIIII', b'glTF', 2, 20+len(chunk)+len(rest), len(chunk), 0x4e4f534a)+chunk+rest)
        self.build(ok=False)
        glb.write_bytes(orig); c = self.build()['companion']; self.assertFalse(c['actions']); self.assertTrue(c['model'])

    def test_strip_to_transparent_frames(self):
        target = self.r/'derived/wave'
        run('sprite_strip.py','--project',self.r,'--strip','actions/waving-strip.png','--count','4','--output','derived/wave')
        for i in range(4):
            with Image.open(target/f'{i:02}.png') as im:
                self.assertEqual(im.size, (192,208)); self.assertEqual(im.getchannel('A').getextrema(), (0,255))
        run('sprite_strip.py','--project',self.r,'--strip','actions/waving-strip.png','--count','4','--output','derived/wave',ok=False)
        run('sprite_strip.py','--project',self.r,'--strip','actions/waving-strip.png','--count','4','--output','../outside',ok=False)

    def test_standalone_panel_preserves_custom_website(self):
        cfg = {'companion': {'actions':[{'id':'wav','title':'挥手','animation':'actions/waving-hd.webp'}]}}
        (self.r/'panel.json').write_text(json.dumps(cfg),encoding='utf-8')
        (self.r/'manifest.json').unlink()  # no photo inventory or style approvals required for a side page
        old = self.r/'publish'/'旧网页'/'index.html'; old.parent.mkdir(parents=True)
        message = '<p>我们写给你的留言</p>'.encode(); old.write_bytes(message)
        panel = old.parent/'birthday-extra'
        run('album.py','companion','--project',self.r,'--config','panel.json','--output',panel)
        self.assertEqual(old.read_bytes(),message); self.assertFalse((panel/'originals').exists())
        html=(panel/'index.html').read_text(encoding='utf-8');self.assertNotIn('__ALBUM_DATA__',html)
        self.assertNotIn('小秦',html);self.assertIn('companion/player.js',html)
        run('album.py','verify','--folder',panel)
        run('album.py','companion','--project',self.r,'--config','panel.json','--output',panel,ok=False)
        run('album.py','companion','--project',self.r,'--config','panel.json','--output',self.r.parent/'outside',ok=False)
        self.assertEqual(old.read_bytes(),message)

    def test_plain_album_uses_only_its_own_name(self):
        del self.m['companion']; self.m['name']='A & 小洛'
        data = self.build(); html=(self.site/'index.html').read_text(encoding='utf-8')
        self.assertNotIn('companion',data); self.assertFalse((self.site/'companion').exists())
        self.assertIn('<div class="seal">洛</div>',html); self.assertIn('<b>洛</b>',html)
        self.assertNotIn('秦',html); self.assertNotIn('happybirthdayxiaoqin',html)
        # A textContent assignment must get the real &, not a literal HTML entity.
        self.assertIn(json.dumps(self.m['name'],ensure_ascii=False),html)

    def test_case_integrity(self):
        for item in read(self.r/'sources.json')['assets']:
            f = self.r/item['file']; self.assertEqual(hashlib.sha256(f.read_bytes()).hexdigest(), item['sha256'], str(f))


if __name__ == '__main__':
    unittest.main()

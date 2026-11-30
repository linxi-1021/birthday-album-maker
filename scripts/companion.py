"""Optional, offline 3D model and 2D actions for the birthday album builder."""
import base64
import gzip
import hashlib
import json
import re
import shutil
import struct
import tempfile
from pathlib import Path, PurePosixPath, PureWindowsPath

from PIL import Image

ASSETS = Path(__file__).resolve().parents[1] / 'assets/companion'
PART_BYTES = 384 * 1024
PART_PREFIX, PART_SUFFIX = b'window.ALBUM_MODEL_PART("', b'");\n'
RUNTIME = ('index.html', 'viewer.bundle.js', 'THREE-LICENSE.txt')


def relative(root, name):
    """All declared assets are local files under the selected project/release."""
    if not isinstance(name, str) or not name or '\\' in name or ':' in name or PureWindowsPath(name).drive or PurePosixPath(name).is_absolute() or '..' in PurePosixPath(name).parts:
        raise ValueError(f'Expected a project-relative path: {name!r}')
    p = (root / name).resolve()
    if not p.is_relative_to(root.resolve()) or p == root.resolve():
        raise ValueError(f'Path outside project: {name}')
    return p


def inspect_glb(path):
    if path.suffix.lower() != '.glb':
        raise ValueError('Export a self-contained glTF 2.0 binary (.glb)')
    length = path.stat().st_size
    with path.open('rb') as f:
        header = f.read(20)
        if len(header) != 20:
            raise ValueError('Truncated GLB')
        magic, version, total, json_size, tag = struct.unpack('<4sIIII', header)
        if (magic, version, total, tag) != (b'glTF', 2, length, 0x4e4f534a) or not 0 < json_size <= length-20:
            raise ValueError('Invalid GLB header or length')
        doc = json.loads(f.read(json_size))
        if doc.get('asset', {}).get('version') != '2.0' or not doc.get('scenes') or not doc.get('meshes'):
            raise ValueError('Need a glTF 2.0 scene with meshes')
        for r in doc.get('buffers', []) + doc.get('images', []):
            if 'uri' in r and not r['uri'].startswith('data:'):
                raise ValueError(f'External GLB resource: {r["uri"]}; pack textures and buffers before export')
        # The bundled loader has no optional external mesh/texture decoders.
        codecs = {'KHR_draco_mesh_compression', 'EXT_meshopt_compression', 'KHR_meshopt_compression', 'KHR_texture_basisu'}
        if codecs.intersection(doc.get('extensionsUsed', []) + doc.get('extensionsRequired', [])):
            raise ValueError('Re-export without Draco, meshopt or KTX2/Basis; use embedded PNG/JPEG textures')
        for buf in doc.get('buffers', []):
            if 'uri' not in buf:
                bh = f.read(8)
                if len(bh) != 8:
                    raise ValueError('Missing GLB binary chunk')
                size, kind = struct.unpack('<II', bh)
                if kind != 0x004e4942 or not 0 < buf['byteLength'] <= size <= length - f.tell():
                    raise ValueError('Invalid GLB binary chunk')
                break


def pack_model(source, folder):
    inspect_glb(source)
    folder.mkdir(parents=True)
    for name in RUNTIME:
        shutil.copyfile(ASSETS / 'model' / name, folder / name)
    (folder / 'parts').mkdir()
    sha = hashlib.sha256(); n = 0
    # Gzip once, then split the stream. Classic local scripts work on file:// without fetch/CORS.
    with tempfile.TemporaryFile() as tmp:
        with source.open('rb') as f, gzip.GzipFile(fileobj=tmp, mode='wb', mtime=0, compresslevel=6) as gz:
            while chunk := f.read(1024 * 1024):
                sha.update(chunk); gz.write(chunk)
        tmp.seek(0)
        while chunk := tmp.read(PART_BYTES):
            (folder/'parts'/f'{n:04d}.js').write_bytes(PART_PREFIX + base64.b64encode(chunk) + PART_SUFFIX)
            n += 1
    cfg = {'parts': n, 'bytes': source.stat().st_size, 'sha256': sha.hexdigest()}
    (folder/'config.js').write_text('window.ALBUM_MODEL='+json.dumps(cfg)+';\n', encoding='ascii')
    return {'viewer': 'companion/model/index.html', **cfg}


def verify_model(folder, entry):
    model = relative(folder, entry['viewer']).parent
    for name in RUNTIME:
        if not (model/name).is_file():
            raise ValueError('Missing viewer resource: '+name)
    cfg = (model/'config.js').read_text('ascii').strip()
    prefix = 'window.ALBUM_MODEL='
    if not cfg.startswith(prefix) or not cfg.endswith(';'):
        raise ValueError('Invalid model configuration')
    meta = json.loads(cfg[len(prefix):-1])
    if meta != {k: entry[k] for k in ('bytes','sha256','parts')}:
        raise ValueError('Model metadata mismatch')
    sha = hashlib.sha256(); length = 0
    with tempfile.TemporaryFile() as tmp:
        for i in range(meta['parts']):
            part = (model/'parts'/f'{i:04d}.js').read_bytes()
            if not part.startswith(PART_PREFIX) or not part.endswith(PART_SUFFIX):
                raise ValueError(f'Invalid model part: {i}')
            tmp.write(base64.b64decode(part[len(PART_PREFIX):-len(PART_SUFFIX)], validate=True))
        tmp.seek(0)
        with gzip.GzipFile(fileobj=tmp, mode='rb') as gz:
            while chunk := gz.read(1024 * 1024):
                sha.update(chunk); length += len(chunk)
    if (length, sha.hexdigest()) != (meta['bytes'], meta['sha256']):
        raise ValueError('Assembled model differs from source')


def inspect_animation(path):
    with Image.open(path) as im:
        kind = im.format
        if kind not in ('GIF', 'WEBP') or getattr(im, 'n_frames', 1) < 2:
            raise ValueError('Need an actual animated WebP or GIF, not a still image')
        timing = []; seen = set()
        for i in range(im.n_frames):
            im.seek(i); frame = im.convert('RGBA'); seen.add(hashlib.sha256(frame.tobytes()).digest())
            if i == 0:
                poster = frame.copy()
            timing.append(im.info.get('duration', 0))
        if len(seen) < 2 or any(not isinstance(ms,int) or ms <= 0 for ms in timing):
            raise ValueError('Need distinct poses and positive frame durations')
        return kind.lower(), poster, timing


def pack_action(project, dest, item):
    ident = item['id']; title = item['title']
    if not isinstance(ident,str) or not re.fullmatch('[a-z0-9][a-z0-9-]{0,63}', ident) or not isinstance(title,str) or not title.strip():
        raise ValueError('An action needs a lowercase id and a display title')
    if ('frames' in item) == ('animation' in item):
        raise ValueError('Choose frames + durations_ms OR one finished animation')
    if 'animation' in item:
        if 'durations_ms' in item:
            raise ValueError('For a finished animation, timing is read from the file')
        source = relative(project,item['animation']); kind, poster, timing = inspect_animation(source)
        anim = dest/f'{ident}.{kind}'; shutil.copyfile(source, anim)
    else:
        names, timing = item['frames'], item.get('durations_ms')
        if not isinstance(names,list) or len(names)<2 or not isinstance(timing,list) or len(timing)!=len(names) or any(type(t) is not int or not 1 <= t <= 0xffffff for t in timing):
            raise ValueError('Each frame needs a positive WebP duration in milliseconds')
        frames = []
        for name in names:
            with Image.open(relative(project,name)) as im:
                if getattr(im,'n_frames',1) != 1:
                    raise ValueError('Use single transparent source frames')
                frame = im.convert('RGBA')
            lo, hi = frame.getchannel('A').getextrema()
            if lo != 0 or hi == 0 or (frames and frames[0].size != frame.size):
                raise ValueError('Frame sizes must match, with visible art and transparent background')
            frames.append(frame)
        anim = dest/f'{ident}.webp'
        frames[0].save(anim, 'WEBP', save_all=True, append_images=frames[1:], duration=timing, loop=0, lossless=True, method=4)
        _, poster, actual = inspect_animation(anim)
        if actual != timing:
            raise ValueError('Encoder merged duplicate poses; combine their hold times explicitly')
    still = dest/f'{ident}-poster.webp'; poster.save(still, 'WEBP', lossless=True)
    return {'id': ident, 'title': title, 'src': 'companion/actions/'+anim.name,
            'poster': 'companion/actions/'+still.name, 'frames': len(timing), 'durations_ms': timing}


def build(project, output, cfg):
    if not isinstance(cfg, dict) or not (cfg.get('model') or cfg.get('actions')):
        raise ValueError('companion must include a model or actions; otherwise omit it')
    folder = output/'companion'; folder.mkdir()
    for name in ('player.js','player.css'):
        shutil.copyfile(ASSETS/name, folder/name)
    data = {'actions': []}
    if 'model' in cfg:
        data['model'] = pack_model(relative(project, cfg['model']), folder/'model')
    items = cfg.get('actions', [])
    if not isinstance(items, list):
        raise ValueError('actions must be a list')
    if items:
        dest = folder/'actions'; dest.mkdir(); ids = [item['id'] for item in items]
        if len(set(ids)) != len(ids) or any(key + '-poster' in ids for key in ids):
            raise ValueError('Action ids or poster filenames collide')
        for item in items:
            data['actions'].append(pack_action(project, dest, item))
    return data


def verify(folder, cfg):
    for name in ('companion/player.js','companion/player.css'):
        if not (folder/name).is_file(): raise ValueError('Missing companion player: '+name)
    if 'model' in cfg:
        verify_model(folder, cfg['model'])
    for item in cfg['actions']:
        _, _, timing = inspect_animation(relative(folder,item['src']))
        if len(timing)!=item['frames'] or timing!=item['durations_ms']:
            raise ValueError('Published animation timing mismatch: '+item['id'])
        with Image.open(relative(folder,item['poster'])) as im:
            im.verify()

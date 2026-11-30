"""Local birthday album pipeline. Python 3.10+, Pillow; QR also needs OpenCV."""
import argparse, hashlib, html, json, re, shutil, tempfile
from pathlib import Path
import companion
from PIL import Image, ImageOps, ImageDraw

SKILL = Path(__file__).resolve().parents[1]
IMAGE_EXT = {'.jpg', '.jpeg', '.png', '.webp', '.bmp', '.tif', '.tiff'}
VIDEO_EXT = {'.mp4', '.webm', '.mov', '.m4v'}

def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))

def write(path, obj):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_name(path.name+'.tmp')
    temp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')
    temp.replace(path)

def script_json(value):
    return json.dumps(value,ensure_ascii=False).replace('<',chr(92)+'u003c')

def resolve(root, rel):
    path = (root / rel).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError('Path escapes project: ' + str(rel))
    return path

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def inside_project(project, path):
    root=Path(project).resolve();path=Path(path).resolve()
    if path==root or not path.is_relative_to(root):
        raise ValueError('All outputs must be inside the project root: '+str(path))
    return path

def init(args):
    source, project = Path(args.source).resolve(), Path(args.project).resolve()
    if not source.is_dir():
        raise ValueError('Source folder missing')
    if project.exists():
        raise ValueError('Choose a new project folder; existing projects are resumed, not reset')
    if source == project:
        raise ValueError('Project must be separate from source')
    project.mkdir(parents=True)
    for folder in ['originals', 'generated/comic', 'generated/chibi', 'generated/line',
                   'stickers', 'ip', 'prompts', 'previews', 'reports', 'qr']:
        (project / folder).mkdir(parents=True)
    rows, videos, excluded, seen = [], [], [], {}
    candidates = sorted(p for p in source.rglob('*') if p.is_file()
                        and p.suffix.lower() in IMAGE_EXT | VIDEO_EXT
                        and not p.resolve().is_relative_to(project))
    for f in candidates:
        sha = digest(f)
        if sha in seen:
            excluded.append({'source': str(f), 'reason': 'duplicate', 'same_as': seen[sha]})
            continue
        seen[sha] = str(f)
        if f.suffix.lower() in IMAGE_EXT:
            try:
                with Image.open(f) as im:
                    im.verify()
                with Image.open(f) as im:
                    size = im.size
            except Exception as error:
                excluded.append({'source': str(f), 'reason': str(error)})
                continue
            number = f'{len(rows)+1:03d}'
            rel = 'originals/' + number + f.suffix.lower()
            shutil.copy2(f, project / rel)
            rows.append({'id': number, 'name': number + '_照片', 'source': str(f),
                         'sha256': sha, 'size': size, 'original': rel,
                         'subject': '', 'subject_confirmed': False,
                         'comic': None, 'chibi': None, 'line': None, 'status': 'pending'})
        else:
            rel = f'originals/video-{len(videos)+1:03d}' + f.suffix.lower()
            shutil.copy2(f, project / rel)
            videos.append(rel)
    if args.ip == '小米':
        for f in (SKILL / 'assets/default-ip').glob('*.webp'):
            shutil.copy2(f, project / 'ip' / f.name)
        shutil.copy2(SKILL / 'assets/default-ip/sources.json', project / 'ip/sources.json')
    config = {'name': args.name, 'ip_name': args.ip, 'rows': rows, 'stickers': [],
              'videos': videos, 'ip_files': [f'ip/{f.name}' for f in sorted((project/'ip').glob('*.webp'))],
              'excluded': excluded, 'source_folder': str(source), 'sample_approved': False,
              'publish_url': None}
    write(project / 'manifest.json', config)
    # Paginated contact sheets keep identifiers readable even for large folders.
    for page in range((len(rows)+23)//24):
        sheet = Image.new('RGB', (1000, 6*180), '#fff9ee')
        draw = ImageDraw.Draw(sheet)
        for slot, row in enumerate(rows[page*24:(page+1)*24]):
            image = ImageOps.exif_transpose(Image.open(project/row['original'])).convert('RGB')
            image.thumbnail((230, 145))
            x, y = (slot % 4)*250, (slot//4)*180
            sheet.paste(image, (x+(250-image.width)//2, y))
            draw.text((x+10, y+150), row['id'], fill='#494337')
        sheet.save(project / f'previews/contact-{page+1:02d}.webp', 'WEBP', quality=85)
    print(json.dumps({'project': str(project), 'photos': len(rows), 'videos': len(videos),
                      'excluded': len(excluded)}, ensure_ascii=False))

def build(args):
    project, output = Path(args.project).resolve(), Path(args.output).resolve()
    inside_project(project,output)
    manifest = read(project/'manifest.json')
    if output.exists():
        raise ValueError('Output exists; use a new folder to preserve previous release')
    # Stage first: a bad model or frame must not leave a half-published site.
    with tempfile.TemporaryDirectory(dir=project) as tmp:
        stage = Path(tmp)/'site'
        report = make_site(args, project, stage, manifest)
        verify_folder(stage)
        output.parent.mkdir(parents=True, exist_ok=True)
        if output.exists(): raise ValueError('Output already exists')
        stage.rename(output)
    write(project/'reports/release.json',{'output':str(output),'files':report,
          'total_bytes':sum(x['bytes'] for x in report),'mode':args.mode})
    safe_name=re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', manifest['name']).strip(' .') or '寿星'
    instructions=output.parent/(safe_name+'生日网页_上传说明.txt')
    if instructions.exists():
        instructions=output.parent/(output.name+'_上传说明.txt')
    text=(f'生日网页：{manifest["name"]}\n发布包：{output}\n装饰IP：{manifest["ip_name"]}\n\n'
          '1. 本地检查：打开发布包最外层的 index.html，检查图片、画风切换、四版对照和蜡烛。\n'
          '2. 上传：选择支持静态网站的托管服务，例如 https://app.netlify.com/drop 。登录后将整个发布包文件夹拖入上传区域。\n'
          '3. 保持文件名和目录结构；不能只上传 index.html，也不要上传制作目录中的提示词、备份和原始素材全集。\n'
          '4. 平台上传限制可能变化，上传前查看当前提示；大视频按限制压缩或另行托管。\n'
          '5. 发布后复制真实 HTTPS 网址，用手机检查图片、页面按钮和视频，确认没有缺图。\n'
          '6. 将网址交给本 skill 制作与网页同款IP形状的二维码，并保留普通二维码备用版。\n\n'
          '状态：当前只生成本地发布包；此说明文件不代表已公开发布或已生成二维码。\n'
          '更新原Netlify项目：进入原项目Deploys页面，在底部手动部署区上传整个新版文件夹。原网址不变时二维码无需更换。\n'
          '上传后，持有网址的人通常可访问包中的照片、视频与生成图。请确认愿意分享后再上传。\n')
    instructions.write_text(text,encoding='utf-8')
    print('Release built: '+str(output))
    print('Upload instructions: '+str(instructions))

def make_site(args, project, output, manifest):
    if not manifest['rows']:
        raise ValueError('No photos')
    if not manifest.get('sample_approved'):
        raise ValueError('Approve representative style samples before building')
    if not manifest.get('ip_files'):
        raise ValueError('IP decoration assets missing')
    paths, kinds = set(), {}
    for row in manifest['rows']:
        if not row.get('subject_confirmed') or not row.get('subject'):
            raise ValueError('Subject not confirmed: '+row['id'])
        for key in ['original','comic','chibi','line']:
            if not row.get(key):
                raise ValueError('Missing '+key+' for '+row['id'])
            paths.add(row[key]); kinds[row[key]] = key
    for s in manifest['stickers']:
        paths.add(s['src']); kinds[s['src']] = 'sticker'
    for s in manifest['ip_files']:
        paths.add(s); kinds[s] = 'ip'
    paths.update(manifest['videos'])
    for rel in paths:
        if not resolve(project, rel).is_file():
            raise ValueError('Missing file: '+rel)
    if 'companion' in manifest and any(Path(rel).parts[0].lower()=='companion' for rel in paths):
        raise ValueError('The companion/ release directory is reserved; store sources in model/ or actions/')
    output.mkdir(parents=True)
    mapping, report = {}, []
    for rel in sorted(paths):
        f = resolve(project, rel)
        if f.suffix.lower() in IMAGE_EXT:
            image = ImageOps.exif_transpose(Image.open(f))
            kind = kinds.get(rel, 'original')
            limit = {'ip':160, 'sticker':384, 'original':1200}.get(kind,1024)
            if args.mode=='lightweight':
                image.thumbnail((limit,limit),Image.Resampling.LANCZOS)
            image = image.convert('RGBA' if 'A' in image.getbands() else 'RGB')
            new = Path(rel).with_suffix('.webp').as_posix()
            out = resolve(output, new); out.parent.mkdir(parents=True,exist_ok=True)
            image.save(out,'WEBP',quality=85 if args.mode=='webp-only' else 82,method=4)
        else:
            new = Path(rel).as_posix(); out=resolve(output,new)
            out.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,out)
        mapping[rel]=new
        report.append({'file':new,'source_bytes':f.stat().st_size,'bytes':out.stat().st_size})
    data = {'rows':[{k:(mapping[r[k]] if k in ['original','comic','chibi','line'] else r[k])
                    for k in ['name','original','comic','chibi','line']} | {'reference':False}
                   for r in manifest['rows']],
            'stickers':[{'src':mapping[s['src']],'title':s['title']} for s in manifest['stickers']],
            'videos':[mapping[v] for v in manifest['videos']]}
    if 'companion' in manifest:
        data['companion'] = companion.build(project, output, manifest['companion'])
        for f in sorted((output/'companion').rglob('*')):
            if f.is_file(): report.append({'file':f.relative_to(output).as_posix(), 'bytes':f.stat().st_size})
    template=(SKILL/'assets/birthday-template.html').read_text(encoding='utf-8')
    extra = 'companion' in data
    template = template.replace('__COMPANION_NAV__', '<a href="#companion">手办与动作</a>' if extra else '')
    template = template.replace('__COMPANION_SECTION__', (companion.ASSETS/'section.html').read_text(encoding='utf-8') if extra else '')
    template = template.replace('__COMPANION_HEAD__', '<link rel="stylesheet" href="companion/player.css"><script defer src="companion/player.js"></script>' if extra else '')
    name = manifest['name'].strip()
    seal = name[-1] if name and '\u3400' <= name[-1] <= '\u9fff' else (name[0].upper() if name and name[0].isalpha() else '礼')
    template = template.replace('__GIFT_SEAL__', html.escape(seal)).replace('__PERSON_NAME_JSON__', script_json(manifest['name']))
    template=template.replace('__PERSON_NAME__',html.escape(manifest['name'],quote=True))
    template=template.replace('__ALBUM_DATA__',script_json(data))
    template=template.replace('__IP_FILES__',script_json([mapping[v] for v in manifest['ip_files']]))
    template=template.replace('__HERO_SRC__',html.escape(data['rows'][0]['chibi'],quote=True))
    (output/'index.html').write_text(template,encoding='utf-8')
    return report

def build_panel(args):
    # Side page for a bespoke album (or for a model/animation with no photos).
    project = Path(args.project).resolve(); output = inside_project(project,args.output)
    settings = read(companion.relative(project,args.config))
    if output.exists(): raise ValueError('Panel output exists; choose a new directory')
    with tempfile.TemporaryDirectory(dir=project) as tmp:
        stage = Path(tmp)/'site'; stage.mkdir()
        data = {'companion':companion.build(project,stage,settings['companion'])}
        page = (companion.ASSETS/'panel-page.html').read_text(encoding='utf-8')
        section = (companion.ASSETS/'section.html').read_text(encoding='utf-8')
        (stage/'index.html').write_text(page.replace('__COMPANION_SECTION__',section).replace('__ALBUM_DATA__',script_json(data)),encoding='utf-8')
        verify_folder(stage)
        output.parent.mkdir(parents=True,exist_ok=True)
        if output.exists(): raise ValueError('Panel output exists')
        stage.rename(output)
    print('Companion side page built (existing pages untouched): '+str(output))

def verify_folder(folder):
    text=(folder/'index.html').read_text(encoding='utf-8')
    if re.search(r'__(PERSON_NAME|PERSON_NAME_JSON|GIFT_SEAL|ALBUM_DATA|IP_FILES|HERO_SRC|COMPANION_HEAD|COMPANION_SECTION|COMPANION_NAV)__',text):
        raise ValueError('Unresolved template token')
    start=text.index('const DATA=')+len('const DATA=')
    data,_=json.JSONDecoder().raw_decode(text[start:])
    if re.search(r'<html\b[^>]*\sdata-album-page="companion"',text[:1024],re.I):
        companion.verify(folder,data['companion'])
        print('Local companion assets verified')
        return
    paths=[r[k] for r in data['rows'] for k in ['original','comic','chibi','line']]
    paths += [s['src'] for s in data['stickers']]+data['videos']
    paths += json.loads(re.search(r'const remyFiles=(\[[\s\S]*?\]);',text)[1])
    paths += re.findall(r'<img[^>]+src="([^"]+)"',text)
    for rel in paths:
        if not resolve(folder,html.unescape(rel)).is_file():
            raise ValueError('Broken reference: '+rel)
    if 'companion' in data:
        companion.verify(folder, data['companion'])
    print('Local asset references verified: '+str(len(paths)))

def qr(args):
    import cv2
    import numpy as np
    from urllib.parse import urlparse
    url=args.url
    if urlparse(url).scheme not in ['https','http'] or not urlparse(url).netloc:
        raise ValueError('A real public HTTP(S) URL is required')
    dest=inside_project(args.project,args.output)
    dest.mkdir(parents=True,exist_ok=True)
    if (dest/'qr-plain.webp').exists():raise ValueError('QR output exists; choose new folder')
    params=cv2.QRCodeEncoder_Params();params.correction_level=cv2.QRCodeEncoder_CORRECT_LEVEL_H
    matrix=cv2.QRCodeEncoder_create(params).encode(url)
    ys,xs=np.where(matrix<128)
    matrix=matrix[ys.min():ys.max()+1,xs.min():xs.max()+1]
    matrix=cv2.copyMakeBorder(matrix,4,4,4,4,cv2.BORDER_CONSTANT,value=255)
    core=Image.fromarray(matrix).convert('RGB')
    core=core.resize((matrix.shape[1]*12,matrix.shape[0]*12),Image.Resampling.NEAREST)
    core.save(dest/'qr-plain.webp','WEBP',lossless=True)
    n=matrix.shape[0]
    rects=''.join(f'<rect x="{x}" y="{y}" width="1" height="1"/>'
                  for y in range(n) for x in range(n) if matrix[y,x]<128)
    (dest/'qr-plain.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {n} {n}"><rect width="{n}" height="{n}" fill="white"/><g fill="#252b24">{rects}</g></svg>',encoding='utf-8')
    checks={'url':url,'plain_decoded':cv2.QRCodeDetector().detectAndDecode(np.array(core))[0]}
    if args.frame:
        if not args.box:raise ValueError('Frame needs --box left top size (pixels)')
        frame=Image.open(inside_project(args.project,args.frame)).convert('RGBA')
        if frame.getchannel('A').getextrema()[0]!=0:raise ValueError('IP frame must have transparent exterior')
        left,top,size=args.box
        if min(left,top)<0 or size<300 or left+size>frame.width or top+size>frame.height:
            raise ValueError('QR box outside frame or too small')
        # Insert an intact QR with quiet zone; never ask an image model to draw the code.
        code=core.resize((size,size),Image.Resampling.NEAREST)
        frame.paste(code,(left,top))
        frame.save(dest/'qr-ip.webp','WEBP',lossless=True)
        import base64,io
        buffer=io.BytesIO();frame.save(buffer,format='WEBP',lossless=True)
        b64=base64.b64encode(buffer.getvalue()).decode()
        (dest/'qr-ip.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{frame.width}" height="{frame.height}" viewBox="0 0 {frame.width} {frame.height}"><image width="100%" height="100%" href="data:image/webp;base64,{b64}"/></svg>',encoding='utf-8')
        white=Image.new('RGBA',frame.size,'white');white.alpha_composite(frame)
        checks['ip_decoded']=cv2.QRCodeDetector().detectAndDecode(np.array(white.convert('RGB')))[0]
    write(dest/'verification.json',checks)
    (dest/'link.txt').write_text(url,encoding='utf-8')
    if any(v!=url for k,v in checks.items() if k.endswith('_decoded')):
        raise ValueError('QR verification failed; adjust size/frame before delivery')
    print('QR decoded to exact URL. Physical phone scan and website accessibility still require verification.')


def webp(args):
    project=Path(args.project).resolve()
    manifest=project/'manifest.json'
    candidates=[f for folder in ['generated','stickers','ip','previews','qr']
                for f in sorted((project/folder).rglob('*'))
                if f.is_file() and f.suffix.lower() in IMAGE_EXT and f.suffix.lower()!='.webp']
    destinations=set()
    for f in candidates:
        out=f.with_suffix('.webp');backup=project/'reports/image-source-backups'/f.relative_to(project)
        if out.exists() or backup.exists() or out in destinations:
            raise ValueError('Conversion collision: '+str(out))
        destinations.add(out)
    def rewrite(value,mapping):
        if isinstance(value,str):return mapping.get(value,value)
        if isinstance(value,list):return [rewrite(x,mapping) for x in value]
        if isinstance(value,dict):return {k:rewrite(v,mapping) for k,v in value.items()}
        return value
    log=project/'reports/webp-conversion.json'
    previous=read(log) if log.exists() else {}
    for f in candidates:
        rel=f.relative_to(project).as_posix();out=f.with_suffix('.webp')
        image=ImageOps.exif_transpose(Image.open(f))
        image=image.convert('RGBA' if 'A' in image.getbands() else 'RGB')
        image.save(out,'WEBP',lossless=True,exact=True,method=4)
        with Image.open(out) as check:
            if check.convert(image.mode).tobytes()!=image.tobytes():raise ValueError('Lossless validation failed')
        backup=project/'reports/image-source-backups'/rel;backup.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(f,backup)
        mapping={rel:out.relative_to(project).as_posix()}
        if manifest.exists():write(manifest,rewrite(read(manifest),mapping))
        previous.update(mapping);write(log,previous)
        f.unlink()
    print('Generated assets converted losslessly to WebP: '+str(len(candidates)))

def describe_project(project):
    """Refresh the local-only guide from folders that actually exist."""
    root=Path(project).resolve()
    if not root.is_dir():raise ValueError('Project directory does not exist')
    roles={
        'originals':'原照片工作副本；用于改绘和核对，保留输入原文件。',
        'references':'人物、场景和所选IP的参考素材。',
        'generated':'漫画、Q版、简笔画等改绘成品，最终位图使用WebP。',
        'stickers':'人物透明表情包。', 'ip':'与网页及二维码一致的IP装饰贴纸。',
        'prompts':'实际使用的生成提示词及相关记录。',
        'previews':'照片总览、画风示例和预览图，用于检查和确认。',
        'reports':'校验报告、清单变更记录和原始输出备份；不公开上传。',
        'model':'手办的建模输入、可编辑工程及自包含展示网格。',
        'actions':'二维角色母版、动作条、透明序列及编码成品。',
        'design':'三视外观、方向约定和修模对照，只作为工作参考。',
        'history':'修正前版本、失败稿和历史备份；不公开上传。',
        'publish':'网站发布包及上传说明。只上传选定版本内含index.html的文件夹，不上传整个项目。',
        'qr':'普通备用码、IP融合二维码、底稿、提示词和验证记录。分享前查看对应verification报告；存在文件不代表已通过扫码验证。',
    }
    lines=['项目文件夹说明','', '本说明根据当前实际目录生成；后续完成制作或维护时自动更新。', '', '各文件夹的用途：']
    for folder in sorted(root.iterdir(),key=lambda p:p.name):
        if not folder.is_dir():continue
        role=roles.get(folder.name)
        if role is None and folder.name.startswith('二维IP制作'):
            role='制作过程归档，包含参考、提示词、各画风成品、表情包、IP装饰及新增照片批次。'
        lines.append(folder.name+'/：'+(role or '补充资料目录；具体用途请查看目录内说明和文件，不默认作为发布包。'))
        if folder.name=='publish':
            for package in sorted(folder.iterdir(),key=lambda p:p.name):
                if package.is_dir() and (package/'index.html').is_file():
                    lines.append('  '+package.relative_to(root).as_posix()+'/：可单独上传的网站版本；请按上传说明选择当前版本。')
    lines.extend(['', '根目录文件：',
                  '文件夹说明.txt：本说明，仅供本地查看。',
                  'manifest.json（如有）：素材对应关系、人物确认和制作进度。',
                  '*.html（如有）：本地网页入口；依赖相对路径素材，请勿单独移动。',
                  '*上传说明.txt（如有，也可能在publish中）：部署及更新网站的操作说明。',
                  '', '使用提醒：',
                  '仅将选定发布包上传到网站托管平台；参考、提示词、备份和本说明留在本地。',
                  '保留项目根目录及目录结构，便于追加照片、修正画风和重新生成网页。',
                  '二维码与上线状态以验证记录和实际访问为准；本说明不表示所有步骤均已完成。'])
    (root/'文件夹说明.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')

def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('init');p.add_argument('--source',required=True);p.add_argument('--project',required=True)
    p.add_argument('--name',required=True);p.add_argument('--ip',default='小米');p.set_defaults(func=init)
    p=sub.add_parser('webp');p.add_argument('--project',required=True);p.set_defaults(func=webp)
    p=sub.add_parser('build');p.add_argument('--project',required=True);p.add_argument('--output',required=True)
    p.add_argument('--mode',choices=['webp-only','lightweight'],default='webp-only');p.set_defaults(func=build)
    p=sub.add_parser('companion');p.add_argument('--project',required=True);p.add_argument('--config',default='manifest.json')
    p.add_argument('--output',required=True);p.set_defaults(func=build_panel)
    p=sub.add_parser('verify');p.add_argument('--folder',required=True);p.set_defaults(func=lambda a:verify_folder(Path(a.folder)))
    p=sub.add_parser('qr');p.add_argument('--project',required=True);p.add_argument('--url',required=True);p.add_argument('--output',required=True)
    p.add_argument('--frame');p.add_argument('--box',nargs=3,type=int);p.set_defaults(func=qr)
    p=sub.add_parser('describe');p.add_argument('--project',required=True);p.set_defaults(func=lambda a:describe_project(a.project))
    args=parser.parse_args();args.func(args)
    if hasattr(args,'project'):describe_project(args.project)

if __name__=='__main__':main()

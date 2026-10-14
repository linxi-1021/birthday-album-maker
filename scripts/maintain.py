"""Append reviewed photo groups or synchronize explicit renames in existing albums."""
import argparse, json, re, shutil
from datetime import datetime
from pathlib import Path
from PIL import Image, ImageOps
from album import read, write, resolve, script_json, digest, inside_project

def get_data(page):
    text=page.read_text(encoding='utf-8-sig')
    start=text.index('const DATA=')+len('const DATA=')
    data,length=json.JSONDecoder().raw_decode(text[start:])
    return text,start,length,data

def replace_paths(obj,mapping):
    if isinstance(obj,str):return mapping.get(obj,obj)
    if isinstance(obj,list):return [replace_paths(x,mapping) for x in obj]
    if isinstance(obj,dict):return {k:replace_paths(v,mapping) for k,v in obj.items()}
    return obj

def backup_path(report,page):
    import hashlib
    return report/(hashlib.sha256(str(page).encode()).hexdigest()[:12]+'_'+page.name)

def validate_rows(root,rows):
    for row in rows:
        for key in ['original','comic','chibi','line']:
            if not resolve(root,row[key]).is_file():raise ValueError('Missing '+row[key]+' in '+str(root))

def rename(args):
    root=Path(args.folder).resolve();mapping=read(args.mapping)
    pages=[Path(x).resolve() for x in args.page]
    inside_project(args.project_root,args.report)
    for page in pages:inside_project(args.project_root,page)
    if args.manifest:inside_project(args.project_root,args.manifest)
    if any(p.parent!=root for p in pages):raise ValueError('Pages must belong to --folder')
    if len(set(mapping.values()))!=len(mapping):raise ValueError('Duplicate destinations')
    for old,new in mapping.items():
        if not resolve(root,old).is_file() or resolve(root,new).exists():
            raise ValueError('Missing source or destination collision: '+old)
    documents=[(p,*get_data(p)) for p in pages]
    for page,_,_,_,data in documents:
        for row in replace_paths(data,mapping)['rows']:
            for key in ['original','comic','chibi','line']:
                rel=row[key]
                if rel not in mapping.values() and not resolve(root,rel).is_file():
                    raise ValueError('Unrelated broken reference: '+rel)
    manifest=Path(args.manifest).resolve() if args.manifest else None
    m=read(manifest) if manifest else None
    report=Path(args.report).resolve();report.mkdir(parents=True,exist_ok=False)
    write(report/'rename-plan.json',mapping)
    # Copy first, update all references, then remove the previous names.
    for old,new in mapping.items():
        raw=resolve(report/'original-backups',old)
        raw.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(resolve(root,old),raw)
        dest=resolve(root,new);dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(resolve(root,old),dest)
        assert digest(dest)==digest(resolve(root,old))
    for page,text,start,length,data in documents:
        backup_path(report,page).write_text(text,encoding='utf-8')
        updated=replace_paths(data,mapping)
        validate_rows(root,updated['rows'])
        out=text[:start]+script_json(updated)+text[start+length:]
        # Also update explicit hero references, without modifying unrelated text.
        for old,new in mapping.items():out=out.replace('src="'+old+'"','src="'+new+'"')
        page.write_text(out,encoding='utf-8')
    if manifest:
        write(report/'manifest-before.json',m);write(manifest,replace_paths(m,mapping))
    for old in mapping:resolve(root,old).unlink()
    print('Renamed with synchronized page references: '+str(len(mapping)))

def append(args):
    batch=read(args.batch);rows=batch['rows']
    if not rows:raise ValueError('Empty batch')
    if not batch.get('sample_approved'):raise ValueError('Style samples not approved')
    pages=[Path(x).resolve() for x in args.page]
    inside_project(args.project_root,args.report)
    for page in pages:inside_project(args.project_root,page)
    if args.manifest:inside_project(args.project_root,args.manifest)
    if len(set(pages))!=len(pages):raise ValueError('Duplicate page')
    documents=[(p,*get_data(p)) for p in pages]
    if not pages:raise ValueError('No target pages')
    baseline=[r['name'] for r in documents[0][-1]['rows']]
    next_id=max(int(n.split('_')[0]) for n in baseline)+1
    for page,_,_,_,data in documents:
        if [r['name'] for r in data['rows']]!=baseline:raise ValueError('Target page groups differ')
        validate_rows(page.parent,data['rows'])
    names=[];hashes=set()
    for i,row in enumerate(rows):
        name=row['name']
        if not re.fullmatch(r'[0-9]+_[^<>:"/\\|?*]+',name):raise ValueError('Use numbered descriptive name')
        if int(name.split('_')[0])!=next_id+i:raise ValueError('Expected consecutive new number '+str(next_id+i))
        if name in names:raise ValueError('Duplicate batch name')
        names.append(name)
        if not row.get('subject_confirmed') or not row.get('subject'):raise ValueError('Subject not confirmed')
        for key in ['original','comic','chibi','line']:
            path=Path(row[key]).resolve()
            if not path.is_file():raise ValueError('Batch source missing: '+str(path))
            with Image.open(path) as image:image.verify()
        sha=digest(Path(row['original']).resolve())
        if sha in hashes:raise ValueError('Duplicate original in batch')
        hashes.add(sha)
    roots={p.parent for p in pages};manifest=Path(args.manifest).resolve() if args.manifest else None
    manifest_data=read(manifest) if manifest else None
    if manifest:
        manifest_root=Path(args.manifest_root).resolve() if args.manifest_root else manifest.parent
        if manifest_root!=Path(args.project_root).resolve():inside_project(args.project_root,manifest_root)
        validate_rows(manifest_root,manifest_data['rows'])
        roots.add(manifest_root)
    if manifest_data and [r['name'] for r in manifest_data['rows']]!=baseline:
        raise ValueError('Manifest groups differ')
    # Preflight all final paths for all destinations before mutation.
    for root in roots:
        for row in rows:
            for key in ['original','comic','chibi','line']:
                rel='originals/'+row['name']+'.webp' if key=='original' else 'generated/'+key+'/'+row['name']+'.webp'
                if resolve(root,rel).exists():raise ValueError('Destination exists: '+rel)
    report=Path(args.report).resolve();report.mkdir(parents=True,exist_ok=False)
    write(report/'batch.json',batch)
    for row in rows:
        for key in ['original','comic','chibi','line']:
            source=Path(row[key]).resolve()
            raw=report/'source-backups'/row['name']/(key+source.suffix)
            raw.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,raw)
    added=[]
    for row in rows:
        item={'name':row['name'],'reference':False}
        for key in ['original','comic','chibi','line']:
            rel='originals/'+row['name']+'.webp' if key=='original' else 'generated/'+key+'/'+row['name']+'.webp'
            item[key]=rel
            source=Path(row[key]).resolve()
            image=ImageOps.exif_transpose(Image.open(source))
            image=image.convert('RGBA' if 'A' in image.getbands() else 'RGB')
            for root in roots:
                out=resolve(root,rel);out.parent.mkdir(parents=True,exist_ok=True)
                image.save(out,'WEBP',quality=85,method=4)
                assert Image.open(out).size==image.size
        added.append(item)
    for page,text,start,length,data in documents:
        backup_path(report,page).write_text(text,encoding='utf-8')
        previous=len(data['rows']);data['rows'].extend(added);validate_rows(page.parent,data['rows'])
        out=text[:start]+script_json(data)+text[start+length:]
        out=out.replace(f'<b>{previous}</b>张原照片',f'<b>{len(data["rows"])}</b>张原照片')
        out=out.replace(f'<b>{previous*3}</b>张逐图改绘',f'<b>{len(data["rows"])*3}</b>张逐图改绘')
        page.write_text(out,encoding='utf-8')
    if manifest:
        write(report/'manifest-before.json',manifest_data)
        new_rows=[dict(item,id=item['name'].split('_')[0],subject=source['subject'],
                       subject_confirmed=True,status='complete',source=str(Path(source['original']).resolve()),
                       sha256=digest(Path(source['original']).resolve()))
                  for item,source in zip(added,rows)]
        manifest_data['rows'].extend(new_rows);write(manifest,manifest_data)
    write(report/'added.json',added)
    print('Appended '+str(len(rows))+' groups to '+str(len(pages))+' explicitly selected pages; source files preserved.')

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    a=sub.add_parser('append');a.add_argument('--project-root',required=True);a.add_argument('--batch',required=True);a.add_argument('--page',action='append',required=True)
    a.add_argument('--manifest');a.add_argument('--manifest-root');a.add_argument('--report',required=True);a.set_defaults(func=append)
    a=sub.add_parser('rename');a.add_argument('--project-root',required=True);a.add_argument('--folder',required=True);a.add_argument('--mapping',required=True)
    a.add_argument('--page',action='append',required=True);a.add_argument('--manifest');a.add_argument('--report',required=True);a.set_defaults(func=rename)
    args=p.parse_args();args.func(args)
    from album import describe_project
    describe_project(args.project_root)

if __name__=='__main__':main()

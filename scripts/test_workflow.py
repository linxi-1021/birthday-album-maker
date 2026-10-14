"""Offline regression checks using synthetic images; never publish or use personal photos."""
import json, subprocess, sys, tempfile, os
from pathlib import Path
from PIL import Image

HERE=Path(__file__).resolve().parent
def call(script,*args,fail=False):
    result=subprocess.run([sys.executable,str(HERE/script),*map(str,args)],capture_output=True,text=True,
                          encoding='utf-8',env=dict(os.environ,PYTHONUTF8='1'))
    if fail:
        assert result.returncode!=0,result.stdout
    else:
        assert result.returncode==0,result.stderr
    return result

def main():
    from album import read,write,script_json
    assert json.loads(script_json({'value':'</script><tag>'}))['value']=='</script><tag>'
    assert '</script>' not in script_json({'value':'</script>'})
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp);project=root/'project';project.mkdir()
        for folder in ['originals','generated/comic','generated/chibi','generated/line','ip','reports']:
            (project/folder).mkdir(parents=True,exist_ok=True)
        row={'id':'001','name':'001_旅行_比耶','subject':'test','subject_confirmed':True}
        for i,key in enumerate(['original','comic','chibi','line']):
            rel='originals/001.jpg' if key=='original' else 'generated/'+key+'/001.png'
            Image.new('RGB',(1400,900),(100+i*20,120,140)).save(project/rel);row[key]=rel
        Image.new('RGBA',(20,20),(50,80,90,50)).save(project/'ip/test.webp','WEBP',lossless=True)
        manifest={'name':'测试 <&>','ip_name':'小米','rows':[row],'stickers':[], 'videos':[],
                  'ip_files':['ip/test.webp'],'sample_approved':True}
        write(project/'manifest.json',manifest)
        # Collision preflight must not remove the first valid PNG.
        Image.new('RGB',(5,5),'red').save(project/'generated/line/001.webp','WEBP')
        call('album.py','webp','--project',project,fail=True)
        assert (project/'generated/comic/001.png').exists()
        (project/'generated/line/001.webp').unlink()
        call('album.py','webp','--project',project)
        assert not (project/'generated/comic/001.png').exists()
        assert (project/'reports/image-source-backups/generated/comic/001.png').exists()
        call('album.py','webp','--project',project)
        assert len(read(project/'reports/webp-conversion.json'))==3
        first=project/'publish/releaseA';second=project/'publish/releaseB';small=project/'publish/small'
        call('album.py','build','--project',project,'--output',first)
        call('album.py','build','--project',project,'--output',second)
        call('album.py','build','--project',project,'--output',small,'--mode','lightweight')
        assert Image.open(first/'originals/001.webp').size==(1400,900)
        assert Image.open(small/'originals/001.webp').size==(1200,771)
        assert (project/'publish/测试 _&_生日网页_上传说明.txt').exists()
        assert '测试 &lt;&amp;&gt;' in (first/'index.html').read_text(encoding='utf-8')
        batch={'sample_approved':True,'rows':[]}
        added={'name':'002_生日_皇冠蛋糕','subject':'test','subject_confirmed':True}
        for i,key in enumerate(['original','comic','chibi','line']):
            f=root/(key+'.png');Image.new('RGB',(200,250),(100+i*20,60,70)).save(f);added[key]=str(f)
        batch['rows'].append(added);write(root/'batch.json',batch)
        call('maintain.py','append','--project-root',project,'--batch',root/'batch.json','--page',first/'index.html',
             '--page',second/'index.html','--manifest',project/'manifest.json','--report',project/'reports/append-report')
        assert len(read(project/'manifest.json')['rows'])==2
        assert (project/'originals/002_生日_皇冠蛋糕.webp').exists()
        for p in [first,second]:call('album.py','verify','--folder',p)
        before=(first/'index.html').read_bytes()
        call('maintain.py','append','--project-root',project,'--batch',root/'batch.json','--page',first/'index.html',
             '--report',project/'reports/duplicate-report',fail=True)
        assert (first/'index.html').read_bytes()==before
        mapping={'originals/001.webp':'originals/001_旅行_比耶.webp'};write(root/'rename.json',mapping)
        call('maintain.py','rename','--project-root',project,'--folder',first,'--mapping',root/'rename.json',
             '--page',first/'index.html','--report',project/'reports/rename-report')
        assert not (first/'originals/001.webp').exists()
        assert (project/'reports/rename-report/original-backups/originals/001.webp').exists()
        call('album.py','verify','--folder',first)
        # Compile actual rendered JS; this does not claim browser rendering.
        text=(first/'index.html').read_text(encoding='utf-8');js=root/'page.js'
        js.write_text(text.split('<script>')[1].split('</script>')[0],encoding='utf-8')
        subprocess.run(['node','--check',str(js)],check=True,capture_output=True)
        frame=Image.new('RGBA',(1100,1200),(0,0,0,0));frame.paste('#f4e0bb',(50,50,1050,1150));frame.save(project/'ip/frame.webp','WEBP',lossless=True)
        call('album.py','qr','--project',project,'--url','https://example.com/birthday','--output',project/'qr/plain',
             '--frame',project/'ip/frame.webp','--box',200,300,700)
        assert 'data:image/webp;base64' in (project/'qr/plain/qr-ip.svg').read_text(encoding='utf-8')
        assert read(project/'qr/plain/verification.json')['ip_decoded']=='https://example.com/birthday'
        assert (root/'original.png').is_file()
        call('album.py','build','--project',project,'--output',root/'outside',fail=True)
        assert not (root/'outside').exists()
        call('album.py','qr','--project',project,'--url','https://example.com/birthday','--output',root/'outside-qr',fail=True)
        assert not (root/'outside-qr').exists()
        call('art_qr.py','seed','--project',project,'--url','https://example.com/birthday',
             '--artwork',project/'ip/frame.webp','--box',200,300,700,'--output',project/'qr/seed')
        call('art_qr.py','verify','--project',project,'--url','https://example.com/birthday',
             '--image',project/'qr/plain/qr-plain.webp','--output',project/'qr/verified')
        assert (project/'qr/verified/ip-art-qr.webp').is_file()
        call('art_qr.py','verify','--project',project,'--url','https://example.com/birthday',
             '--image',project/'ip/frame.webp','--output',project/'qr/failed',fail=True)
        assert not (project/'qr/failed/ip-art-qr.webp').exists()
        assert (project/'qr/failed/failed-candidate.webp').exists()
    print('PASS: packaging modes, safe JSON, conversion preflight/retry logs, append + manifest sync, rename + backups, asset paths, JS syntax, WebP QR decoding, output-root guards, art seed and final/failed-candidate validation.')

if __name__=='__main__':main()

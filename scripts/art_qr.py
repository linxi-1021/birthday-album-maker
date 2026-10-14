"""Real-code art seed and final AI-art QR verification. All outputs stay in one project."""
import argparse, base64, shutil
from pathlib import Path
from PIL import Image, ImageDraw
import cv2
import numpy as np
from album import inside_project,write
from urllib.parse import urlparse

def check_url(url):
    if urlparse(url).scheme not in ['http','https'] or not urlparse(url).netloc:
        raise ValueError('Use the actual public website URL')

def seed(args):
    check_url(args.url)
    output=inside_project(args.project,args.output)
    artwork=inside_project(args.project,args.artwork)
    if output.exists():raise ValueError('Choose a new seed output directory')
    base=Image.open(artwork).convert('RGBA')
    left,top,size=args.box
    if min(left,top)<0 or size<300 or left+size>base.width or top+size>base.height:
        raise ValueError('Invalid code area')
    p=cv2.QRCodeEncoder_Params();p.correction_level=cv2.QRCodeEncoder_CORRECT_LEVEL_H
    matrix=cv2.QRCodeEncoder_create(p).encode(args.url)
    ys,xs=np.where(matrix<128);matrix=matrix[ys.min():ys.max()+1,xs.min():xs.max()+1]<128
    n=len(matrix);cell=20;quiet=4;side=(n+8)*cell
    layer=Image.new('RGBA',(side,side),(0,0,0,0));draw=ImageDraw.Draw(layer)
    for y in range(n):
        for x in range(n):
            if not matrix[y,x]:continue
            a,b=(x+quiet)*cell,(y+quiet)*cell
            draw.rounded_rectangle((a,b,a+cell,b+cell),radius=cell*.4,fill=args.color)
            if x+1<n and matrix[y,x+1]:draw.rectangle((a+cell/2,b,a+cell*1.5,b+cell),fill=args.color)
            if y+1<n and matrix[y+1,x]:draw.rectangle((a,b+cell/2,a+cell,b+cell*1.5),fill=args.color)
    # No white panel: real dark modules are placed on the illustration's own pale surface.
    base.alpha_composite(layer.resize((size,size),Image.Resampling.LANCZOS),(left,top))
    output.mkdir(parents=True)
    base.save(output/'real-code-art-seed.webp','WEBP',lossless=True,exact=True)
    write(output/'geometry.json',{'url':args.url,'modules':n,'box':args.box,'quiet_modules':quiet,
          'stage':'seed only; not a validated final delivery'})
    print('Real QR art seed saved. Use it as imagegen edit target; verify the final returned image.')

def verify(args):
    check_url(args.url)
    candidate=inside_project(args.project,args.image)
    output=inside_project(args.project,args.output)
    if output.exists():raise ValueError('Choose a new verification directory')
    image=Image.open(candidate).convert('RGBA')
    results=[]
    for width in dict.fromkeys([image.width,*args.width]):
        test=image.copy();test.thumbnail((width,10000),Image.Resampling.LANCZOS)
        bg=Image.new('RGBA',test.size,'white');bg.alpha_composite(test)
        decoded=cv2.QRCodeDetector().detectAndDecode(np.array(bg.convert('RGB')))[0]
        results.append({'width':test.width,'decoded':decoded,'ok':decoded==args.url})
    output.mkdir(parents=True)
    write(output/'verification.json',{'url':args.url,'sizes':results,'physical_phone_scan':False})
    # Keep failed model output as history; never label it a working QR.
    if not results[0]['ok']:
        shutil.copy2(candidate,output/('failed-candidate'+candidate.suffix))
        raise ValueError('Native-size decode failed; do not deliver this as a scannable QR')
    path=output/'ip-art-qr.webp'
    image.save(path,'WEBP',lossless=True,exact=True)
    bg=Image.new('RGBA',image.size,'white');bg.alpha_composite(image)
    bg.convert('RGB').save(output/'ip-art-qr-share.webp','WEBP',lossless=True)
    # Verify the actual encoded final WebP, not only its in-memory input.
    rgb=Image.open(output/'ip-art-qr-share.webp').convert('RGB')
    if cv2.QRCodeDetector().detectAndDecode(np.array(rgb))[0]!=args.url:
        raise ValueError('Saved final file does not decode')
    payload=base64.b64encode(path.read_bytes()).decode()
    (output/'ip-art-qr.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{image.width}" height="{image.height}"><image width="100%" height="100%" href="data:image/webp;base64,{payload}"/></svg>',encoding='utf-8')
    (output/'link.txt').write_text(args.url,encoding='utf-8')
    passed=[str(r['width']) for r in results if r['ok']]
    (output/'扫码说明.txt').write_text('通过程序解码的宽度：'+', '.join(passed)+'像素。未做真实手机扫码。请发送原图，缩小或压缩可能影响识别；普通备用码在项目qr/plain中。',encoding='utf-8')
    print('Native-size final QR verified; downscaled results: '+str(results))

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='command',required=True)
    a=s.add_parser('seed');a.add_argument('--project',required=True);a.add_argument('--url',required=True)
    a.add_argument('--artwork',required=True);a.add_argument('--box',type=int,nargs=3,required=True)
    a.add_argument('--color',default='#5e3622');a.add_argument('--output',required=True);a.set_defaults(func=seed)
    a=s.add_parser('verify');a.add_argument('--project',required=True);a.add_argument('--url',required=True)
    a.add_argument('--image',required=True);a.add_argument('--output',required=True)
    a.add_argument('--width',type=int,nargs='*',default=[1000,800,600]);a.set_defaults(func=verify)
    args=p.parse_args();args.func(args)
    from album import describe_project
    describe_project(args.project)

if __name__=='__main__':main()

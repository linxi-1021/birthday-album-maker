"""Slice a one-row, equal-slot character sheet into transparent registered frames."""
import argparse
import json
import tempfile
from pathlib import Path

from PIL import Image, ImageChops, ImageColor
from companion import relative


def extract(r, strip, count, out, cell, padding, key, tolerance, anchor):
    src, dest = relative(r, strip), relative(r, out)
    if dest.exists(): raise ValueError('Choose a new output directory')
    if count < 2 or min(cell) <= 2*padding or padding < 0 or not 0 <= tolerance <= 255:
        raise ValueError('Invalid slots, cell size, padding or color tolerance')
    with Image.open(src) as im:
        if getattr(im,'n_frames',1) != 1: raise ValueError('Expected a single strip')
        rgba = im.convert('RGBA')
    if rgba.width < count: raise ValueError('More slots than pixels')
    # If the source already has alpha, never key colors out of the character.
    if rgba.getchannel('A').getextrema()[0] == 255:
        rgb = rgba.convert('RGB'); delta = ImageChops.difference(rgb, Image.new('RGB', rgb.size, ImageColor.getrgb(key)))
        red, green, blue = delta.split(); distance = ImageChops.lighter(ImageChops.lighter(red,green),blue)
        rgba.putalpha(distance.point(lambda v: 255 if v>tolerance else 0))
    slots = []; boxes = []
    for i in range(count):
        left, right = round(rgba.width*i/count), round(rgba.width*(i+1)/count)
        slot = rgba.crop((left,0,right,rgba.height)); box = slot.getchannel('A').getbbox()
        if not box or box[0]==0 or box[1]==0 or box[2]==slot.width or box[3]==slot.height:
            raise ValueError(f'Slot {i} empty or touches edge; correct layout/key before slicing')
        slots.append(slot); boxes.append(box)
    # One scale across the action. Ground registers a greeting at the feet; slot keeps jump offsets.
    if anchor == 'ground':
        widths = [b[2]-b[0] for b in boxes]; heights = [b[3]-b[1] for b in boxes]
    else:
        widths = [s.width for s in slots]; heights = [s.height for s in slots]
    scale = min((cell[0]-2*padding)/max(widths),(cell[1]-2*padding)/max(heights))
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage=Path(tmp)/'frames';stage.mkdir()
        for i, (slot, box) in enumerate(zip(slots, boxes)):
            art = slot.crop(box) if anchor=='ground' else slot
            size = tuple(max(1, round(s*scale)) for s in art.size)
            art = art.resize(size,Image.Resampling.LANCZOS); frame=Image.new('RGBA',cell)
            frame.alpha_composite(art,((cell[0]-art.width)//2,cell[1]-padding-art.height)); frame.save(stage/f'{i:02}.png')
        (stage/'extraction.json').write_text(json.dumps({'source':strip,'slots':count,'cell':cell,'scale':scale,'anchor':anchor,'source_slot_bboxes':boxes},indent=2),encoding='utf-8')
        stage.rename(dest)
    print(f'{count} frames: {dest} (review the edges, feet and loop before publishing)')


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--project',type=Path,required=True)
    p.add_argument('--strip',required=True);p.add_argument('--output',required=True);p.add_argument('--count',type=int,required=True)
    p.add_argument('--cell',type=int,nargs=2,default=(192,208));p.add_argument('--padding',type=int,default=5)
    p.add_argument('--key',default='#00ffff');p.add_argument('--tolerance',type=int,default=65)
    p.add_argument('--anchor',choices=['ground','slot'],default='ground');a=p.parse_args()
    extract(a.project,a.strip,a.count,a.output,tuple(a.cell),a.padding,a.key,a.tolerance,a.anchor)

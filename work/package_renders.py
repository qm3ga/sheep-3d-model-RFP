import argparse
import hashlib
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageCms, ImageDraw, ImageFilter, ImageFont, ImageOps
from PIL.PngImagePlugin import PngInfo

PROJECT = Path(__file__).resolve().parents[1]
FONT_DIR = Path('/System/Library/Fonts/Supplemental')
ANGLES = {
    '01-3-4': 'Ракурс 3-4',
    '02-top': 'Вид сверху',
    '03-side': 'Вид сбоку',
    '04-bottom': 'Вид снизу',
    '05-front': 'Вид спереди',
    '06-back': 'Вид сзади',
}
ASSETS = [Path('/Users/qm3ga/Downloads/sheep-head-v2-RFP.stl'),
          Path('/Users/qm3ga/Downloads/Telegram Desktop/sheep-leg-v2-RFP.stl')]


def project_code():
    digest = hashlib.sha256()
    for asset in ASSETS:
        with asset.open('rb') as stream:
            for block in iter(lambda: stream.read(1024*1024), b''):
                digest.update(block)
    return 'RFP · ' + digest.hexdigest()[:6].upper()


def background(size):
    width, height = size
    y, x = np.ogrid[:height,:width]
    falloff = np.clip(((x/width-.48)/.70)**2+((y/height-.37)/.89)**2,0,1)
    middle = np.array([233.,230.,224.])
    edge = np.array([211.,208.,202.])
    pixels = middle + (edge-middle)*falloff[...,None]
    return Image.fromarray(np.rint(pixels).astype('uint8'),'RGB')


def tracked(draw, label, y, font, gap, width, opacity):
    steps = [draw.textlength(ch, font=font) for ch in label]
    x = (width-sum(steps)-(len(label)-1)*gap)/2
    for ch, step in zip(label,steps):
        draw.text((x,y),ch,font=font,fill=opacity,anchor='lt')
        x += step+gap


def mask_stamp(size, code):
    unit = min(size)
    label_font = ImageFont.truetype(str(FONT_DIR/'Arial Bold.ttf'), max(10,round(unit*.0210)))
    code_font = ImageFont.truetype(str(FONT_DIR/'Arial Bold.ttf'), max(9,round(unit*.012)))
    stamp_w = round(unit*.361)
    stamp = Image.new('L',(stamp_w,round(unit*.065)),0)
    draw = ImageDraw.Draw(stamp)
    tracked(draw,'ДЛЯ СОГЛАСОВАНИЯ',round(unit*.011),label_font,unit*.00155,stamp_w,255)
    tracked(draw,code,round(unit*.038),code_font,unit*.00210,stamp_w,207)
    stamp = stamp.rotate(24,expand=True,resample=Image.Resampling.BICUBIC)
    result = Image.new('L',size,0)
    for x,y,level in [(.22,.25,.77),(.685,.225,.70),(.085,.51,.60),(.50,.493,1.),(.922,.456,.60),(.30,.75,.75),(.77,.74,.72)]:
        frame = stamp.point([round(i*level) for i in range(256)])
        result.paste(frame,(round(x*size[0]-stamp.width/2),round(y*size[1]-stamp.height/2)),frame)
    return result


def protect(im, code):
    opacity = np.asarray(mask_stamp(im.size,code), dtype=np.float32)[...,None]/255
    px = np.asarray(im, dtype=np.float32)
    blurred = np.asarray(ImageOps.grayscale(im).filter(ImageFilter.GaussianBlur(radius=im.width*.010)), dtype=np.float32)
    white_weight = np.clip((178-blurred)/34,0,1)[...,None]
    light = np.array([254,250,242],dtype=np.float32)
    dark = np.array([48,43,38],dtype=np.float32)
    adjust = (light-px)*.234*white_weight+(dark-px)*.185*(1-white_weight)
    return Image.fromarray(np.rint(np.clip(px+adjust*opacity,0,255)).astype('uint8'),'RGB')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('source',type=Path)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--contact',type=Path)
    parser.add_argument('--clean',action='store_true')
    parser.add_argument('--partial',action='store_true')
    args = parser.parse_args()
    args.destination.mkdir(parents=True,exist_ok=True)
    code = project_code()
    profile = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
    thumbnails = []
    for key,angle in ANGLES.items():
        path = args.source/f'{key}.png'
        if args.partial and not path.is_file():
            continue
        with Image.open(path) as file:
            rgba = file.convert('RGBA')
        if key == '01-3-4':
            rgb = rgba.convert('RGB')
        else:
            rgb = background(rgba.size)
            rgb.paste(rgba,(0,0),rgba.getchannel('A'))
        if not args.clean:
            rgb = protect(rgb,code)
        metadata = PngInfo()
        metadata.add_itxt('Title', f'Овечка · {angle}')
        metadata.add_itxt('Description', f'ДЛЯ СОГЛАСОВАНИЯ · {code} · {angle}')
        rgb.save(args.destination/f'{key[:2]} {angle}.png', pnginfo=metadata, icc_profile=profile, optimize=True)
        if args.contact:
            thumbnails.append((rgb.resize((440,440),Image.Resampling.LANCZOS),angle))
    if args.contact and thumbnails:
        sheet = Image.new('RGB',(3*448+8,((len(thumbnails)+2)//3)*474+8),'#f4f1eb')
        draw = ImageDraw.Draw(sheet)
        font = ImageFont.truetype(str(FONT_DIR/'Arial.ttf'),16)
        for i,(thumb,angle) in enumerate(thumbnails):
            x,y = 8+(i%3)*448,8+(i//3)*474
            sheet.paste(thumb,(x,y))
            draw.text((x+1,y+446),angle,font=font,fill='#433e3c')
        sheet.save(args.contact)
    print(code, len(thumbnails) if args.contact else len(ANGLES))


if __name__ == '__main__':
    main()

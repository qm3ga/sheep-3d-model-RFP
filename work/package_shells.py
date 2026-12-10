import argparse
from pathlib import Path

import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageOps
from PIL.PngImagePlugin import PngInfo

VARIANTS = {'fir':'Хвоя','flowers':'Цветы','apples':'Яблоки','cotton':'Хлопок'}
ANGLES = {'01-overall':'Общий вид','02-front':'Вид спереди','03-rear':'Вид сзади',
          '04-top':'Вид сверху','05-left':'Вид слева','06-right':'Вид справа'}
BACKGROUND = 242
FONT = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'


def grayscale_render(source):
    alpha = source.getchannel('A')
    lo_x,lo_y,hi_x,hi_y = alpha.getbbox()
    assert alpha.getextrema() == (0,255)
    assert min(lo_x,lo_y,source.width-hi_x,source.height-hi_y)>=source.width*.034
    rgb = source.convert('RGB')
    gray = ImageOps.grayscale(rgb)
    flatten = Image.new('L',source.size,BACKGROUND)
    flatten.paste(gray,(0,0),alpha)
    assert np.all(np.asarray(flatten)[np.asarray(alpha)==0]==BACKGROUND)
    return flatten,(lo_x,lo_y,hi_x,hi_y)


def contact(images, path, thumb, keys):
    vertical = list(VARIANTS)
    ncol = len(keys)
    if ncol==1:
        slots = [(0,i,(k,keys[0])) for i,k in enumerate(vertical)]
        ncol,nrow = len(vertical),1
    else:
        slots = [(i,j,(k,a)) for i,k in enumerate(vertical) for j,a in enumerate(keys)]
        nrow = len(vertical)
    sheet = Image.new('L',(ncol*(thumb+8)+8,nrow*(thumb+29)+8),226)
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(FONT,16)
    for i,j,pair in slots:
        if pair not in images:
            continue
        x,y = 8+j*(thumb+8),8+i*(thumb+29)
        displayed = images[pair].resize((thumb,thumb),Image.Resampling.LANCZOS)
        sheet.paste(displayed,(x,y))
        caption = VARIANTS[pair[0]] if len(keys)==1 else f'{VARIANTS[pair[0]]} · {ANGLES[pair[1]]}'
        draw.text((x+1,y+thumb+5),caption,font=font,fill=55)
    sheet.save(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('source',type=Path)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--contact',type=Path)
    parser.add_argument('--heroes',type=Path)
    parser.add_argument('--partial',action='store_true')
    args = parser.parse_args()
    images = {}
    for key,variant in VARIANTS.items():
        folder = args.destination/variant
        folder.mkdir(parents=True,exist_ok=True)
        for view,angle in ANGLES.items():
            done = args.source/key/f'{view}.done'
            if args.partial and not done.exists():
                continue
            assert done.is_file(),done
            with Image.open(args.source/key/f'{view}.png') as source:
                image,bounds = grayscale_render(source.convert('RGBA'))
                if not args.partial:
                    assert source.size==(1600,1600)
            metadata = PngInfo()
            metadata.add(b'sRGB',b'\x00')
            metadata.add_itxt('Title',f'Овечка · {variant} · {angle}')
            name = folder/f'{view[:2]} {angle}.png'
            image.save(name,pnginfo=metadata,optimize=True)
            with Image.open(name) as check:
                assert check.mode=='L' and check.size==image.size
                check.verify()
            if args.contact or args.heroes:
                images[(key,view)] = image
            print(f'{variant} · {angle} · {image.width} × {image.height} · {bounds}')
    if args.contact:
        contact(images,args.contact,300,list(ANGLES))
    if args.heroes:
        contact(images,args.heroes,480,['01-overall'])
    if not args.partial:
        assert len(list(args.destination.glob('*/*.png'))) == len(VARIANTS)*len(ANGLES)


if __name__ == '__main__':
    main()

import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps
from PIL.PngImagePlugin import PngInfo

from package_renders import project_code

ANGLES = {
    '01-overall': ('Общий вид', (.54,.53), (.27,.247), .052, .027, 24),
    '02-front': ('Вид спереди', (.50,.54), (.50,.197), .044, .021, 16),
    '03-rear': ('Вид сзади', (.50,.54), (.50,.198), .044, .021, 16),
    '04-top': ('Вид сверху', (.50,.414), (.50,.705), .041, .023, 18),
    '05-left': ('Вид слева', (.53,.54), (.235,.233), .052, .027, 24),
    '06-right': ('Вид справа', (.47,.54), (.765,.233), .052, .027, 24),
}
BACKGROUND = 242
FONT = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'


def stamp_templates(unit, font_size, tilt, code):
    line = 'ДЛЯ СОГЛАСОВАНИЯ'
    font = ImageFont.truetype(FONT, round(unit*font_size))
    small = ImageFont.truetype(FONT, round(unit*font_size*.44))
    width = round(font.getlength(line)+unit*.024)
    height = round(unit*font_size*1.76)
    padding = round(unit*.007)
    outline_px = max(1, round(unit*.00135))
    templates = []
    for stroke in (0,outline_px):
        stamp = Image.new('L',(width,height))
        draw = ImageDraw.Draw(stamp)
        draw.text((width/2,padding),line,font=font,fill=255,anchor='mt',stroke_width=stroke,stroke_fill=255)
        draw.text((width/2,padding+font.size*.93),code,font=small,fill=255,anchor='mt',
                  stroke_width=stroke,stroke_fill=255)
        templates.append(stamp.rotate(tilt,Image.Resampling.BICUBIC,expand=True))
    return templates


def placed(size, stamps, xy):
    mask = Image.new('L',size)
    for x,y in xy:
        stamp = Image.new('L',size)
        stamp.paste(stamps,(round(x*size[0]-stamps.width/2),round(y*size[1]-stamps.height/2)))
        mask = ImageChops.lighter(mask,stamp)
    return mask


def stamp_layer(size, unit, places, font_size, angle, code):
    return [placed(size,stamp,places) for stamp in stamp_templates(unit,font_size,angle,code)]


def watermark(source, main_xy, head_xy, main_font, head_font, head_angle, code):
    size = source.size
    unit = min(size)
    grayscale = ImageOps.grayscale(source.convert('RGB'))
    alpha = source.getchannel('A')
    a = np.asarray(alpha,dtype=np.float32)/255
    clean = np.asarray(grayscale,dtype=np.float32)
    local = np.asarray(grayscale.filter(ImageFilter.GaussianBlur(unit*.012)),dtype=np.float32)
    tone = np.clip((local-137.)/48.,0,1)
    tone = tone*tone*(3-2*tone)
    ink = 240*(1-tone)+35*tone
    border = 22*(1-tone)+235*tone
    canvas = clean.copy()
    detail = np.asarray(grayscale.filter(ImageFilter.GaussianBlur(unit*.004)),dtype=np.float32)
    main_ink = detail+(ink-detail)*.27
    main_masks = stamp_layer(size,unit,[main_xy],main_font*.87,21,code)
    head_masks = stamp_layer(size,unit,[head_xy],head_font*.94,head_angle,code)
    background_masks = stamp_layer(size,unit,
        [(.25,.39),(.75,.35),(.14,.61),(.84,.59),(.29,.72),(.68,.75),(.43,.861)],.026,24,code)
    priority = ImageChops.lighter(main_masks[1],head_masks[1])
    priority = priority.filter(ImageFilter.MaxFilter(11))
    background_masks = [ImageChops.subtract(mask,priority) for mask in background_masks]
    for (fill,outline),fill_tone,opacity,outline_opacity in (
        (background_masks,ink,.19,.09),
        (head_masks,ink,.32,.13),
        (main_masks,main_ink,1.,.15),
    ):
        opacity_outline = np.asarray(outline,dtype=np.float32)*(outline_opacity/255)
        opacity_fill = np.asarray(fill,dtype=np.float32)*(opacity/255)
        canvas += (border-canvas)*opacity_outline
        canvas += (fill_tone-canvas)*opacity_fill
    marked = canvas*a + BACKGROUND*(1-a)
    flat = clean*a + BACKGROUND*(1-a)
    image = Image.fromarray(np.rint(marked).astype(np.uint8))
    assert np.all(np.asarray(image)[a == 0] == BACKGROUND)
    overwrite = (np.asarray(main_masks[0]) == 255) & (a > .997)
    strongly_marked = (abs(marked-flat)>35) & (a > .997)
    assert overwrite.sum() > size[0]*size[1]*.003
    assert strongly_marked.sum() > size[0]*size[1]*.0012
    return image, int(strongly_marked.sum()), int(overwrite.sum())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('source',type=Path)
    parser.add_argument('destination',type=Path)
    parser.add_argument('--contact',type=Path)
    args = parser.parse_args()
    args.destination.mkdir(parents=True,exist_ok=True)
    code = project_code()
    thumbnails = []
    for key,(title,*placement) in ANGLES.items():
        path = args.source/f'{key}.png'
        with Image.open(path) as raw:
            source = raw.convert('RGBA')
        x0,y0,x1,y1 = source.getchannel('A').getbbox()
        assert min(x0,y0,source.width-x1,source.height-y1)>source.width*.065, (key,(x0,y0,x1,y1))
        image, marked, opaque = watermark(source,*placement,code)
        metadata = PngInfo()
        metadata.add(b'sRGB',b'\x00')
        metadata.add_itxt('Title',f'Овечка · {title}')
        metadata.add_itxt('Description',f'ДЛЯ СОГЛАСОВАНИЯ · {code} · {title}')
        destination = args.destination/f'{key[:2]} {title}.png'
        image.save(destination,pnginfo=metadata,optimize=True)
        with Image.open(destination) as check:
            assert check.mode == 'L' and check.size == source.size, destination
            check.verify()
        thumbnails.append((image.resize((420,420),Image.Resampling.LANCZOS),title))
        print(f'{destination.name} · {source.width} × {source.height} · {marked:,} заметных пикселей знака · {opaque:,} непрозрачных пикселей основной надписи')
    if args.contact:
        sheet = Image.new('L',(3*428+8,2*451+8),225)
        draw = ImageDraw.Draw(sheet)
        font = ImageFont.truetype(FONT,15)
        for i,(thumb,title) in enumerate(thumbnails):
            x,y = 8+(i%3)*428,8+(i//3)*451
            sheet.paste(thumb,(x,y))
            draw.text((x+1,y+426),title,font=font,fill=47)
        sheet.save(args.contact)


if __name__ == '__main__':
    main()

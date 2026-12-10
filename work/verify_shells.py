import sys
from pathlib import Path

import numpy as np
from PIL import Image,ImageChops

from package_shells import ANGLES,VARIANTS,grayscale_render

source,destination = map(Path,sys.argv[1:])
for key,angle in ANGLES.items():
    same_head = []
    same_hooves = []
    outlines = []
    for variant, title in VARIANTS.items():
        with Image.open(source/variant/f'{key}.png') as raw:
            raw = raw.convert('RGBA')
            target,_ = grayscale_render(raw)
            with Image.open(destination/title/f'{key[:2]} {angle}.png') as output:
                assert output.mode=='L' and output.size==(1600,1600)
                assert ImageChops.difference(output,target).getbbox() is None
                assert set(output.info).issubset({'srgb','Title'}), output.info
            mask = np.asarray(raw.getchannel('A'))>15
            outlines.append(mask)
            if key != '04-top':
                _,y0,_,y1 = raw.getchannel('A').getbbox()
                same_head.append(mask[y0:y0+110,:])
                same_hooves.append(mask[y1-98:y1,:])
    for mask in outlines[1:]:
        intersection = (mask & outlines[0]).sum()
        union = (mask | outlines[0]).sum()
        assert intersection/union>.87,(key,intersection/union)
    for region in [same_head,same_hooves]:
        for mask in region[1:]:
            assert np.count_nonzero(mask!=region[0])<35,key
    print(f'{angle} · 4 варианта, проверены серый фон, PNG без знаков и положение модели')

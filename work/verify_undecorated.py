import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageFilter

from package_renders import ANGLES, background, project_code

source_dir, output_dir = map(Path, sys.argv[1:])
assert len(list(output_dir.glob('*.png'))) == len(ANGLES)
for key, angle in ANGLES.items():
    final = output_dir/f'{key[:2]} {angle}.png'
    with Image.open(final) as check:
        check.verify()
    with Image.open(source_dir/f'{key}.png') as source, Image.open(final) as check:
        assert check.mode == 'RGB' and check.size == (1600, 1600), final
        assert project_code() in check.info['Description'], final
        alpha = source.getchannel('A')
        if key == '01-3-4':
            original = source.convert('RGB')
        else:
            margins = alpha.getbbox()
            assert min(margins[0], margins[1], 1600-margins[2], 1600-margins[3]) >= 60, (key,margins)
            original = background(source.size)
            original.paste(source, (0,0), alpha)
        changed = np.asarray(ImageChops.difference(check, original)).max(axis=2) > 8
        marked = (changed & (np.asarray(alpha)>246)).sum()
        assert marked >= 3000, (key,marked)
        r,g,b = np.moveaxis(np.asarray(check,dtype=np.int16),-1,0)
        warm_mask = ((r-g>27) & (r-b>22) & (r>63)).astype(np.uint8)*255
        # Fine brown sprig stems are expected. Check for contiguous regions of decor.
        warm_regions = Image.fromarray(warm_mask).filter(ImageFilter.MedianFilter(9))
        assert warm_regions.getbbox() is None, (key,warm_regions.getbbox())
        print(f'{final.name} · 1600 × 1600 · {marked:,} watermark pixels on subject')

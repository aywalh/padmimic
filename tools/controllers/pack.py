"""Turns the renders into the files padmimic embeds, and writes catalog.json and src/controller_catalog.rs.
python pack.py RENDER_FOLDER      (needs Pillow)"""
import json, sys, math
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter
ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT/'assets/controllers'; SRC = Path(sys.argv[1])
DATA = json.loads(next(SRC.glob('*.json')).read_text(encoding='utf8'))
BODY, THUMB, CELL = (864, 750), (240, 208), 192            # 1.5 pixels per canvas unit; CELL = 128 units
Q = 4                                                      # mask oversampling

def mask(P, cx, cy):
    """white shape of a trigger or shoulder button, 128 units around its centre"""
    m = Image.new('L', (CELL*Q, CELL*Q)); k = CELL*Q/128
    ImageDraw.Draw(m).polygon([((x-cx+64)*k, (y-cy+64)*k) for x, y in P], fill=255); return m
def hide(m, P, cx, cy): return ImageChops.multiply(m, ImageChops.invert(mask(P, cx, cy)))
def white(m): im = Image.new('RGBA', (CELL, CELL), (255, 255, 255, 0)); im.putalpha(m.resize((CELL, CELL), Image.LANCZOS)); return im
def outline(m, w=1.6):
    r = int(w*CELL*Q/128)*2+1; return ImageChops.subtract(m.filter(ImageFilter.MaxFilter(r)), m.filter(ImageFilter.MinFilter(5)))

def masks(kind):
    """slots 2..9 are the same for every design of one controller type"""
    g, flip = DATA['models'][kind], lambda P: [(800-x, y) for x, y in P]; o = []
    T, B = (g['trigger'], flip(g['trigger'])), (g['bumper'], flip(g['bumper']))
    tm = [hide(hide(mask(T[i], *g['triggers'][i]), B[i], *g['triggers'][i]), g['outline'], *g['triggers'][i]) for i in (0, 1)]
    bm = [hide(mask(B[i], *g['bumpers'][i]), g['outline'], *g['bumpers'][i]) for i in (0, 1)]
    return [white(m) for m in tm+bm]+[white(outline(m)) for m in tm+bm]

def luma(im, x, y, r=5):
    k = im.width/576; b = im.crop([round(v) for v in ((x-r-112)*k, (y-r-20)*k, (x+r-112)*k, (y+r-20)*k)]).convert('RGBA'); p = [q for q in b.get_flattened_data() if q[3] > 127]
    return round(sum(.2126*q[0]+.7152*q[1]+.0722*q[2] for q in p)/max(1, len(p)))

def main():
    old = {p for p in OUT.rglob('*') if p.is_file()}; new = set(); items, rust, cache = [], [], {}
    for t in DATA['themes']:
        id = t['id']; kind = id.split('-')[0]; g = DATA['models'][kind]; im = Image.open(SRC/(id+'.png')).convert('RGBA'); d = OUT/id; d.mkdir(parents=True, exist_ok=True)
        body = im.resize(BODY, Image.LANCZOS); body.save(d/'body.webp', quality=92, alpha_quality=100, method=4)
        im.resize(THUMB, Image.LANCZOS).save(d/'thumbnail.webp', quality=88, alpha_quality=100, method=4)
        atlas = Image.new('RGBA', (CELL*10, CELL)); k = im.width/576
        for i, (x, y) in enumerate(g['caps']):
            c = im.crop([round(v) for v in ((x-64-112)*k, (y-64-20)*k, (x+64-112)*k, (y+64-20)*k)]).resize((CELL, CELL), Image.LANCZOS); m = Image.new('L', (CELL*Q, CELL*Q)); r = (g['cap']+.2)*CELL*Q/128; h = CELL*Q/2
            ImageDraw.Draw(m).ellipse((h-r, h-r, h+r, h+r), fill=255); c.putalpha(m.resize((CELL, CELL), Image.LANCZOS)); atlas.paste(c, (i*CELL, 0))
        if kind not in cache: cache[kind] = masks(kind)
        for i, m in enumerate(cache[kind]): atlas.paste(m, ((i+2)*CELL, 0))
        atlas.save(d/'controls.webp', quality=92, alpha_quality=100, method=4)
        dx, dy = g['dpad']; s = g['step']; off = (9, 9) if kind == 'xbox' else (0, 12.4)          # a spot on the cap beside its symbol
        at = [(x+off[0], y+off[1]) for x, y in g['faces']]+[(dx, dy-s), (dx+s, dy), (dx, dy+s), (dx-s, dy)]+g['menus']+[g['home']]+g['caps']+g['triggers']+[(g['bumpers'][0][0], g['bumpery']), (g['bumpers'][1][0], g['bumpery'])]
        L = [luma(im, x, y, 2 if i > 14 else 1.1 if i < 4 and kind != 'xbox' else 4) for i, (x, y) in enumerate(at)]
        items.append(dict(id=id, name=t['name'], model=kind, accent=t['accent'], part_luma=L)); new |= {d/f for f in ('body.webp', 'thumbnail.webp', 'controls.webp')}
        f = lambda n: f'include_bytes!("../assets/controllers/{id}/{n}.webp")'
        rust.append(f'    Model {{ id: "{id}", name: "{t["name"]}", brand: {int(kind == "xbox")}, layout: Layout::{dict(ps5="DualSense", ps4="DualShock", xbox="Xbox")[kind]}, accent: {t["accent"]}, part_luma: {L}, body: {f("body")}, thumbnail: {f("thumbnail")}, controls: {f("controls")} }},')
    (OUT/'catalog.json').write_text(json.dumps(dict(items=items), ensure_ascii=False, indent=1)+'\n', encoding='utf8', newline='\n')
    (ROOT/'src/controller_catalog.rs').write_text('// Written by tools/controllers/pack.py; change the designs in tools/controllers/themes.py.\npub const MODELS: &[Model] = &[\n'+'\n'.join(rust)+'\n];\n', encoding='utf8', newline='\n')
    for p in old-new-{OUT/'catalog.json'}: print('nicht mehr benutzt:', p.relative_to(ROOT))
    print(len(items), 'Designs,', sum(p.stat().st_size for p in new), 'Bytes')
main()

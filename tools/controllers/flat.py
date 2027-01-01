"""Quick look at the drawn patterns without 3D: PYTHON_WITH_NUMPY flat.py OUT.png id [id ...]"""
import sys, zlib, struct, numpy as np, art as A
from shapes import MODELS
from themes import THEMES
def png(p, a): h, w = a.shape[:2]; c = lambda t, d: struct.pack('>I', len(d))+t+d+struct.pack('>I', zlib.crc32(t+d)); open(p, 'wb').write(b'\x89PNG\r\n\x1a\n'+c(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))+c(b'IDAT', zlib.compress(np.dstack([a]).tobytes() if 0 else b''.join(b'\0'+r.tobytes() for r in a), 3))+c(b'IEND', b''))
rows = []
for id in sys.argv[2:]:
    t = next(t for t in THEMES if t['id'] == id); k = id.split('-')[0]; g = MODELS[k]; one = lambda P: np.clip(A.far(P)*A.S+.5, 0, 1); z = np.zeros(A.X.shape); pad = one(g['pad']) if 'pad' in g else z; mid = one(g['plate']) if 'plate' in g else z
    R = dict(pad=pad, mid=mid*(1-pad), grip=1-np.maximum(mid, pad), body=1-pad); a = A.Art(t['grip'], .4, 0)
    if k != 'xbox': a.lay(R['mid'], t.get('mid', t['grip'])); a.lay(R['pad'], t.get('pad', t['grip']))
    for r, f in t.get('art', ()): a.clip = R.get(r); f(a, np.ones(A.X.shape))
    a.clip = None; a.lay(1-one(g['outline']), '#16181c')
    for x, y in g['faces']: a.shape(A.ring(x, y, g['face']), t['key'] if isinstance(t['key'], str) else t['key'][0])
    for x, y in g['caps']: a.shape(A.ring(x, y, g['pit']), '#08080a')
    rows.append((a.C[90*3:480*3:2, ::2]*255).clip(0, 255).astype(np.uint8))
while len(rows) % 3: rows.append(rows[0]*0+22)
png(sys.argv[1], np.concatenate([np.concatenate(rows[i:i+3], 1) for i in range(0, len(rows), 3)]))

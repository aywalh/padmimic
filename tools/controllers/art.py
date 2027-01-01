"""All patterns are drawn here from code; nothing is loaded from a picture."""
import numpy as np, math
from shapes import sdf, smooth, curve, spline, mirror, ring, rrect
S = 3                                   # texture pixels per canvas unit
W, H = 576*S, 500*S
X, Y = np.meshgrid(112+(np.arange(W)+.5)/S, 20+(np.arange(H)+.5)/S)
_far = {}
def far(P):
    """distance to an outline for the whole picture: exact on a grid of whole units, linear in between"""
    P = np.asarray(P, float); k = P.tobytes()
    if k not in _far:
        gx, gy = np.arange(111., 690), np.arange(19., 522); D = sdf(P, *np.meshgrid(gx, gy)); u, v = X[0]-111, Y[:, 0]-19; i, j = u.astype(int), v.astype(int); f, h = u-i, (v-j)[:, None]
        R = D[:, i]*(1-f)+D[:, i+1]*f; _far[k] = R[j]*(1-h)+R[j+1]*h
    return _far[k]
rgb = lambda c: np.array([int(c[i:i+2], 16) for i in (1, 3, 5)])/255 if isinstance(c, str) else np.array(c, float)

def noise(scale, seed=0, octaves=4):
    r = np.random.default_rng(seed); o = np.zeros(X.shape); amp = 1; tot = 0
    for _ in range(octaves):
        n = int(800/scale)+3; g = r.random((n, n)); u, v = X/scale, Y/scale; i, j = u.astype(int), v.astype(int)
        f, h = smooth(0, 1, u-i), smooth(0, 1, v-j)
        o += amp*((g[j, i]*(1-f)+g[j, i+1]*f)*(1-h)+(g[j+1, i]*(1-f)+g[j+1, i+1]*f)*h); tot += amp; amp /= 2; scale /= 2
    return o/tot

class Art:
    """colour, roughness, metal and glow of the shell"""
    def __init__(s, base, rough, metal, clip=None):
        s.C = np.ones((H, W, 3))*rgb(base); s.R = np.full((H, W), float(rough)); s.M = np.full((H, W), float(metal)); s.E = np.zeros((H, W)); s.clip = clip
    def lay(s, m, col, rough=None, metal=None, glow=None, box=None):
        b = box or (slice(None), slice(None)); m = np.clip(m, 0, 1)
        if s.clip is not None: m = m*s.clip[b]
        c = col if isinstance(col, np.ndarray) and col.ndim == 3 else rgb(col)
        s.C[b] += (c-s.C[b])*m[..., None]
        for F, v in ((s.R, rough), (s.M, metal), (s.E, glow)):
            if v is not None: F[b] += (v-F[b])*m
    def box(s, P, pad):
        P = np.asarray(P); a, b = P.min(0)-pad, P.max(0)+pad
        x0, x1 = int(max(0, (a[0]-112)*S)), int(min(W, (b[0]-112)*S+1)); y0, y1 = int(max(0, (a[1]-20)*S)), int(min(H, (b[1]-20)*S+1))
        return slice(y0, max(y0, y1)), slice(x0, max(x0, x1))
    def shape(s, P, col, both=False, edge=None, **k):
        b = s.box(P, 2); d = sdf(P, X[b], Y[b]); s.lay(d*S+.5, col, box=b, **k)
        if edge: s.lay(smooth(edge[1]+.4, edge[1]-.4, np.abs(d)), edge[0], box=b, **k)
        if both: s.shape(mirror(P), col, edge=edge, **k)
    def line(s, P, w, col, both=False, taper=0, halo=0, **k):
        """taper 1: thick in the middle, 2: thin towards the end"""
        P = np.asarray(P, float); g = w+2+halo*3; b = s.box(P, g); n = len(P)-1; d = np.full(X[b].shape, 1e9)
        for i in range(n):                  # each piece only touches its own surroundings
            c = s.box(P[i:i+2], g); l = (slice(c[0].start-b[0].start, c[0].stop-b[0].start), slice(c[1].start-b[1].start, c[1].stop-b[1].start)); x, y = X[c], Y[c]
            a, e = P[i], P[i+1]-P[i]; t = np.clip(((x-a[0])*e[0]+(y-a[1])*e[1])/(e@e+1e-12), 0, 1); q = (i+t)/n
            ww = w*(np.sin(np.pi*q)**.7 if taper == 1 else (1-q)**.8 if taper == 2 else 1)
            d[l] = np.minimum(d[l], np.hypot(x-a[0]-t*e[0], y-a[1]-t*e[1])-ww)
        if halo: s.lay(.45*np.exp(-np.maximum(d, 0)/halo), col, box=b, glow=k.get('glow', 0)*.25)
        s.lay(.5-d*S, col, box=b, **k)
        if both: s.line(mirror(P)[::-1], w, col, taper=taper, halo=halo, **k)

def spiral(x, y, r, turns, a0=0, cw=1):
    return [(x+r*(1-.86*t)*math.cos(a0+cw*t*turns*2*math.pi), y+r*(1-.86*t)*math.sin(a0+cw*t*turns*2*math.pi)) for t in np.linspace(0, 1, 46)]
def leaf(x, y, l, a, w=.34):
    c, s = math.cos(a), math.sin(a); return spline([(x+c*u*l-s*v*l, y+s*u*l+c*v*l) for u, v in ((0, 0), (.35, w), (.75, w*.7), (1, 0), (.75, -w*.7), (.35, -w))], 6)

# ---- motifs -------------------------------------------------------------
def fade(a, m, stops, y0=130, y1=465):
    t = np.clip((Y-y0)/(y1-y0), 0, 1); p = np.linspace(0, 1, len(stops)); c = np.stack([np.interp(t, p, [rgb(q)[i] for q in stops]) for i in range(3)], -1); a.lay(m, c)
def crystal(a, m, light, deep, seed=3):
    r = np.random.default_rng(seed); P = r.random((230, 2))*[600, 520]+[100, 10]; d1 = np.full(X.shape, 1e9); d2 = d1.copy(); c = np.zeros(X.shape); u = d1.copy()
    for i, (x, y) in enumerate(P):
        t = r.random()*6.28; d = np.hypot(X-x, Y-y); n = d < d1; d2 = np.where(n, d1, np.minimum(d2, d)); c = np.where(n, r.random()*.55+.010*((X-x)*math.cos(t)+(Y-y)*math.sin(t))+.2, c); d1 = np.where(n, d, d1)
    e = np.exp(-((d2-d1)/1.1)**2); q = np.clip(c+.75*e, 0, 1)[..., None]; a.lay(m, rgb(deep)*(1-q)+rgb(light)*q, rough=.12, metal=.15)
def chrome(a, m, tint='#eef3fb'):
    """liquid silver: broad soft folds with a thin dark edge and a bright one beside it"""
    f = 9*noise(190, 5, 2)+2.2*noise(95, 9, 2)+(X-Y)/210; u = f-np.floor(f); q = .50+.42*np.sin(np.pi*u)**1.5; q -= .42*np.exp(-((u-.10)/.06)**2); q += .25*np.exp(-((u-.24)/.05)**2)
    q = np.clip(q, .06, 1)[..., None]; a.lay(m, rgb('#26303f')*(1-q)+rgb(tint)*q, rough=.13, metal=.55)
def pores(a, m, dark, seed=1):
    r = np.random.default_rng(seed)
    for _ in range(900):
        x, y = r.random()*560+120, r.random()*350+130; a.shape(ring(x, y, r.random()*1.0+.5, 10), dark, rough=.6)
def blackhole(a, m):
    dx, dy = (X-400)/1.0, Y-232; u = dx*.985+dy*.17; v = -dx*.17+dy*.985; r = np.hypot(u, v); n = noise(60, 4)
    disc = np.exp(-(np.abs(v)/(3+np.abs(u)*.055))**1.1)*np.exp(-np.abs(u)/150); halo = np.exp(-((r-58)/7)**2)+.45*np.exp(-((r-64)/18)**2)
    L = np.clip((disc*1.35+halo)*(.7+.6*n), 0, 1.4); L = np.where((r < 50) & (np.abs(v) > 6), 0, L); q = np.clip(L, 0, 1)[..., None]
    c = rgb('#050406')*(1-q)+(rgb('#ff8a35')*(1-q)+rgb('#fff1d8')*q)*q; a.lay(m, c, rough=.35); a.E += np.clip(L, 0, 1)*m*.8
    s = np.random.default_rng(8)
    for _ in range(150): a.shape(ring(s.random()*540+130, s.random()*340+125, s.random()*.55+.25, 8), '#d9dcff', glow=.5)
def blade(P0, P1, P2, w, n=26):
    """crescent with two needle points: a curve that swells towards its first third"""
    P0, P1, P2 = map(np.array, (P0, P1, P2)); t = np.linspace(0, 1, n)[:, None]; c = (1-t)**2*P0+2*t*(1-t)*P1+t*t*P2; d = np.gradient(c, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; k = w*np.sin(np.pi*t**.75)**1.25
    q = np.stack([-d[:, 1], d[:, 0]], 1)*k; return np.concatenate([c+q, (c-q*.35)[::-1]])
def flames(a, col, dark, seed=2, glow=.7):
    """long blades down the grips, each with a hook that peels off"""
    for P in (((190,166),(158,262),(172,372),7), ((172,352),(156,406),(176,452),5.5), ((212,268),(172,330),(190,420),7.5), ((176,196),(150,280),(148,372),4), ((270,286),(232,318),(206,424),6), ((222,344),(202,392),(200,452),4)): a.shape(blade(*P), col, both=True, glow=glow)
    for P in (((164,268),(186,276),(188,310),4), ((166,318),(150,330),(150,356),3), ((186,344),(204,352),(202,382),3.4), ((240,318),(252,326),(246,352),3), ((196,206),(214,214),(212,238),3)): a.shape(blade(*P), col, both=True, glow=glow)
def claws(a, col, glow=.3):
    """torn diagonal strokes across one grip"""
    for k in range(5): y = 262+k*34; a.shape(blade((672-k*5, y-34), (628-k*4, y+4), (574-k*3, y+46), 9-k*1.1), col, glow=glow)
    for k in range(4): y = 300+k*32; a.shape(blade((132+k*2, y-22), (164, y-4), (206-k*2, y+34), 5.5-k*.6), col, glow=glow)
def mecha(a, green, orange, dark):
    for P in ([(150,300),(178,276),(192,296),(160,330)], [(147,338),(196,304),(204,320),(148,364)], [(147,374),(210,330),(214,344),(150,394)]): a.shape(P, green, both=True, edge=(dark,.7), rough=.35)
    for P in ([(152,404),(218,356),(214,384),(160,424)], [(168,432),(212,398),(203,424),(180,446)]): a.shape(P, dark, both=True, rough=.35)
    a.shape([(196,170),(232,160),(222,176),(192,190)], orange, both=True); a.shape([(228,302),(244,292),(236,330),(224,344)], orange, both=True)
    for y in (0, 7, 14): a.line([(222-y*.6,360+y),(236-y*.6,352+y)], .9, green, both=True)
def waves(a, m, deep, mid, foam, seed=6, y0=250, amp=1):
    """rolling sea: stacked crests with curling foam"""
    r = np.random.default_rng(seed)
    for k in range(9):
        yb = y0+k*27*amp; ph = r.random()*6; per = 74+r.random()*26; f = lambda x: yb-15*np.abs(np.sin((x+ph*30)/per*math.pi))**.6*(1+.5*math.sin(ph))-7*np.sin(x/60+ph)-.0011*(np.abs(x-400))**2*0
        xs = np.linspace(105, 695, 260); top = [(x, f(x)) for x in xs]; c = rgb(deep)*(1-(k % 3)/2)+rgb(mid)*((k % 3)/2)
        F = Y-np.interp(X[0], xs, [p[1] for p in top])[None]; slope = np.sqrt(1+np.gradient(np.interp(X[0], xs, [p[1] for p in top]), 1/S)**2)[None]; a.lay(F*S+.5, c, rough=.4); a.lay((1.5-np.abs(F)/slope)*S+.5, foam)
        for j in range(1, 4): a.lay((.5-np.abs(F-j*5.2)/slope)*S+.5, foam)
        for x in np.arange(118, 690, per):
            x += r.random()*20; y = f(x)
            a.line(spiral(x, y-3, 8+r.random()*4, 1.15, 2.4, 1), 1.2, foam)
            for _ in range(5): a.shape(ring(x+r.normal()*13, y-8-abs(r.normal())*9, r.random()*1.3+.5, 10), foam)
def koi(a, x, y, k, ang, red, white, dark):
    c, s = math.cos(ang), math.sin(ang); T = lambda P: [(x+k*(c*u-s*v), y+k*(s*u+c*v)) for u, v in P]
    a.shape(spline(T([(44,-4),(66,-20),(60,-4),(70,12),(46,5)])), white, edge=(dark,.5)); a.shape(spline(T([(-8,-11),(4,-28),(14,-12)])), red); a.shape(spline(T([(-10,11),(0,27),(8,11)])), white, edge=(dark,.5))
    a.shape(spline(T([(-40,0),(-26,-12),(4,-14),(32,-7),(48,0),(32,8),(4,14),(-26,11)])), white, edge=(dark,.6), rough=.3)
    a.shape(spline(T([(-34,-3),(-24,-9),(-12,-8),(-14,4),(-26,5)])), red); a.shape(spline(T([(0,-12),(18,-10),(20,2),(6,6),(-4,-2)])), red); a.shape(spline(T([(30,-6),(42,-2),(38,4),(28,2)])), red); a.shape(ring(*T([(-31,-5)])[0], 1.5*k, 12), dark)
def splash(a, col):
    """brushed water behind the fish"""
    for P in (((146,440),(150,350),(236,306),6), ((160,456),(182,384),(258,350),7), ((146,392),(152,300),(206,262),4.5), ((184,452),(204,410),(250,382),4), ((654,446),(664,356),(596,294),6), ((636,460),(650,400),(560,384),5), ((652,380),(648,290),(606,250),4)): a.shape(blade(*P), col)
def traces(a, col, dark='#08080a', glow=1.):
    """armour plates on the grips with light in the gaps"""
    c = rgb(col)
    for P, k in (([(196,300),(214,318),(196,356),(190,420),(166,404),(172,336)], .55), ([(216,322),(232,330),(214,384),(198,428),(200,360)], .3), ([(160,250),(182,262),(168,320),(152,336)], .4)):
        a.shape(P, dark, both=True); b = a.box(P, 2)
        for s, Q in ((0, P), (1, mirror(P))): b = a.box(Q, 2); m = np.clip(sdf(Q, X[b], Y[b])*S-3, 0, 1); a.lay(m*k*np.clip(1.15-(Y[b]-min(p[1] for p in Q))/90, 0, 1), c, box=b, glow=glow*.35)
    for w, P in ((1.5, [(204,170),(184,216),(190,248),(160,300),(150,336)]), (1.1, [(196,300),(172,336),(166,404),(190,436)]), (1.6, [(290,263),(262,283),(247,322),(230,368),(207,418),(192,452)]), (.8, [(178,196),(162,250),(152,310)]), (.8, [(216,322),(200,360),(196,404)])): a.line(P, w, col, both=True, glow=glow, halo=3.5)
    for k in range(4): a.line([(152+k*1.5,366+k*9),(163+k*1.5,360+k*9)], 1.5, col, both=True, glow=glow*.8)
    for y in range(300, 420, 5):
        x = 238-(y-300)*.33; a.shape(ring(x, y, .7, 8), c*.45, both=True)
def filigree(a, col, metal=.9):
    for x, y, r, t, q, w in ((178,300,24,1.3,-1.2,1),(186,356,22,1.3,2,-1),(178,404,17,1.2,-1,1),(206,330,12,1.1,1,1),(196,256,14,1.2,.6,-1),(214,384,11,1.1,3,-1),(188,434,10,1.1,.4,1)):
        a.line(spiral(x, y, r, t, q, w), 1.35, col, both=True, taper=2, rough=.25, metal=metal)
        for i in range(4): n = q+i*1.1*w; a.shape(leaf(x+r*math.cos(n), y+r*math.sin(n), r*.5, n+.7*w), col, both=True, rough=.25, metal=metal)
    a.line(curve([(208,214),(190,270),(182,330),(186,390),(196,446)], 16), 1.2, col, both=True, taper=1, rough=.25, metal=metal)
def sunclouds(a, red, white):
    for x, y, k in ((172,300,1.),(196,384,.9),(622,352,1.05),(604,424,.8),(612,176,.55)):
        for dx, dy, l in ((-12,0,30),(4,-9,24),(10,9,26)): a.line([(x+(dx-l/2)*k,y+dy*k),(x+(dx+l/2)*k,y+dy*k)], 5.6*k, white); 
        for dx, dy, l in ((-12,0,30),(4,-9,24),(10,9,26)): a.line([(x+(dx-l/2)*k,y+dy*k),(x+(dx+l/2)*k,y+dy*k)], 4.5*k, red)
def overgrow(a, cols, seed=5):
    r = np.random.default_rng(seed)
    for i in range(620):
        x, y = r.random()*150+136, r.random()*320+140; x = x if r.random() < .5 else 800-x; c = rgb(cols[int(r.random()*len(cols))])*(.55+.6*i/620)
        a.shape(leaf(x, y, 9+r.random()*11, r.random()*6.28, .3), c, rough=.55)
        if i % 3 == 0: a.line([(x,y),(x+4,y+3)], .3, c*.6)
def bow(P0, P1, P2, n=9): return [tuple((1-t)**2*np.array(P0)+2*t*(1-t)*np.array(P1)+t*t*np.array(P2)) for t in np.linspace(0, 1, n)]
def web(a, col, cx=690, cy=150, a0=1.5, a1=3.3, n=13, step=17, w=.7):
    """threads from one corner, each ring sagging towards it"""
    A = np.linspace(a0, a1, n)
    for t in A: a.line([(cx,cy),(cx+420*math.cos(t),cy+420*math.sin(t))], w, col)
    for r in range(step, 380, step):
        for t, u in zip(A, A[1:]): m = (t+u)/2; a.line(bow((cx+r*math.cos(t),cy+r*math.sin(t)), (cx+.8*r*math.cos(m),cy+.8*r*math.sin(m)), (cx+r*math.cos(u),cy+r*math.sin(u))), w*.8, col)
SLASH = curve([(556,130),(586,200),(596,290),(578,390),(560,480)], 14).tolist()+[(690,480),(690,120)]
def slash(a, col, white=None, right=True):
    P = SLASH if right else mirror(SLASH); a.shape(P, col, rough=.35)
    if white: a.line(P[:-2] if right else P[2:], 1.6, white)
def webbed(a, red, thread):
    slash(a, red); keep = a.clip; a.clip = keep*np.clip(far(SLASH)*S+.5, 0, 1); web(a, thread); a.clip = keep
def grime(a, col, seed=7):
    n = noise(26, seed, 5); a.lay(smooth(.56, .63, n)*.8, col, rough=.6)
def city(a, sky, lit, x0=312, x1=488, y1=242, seed=2, sun=None):
    """little skyline for the touch surface"""
    r = np.random.default_rng(seed)
    if sun:
        for i in range(7): b = a.box([(360,165),(440,235)], 0); a.lay(((np.hypot(X[b]-400,Y[b]-203) < 33) & ((Y[b]-170) % 9 < 9-i*.0-np.clip((Y[b]-195)/6,0,6))).astype(float), sun, box=b, glow=.5)
    x = x0
    while x < x1:
        w = 6+r.random()*10; h = 14+r.random()*42*(1-abs(x-400)/160); a.shape([(x,y1),(x,y1-h),(x+w,y1-h),(x+w,y1)], sky)
        for yy in np.arange(y1-h+3, y1-3, 4):
            for xx in np.arange(x+2, x+w-1.5, 3): 
                if r.random() < .4: a.shape([(xx,yy),(xx+1.2,yy),(xx+1.2,yy+1.8),(xx,yy+1.8)], lit[int(r.random()*len(lit))], glow=.7)
        x += w+1
def palms(a, col):
    for x, h, d in ((338,52,5),(352,38,-4),(458,48,-6)):
        P = curve([(x,243),(x+d*.4,243-h*.5),(x+d,243-h)], 8); a.line(P, 1.3, col); tx, ty = P[-1]
        for t in np.linspace(-3.3, .2, 8): a.line(curve([(tx,ty),(tx+9*math.cos(t),ty+7*math.sin(t)-2),(tx+16*math.cos(t),ty+11*math.sin(t)+5)], 6), 1.5, col, taper=2)
def bolt(a, col, x=400, y=192, k=1.): a.shape([(x+u*k,y+v*k) for u, v in ((6,-26),(-15,4),(-2,4),(-7,26),(15,-5),(2,-5))], col, glow=1)
def eyes(a, col):
    for s in (-1, 1): a.line(curve([(400+s*30-10,197),(400+s*30,184),(400+s*30+10,197)], 10), 2.6, col, glow=1.2)
def helm(a, col):
    a.shape(spline([(400,164),(420,170),(428,190),(424,216),(410,226),(406,204),(400,200),(394,204),(390,226),(376,216),(372,190),(380,170)]), col); a.shape([(380,194),(396,199),(396,203),(381,201)], '#f2f2f0'); a.shape([(420,194),(404,199),(404,203),(419,201)], '#f2f2f0')
def castle(a, col, dark='#1b1a1d'):
    k = dict(metal=.9, rough=.25); a.shape([(346,234),(346,218),(454,218),(454,234)], col, **k)
    for x, w, h in ((352,9,26),(368,8,38),(384,12,44),(400,9,60),(416,12,46),(432,8,36),(448,9,26)):
        a.shape([(x-w/2,232),(x-w/2,232-h),(x+w/2,232-h),(x+w/2,232)], col, edge=(dark,.35), **k); a.shape([(x-w*.75,232-h),(x,232-h-w*1.7),(x+w*.75,232-h)], col, edge=(dark,.35), **k)
        for y in range(int(236-h), 214, 11): a.shape(rrect(x, y, 1.8, 4, .9, 4), dark)
    a.shape([(394,234),(394,224),(397,220),(403,220),(406,224),(406,234)], dark)
    for x, y in ((340,172),(372,158),(428,160),(460,176),(352,190)): a.shape([(x,y-3),(x+1,y-1),(x+3,y),(x+1,y+1),(x,y+3),(x-1,y+1),(x-3,y),(x-1,y-1)], col, metal=.9)
def ship(a, col, sail):
    a.shape(bow((354,212),(400,220),(448,206))+bow((436,230),(400,236),(368,230)), col)
    a.line([(384,216),(384,158)], 1, col); a.line([(412,216),(412,164)], 1, col); a.line([(440,212),(458,200)], 1, col)
    for x, y0, y1, w in ((384,162,180,13),(384,183,207,18),(412,168,184,11),(412,187,206,15)): a.shape(bow((x-w*.8,y0),(x,y0-2),(x+w*.8,y0))+bow((x+w,y1),(x+w*.5,y1-7),(x,y1-4))+bow((x,y1-4),(x-w*.5,y1-7),(x-w,y1)), sail)
    a.shape(bow((425,190),(440,196),(455,202))+[(426,207)], sail)
def lotus(a, col):
    for t in (-2.75, -2.35, -1.95, -1.57, -1.19, -.79, -.39): a.shape(leaf(400, 220, 36-9*abs(t+1.57), t, .2), col, glow=.5)
def sigil(a, col, glow=.8):
    for s in (-1, 1): a.line(curve([(400+s*4,168),(400+s*22,186),(400+s*10,206),(400+s*26,226)], 12), 3, col, taper=1, glow=glow)
    a.shape([(400,176),(406,192),(400,214),(394,192)], col, glow=glow)

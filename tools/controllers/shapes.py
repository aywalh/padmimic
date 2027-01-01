"""Outlines and button positions of the three controllers, in padmimic's 800x600 canvas.
Positions match `Geometry` in src/pad.rs. The visible part is x 112..688, y 20..520."""
import numpy as np, math

def spline(P, n=14):
    P = np.array(P, float); N = len(P); o = []
    for i in range(N):
        a, b, c, d = P[i-1], P[i], P[(i+1) % N], P[(i+2) % N]
        t0 = 0; t1 = np.linalg.norm(b-a)**.5; t2 = t1+np.linalg.norm(c-b)**.5; t3 = t2+np.linalg.norm(d-c)**.5
        for t in np.linspace(t1, t2, n, endpoint=False):
            f = lambda p, q, s, e: (p*(e-t)+q*(t-s))/(e-s)
            A, B, C = f(a, b, t0, t1), f(b, c, t1, t2), f(c, d, t2, t3)
            o.append(f(f(A, B, t0, t2), f(B, C, t1, t3), t1, t2))
    return np.array(o)

def curve(P, n=12):
    """open smooth line through the points"""
    P = [np.array(p, float) for p in P]; P = [2*P[0]-P[1]]+P+[2*P[-1]-P[-2]]; o = []
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]):
        for t in np.linspace(0, 1, n, endpoint=False):
            o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.array(o+[P[-2]])

def mirror(P): return [(800-x, y) for x, y in reversed(list(map(tuple, P)))]
def sym(H): return list(H)+[p for p in mirror(H) if abs(p[0]-400) > .5]
def ring(x, y, r, n=72): return [(x+r*math.cos(2*math.pi*i/n), y+r*math.sin(2*math.pi*i/n)) for i in range(n)]

def rrect(x, y, w, h, r, n=8):
    o = []
    for cx, cy, a in ((x+w/2-r, y+h/2-r, 0), (x-w/2+r, y+h/2-r, 90), (x-w/2+r, y-h/2+r, 180), (x+w/2-r, y-h/2+r, 270)):
        for k in range(n+1):
            t = math.radians(a+90*k/n); o.append((cx+r*math.cos(t), cy+r*math.sin(t)))
    return o

def sdf(P, X, Y):
    """distance to the closed outline, positive inside"""
    P = np.asarray(P, float); d = np.full(X.shape, 1e9); ins = np.zeros(X.shape, bool)
    for a, b in zip(P, np.roll(P, -1, 0)):
        e = b-a; t = np.clip(((X-a[0])*e[0]+(Y-a[1])*e[1])/(e@e+1e-12), 0, 1)
        d = np.minimum(d, (X-a[0]-t*e[0])**2+(Y-a[1]-t*e[1])**2)
        if a[1] != b[1]: ins ^= ((a[1] > Y) != (b[1] > Y)) & (X < (b[0]-a[0])*(Y-a[1])/(b[1]-a[1])+a[0])
    return np.where(ins, 1, -1)*np.sqrt(d)

def smooth(a, b, v): t = np.clip((v-a)/(b-a), 0, 1); return t*t*(3-2*t)

PS5 = dict(
    outline=spline(sym([(400,134),(330,134),(290,137),(255,141),(219,149),(196,161),(181,190),(166,230),(153,278),(145,325),(142,367),(144,406),(152,440),(168,459),(192,466),(213,466),(224,454),(236,424),(252,384),(279,364),(312,355),(400,354)])),
    plate=spline(sym([(400,140),(330,140),(301,143),(298,160),(303,196),(311,226),(303,247),(280,262),(262,284),(252,318),(238,362),(216,404),(196,440),(186,480),(300,480),(400,480)])),
    pad=spline(sym([(400,140.5),(330,140.5),(303,143.5),(302,157),(308,200),(317,232),(336,241),(400,242.5)]), 10),
    bumper=spline([(206,160),(210,146),(226,136),(256,131),(284,131),(292,138),(292,160),(250,170)]),
    trigger=spline([(208,126),(209,100),(217,80),(232,70),(248,72),(258,88),(263,108),(265,126),(264,142),(236,146),(209,142)]),
    caps=[(315,299),(482,299)], cap=25, pit=33, faces=[(560,265),(598,228),(522,228),(560,190)], face=16.6,
    dpad=(238,228), menus=[(278,170),(521,170)], home=(400,295), homer=14.9,
    step=30, triggers=[(235,96),(562,96)], bumpers=[(240,147),(556,147)], bumpery=134)
PS4 = dict(
    outline=spline(sym([(400,155),(330,155),(310,157),(290,159),(270,153),(240,149),(214,151),(203,157),(194,171),(180,197),(168,235),(158,274),(149,314),(143,354),(142,388),(146,420),(158,446),(180,459),(207,459),(228,446),(246,420),(258,393),(268,367),(280,346),(302,341),(400,342)])),
    collar=46, discs=[(237,235,63),(563,235,63)],
    pad=rrect(400.5,205,170,96,7),
    bumper=spline([(207,154),(209,144),(222,139),(242,137),(262,139),(274,145),(275,156),(242,166)]),
    trigger=spline([(214,130),(217,108),(224,90),(238,81),(250,82),(261,92),(266,110),(268,130),(258,137),(224,137)]),
    caps=[(316,309),(483,309)], cap=32, pit=35.5, faces=[(563,274),(600,235),(525,235),(563,197)], face=17,
    dpad=(237,235), menus=[(293,183),(506,183)], home=(400,309), homer=12.5,
    step=28, triggers=[(242,106),(558,106)], bumpers=[(242,147),(558,147)], bumpery=143)
XBOX = dict(
    outline=spline(sym([(400,132),(330,132),(280,132),(250,135),(230,144),(213,169),(200,195),(184,235),(166,288),(152,340),(144,380),(141,406),(144,433),(157,459),(177,473),(201,473),(219,459),(242,433),(264,406),(298,381),(328,374),(400,374)])),
    bumper=spline([(240,146),(254,128),(280,119),(310,121),(326,132),(328,150),(280,166)]),
    trigger=spline([(240,117),(241,92),(246,66),(258,48),(275,44),(284,50),(287,76),(290,103),(268,108)], 14),
    caps=[(266,220),(467,298)], cap=32, pit=37, faces=[(534,254),(571,221),(497,220),(534,185)], face=17.4,
    dpad=(331,304), menus=[(362,218),(438,218)], home=(400,166), homer=19.5,
    step=24, triggers=[(264,80),(532,80)], bumpers=[(281,133),(519,133)], bumpery=126)
MODELS = dict(ps5=PS5, ps4=PS4, xbox=XBOX)

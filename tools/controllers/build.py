"""Renders padmimic's controller artwork from code (shapes.py, art.py, themes.py).
blender -b --factory-startup -P build.py -- OUTPUT_FOLDER [width] [samples] [id,id,...]"""
import bpy, numpy as np, math, sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
from shapes import *
import art as AR
from themes import THEMES
A = sys.argv[sys.argv.index('--')+1:]; OUT = os.path.abspath(A[0]); WIDTH = int(A[1]) if len(A) > 1 else 1152; SPP = int(A[2]) if len(A) > 2 else 96; ONLY = A[3].split(',') if len(A) > 3 else None
S = .01
loc = lambda x, y, z=0: ((x-400)*S, -(y-270)*S, z*S)
lin = lambda c: np.where(c <= .04045, c/12.92, ((np.maximum(c, 0)+.055)/1.055)**2.4)

def blur(h, s):
    r = int(3*s)+1; k = np.exp(-.5*(np.arange(-r, r+1)/s)**2); k /= k.sum()
    for ax in (0, 1): p = np.pad(h, [(r, r) if i == ax else (0, 0) for i in (0, 1)], 'edge'); n = h.shape[ax]; h = sum(w*(p[i:i+n] if ax == 0 else p[:, i:i+n]) for i, w in enumerate(k))
    return h
def settle(px, py, d, gx, gy, D):
    """move border points exactly onto the outline (D = distance grid)"""
    st = gx[1]-gx[0]; Gy, Gx = np.gradient(D, st); i = np.clip(np.round((py-gy[0])/st).astype(int), 0, len(gy)-1); j = np.clip(np.round((px-gx[0])/st).astype(int), 0, len(gx)-1)
    n = np.hypot(Gx[i, j], Gy[i, j])+1e-9; return px-d*Gx[i, j]/n, py-d*Gy[i, j]/n
def mesh(name, v, f, mat, uv=False):
    m = bpy.data.meshes.new(name); m.from_pydata(v, [], f); m.update(); o = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(o); m.shade_smooth(); m.materials.append(mat)
    if uv:
        co = np.zeros(len(m.vertices)*3); m.vertices.foreach_get('co', co); co = co.reshape(-1, 3); li = np.zeros(len(m.loops), int); m.loops.foreach_get('vertex_index', li)
        q = np.stack([(co[:, 0]/S+400-112)/576, 1-(-co[:, 1]/S+270-20)/500], 1)[li]; m.uv_layers.new(name='uv').data.foreach_set('uv', q.ravel())
    return o
def field(name, gx, gy, D, Z, mat, edge, eps, uv=False):
    near = D > -(gx[1]-gx[0])*1.5; idx = -np.ones(D.shape, int); idx[near] = np.arange(near.sum()); jj = np.argwhere(near); d = D[near]; px, py = gx[jj[:, 1]].copy(), gy[jj[:, 0]].copy(); z = Z[near].copy()
    o = d < eps; px[o], py[o] = settle(px[o], py[o], d[o], gx, gy, D); z[o] = edge
    a, b, c, e = idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]; ok = (a >= 0) & (b >= 0) & (c >= 0) & (e >= 0)
    return mesh(name, np.stack([(px-400)*S, -(py-270)*S, z*S], 1).tolist(), np.stack([a[ok], b[ok], c[ok], e[ok]], 1).tolist(), mat, uv)
def plate(name, P, z, h, bev, mat, dome=0, st=.45, uv=False):
    P = np.array(P); a, b = P.min(0)-2, P.max(0)+2; gx, gy = np.arange(a[0], b[0]+st, st), np.arange(a[1], b[1]+st, st); X, Y = np.meshgrid(gx, gy); D = sdf(P, X, Y); q = np.clip(D/bev, 0, 1)
    return field(name, gx, gy, D, z+h-bev*(1-np.sqrt(np.clip(1-(1-q)**2, 0, 1)))+dome*smooth(0, 14, D), mat, z+h-bev, st*.55, uv)
def lathe(name, x, y, z, prof, mat, n=96, wob=None):
    v, f = [], []
    for k, (r, h) in enumerate(prof):
        for i in range(n): t = 2*math.pi*i/n; q = r+(wob(t, k) if wob else 0); v.append(loc(x+q*math.cos(t), y+q*math.sin(t), z+h))
    for k in range(len(prof)-1):
        for i in range(n): j = (i+1) % n; f.append((k*n+i, (k+1)*n+i, (k+1)*n+j, k*n+j))
    return mesh(name, v, f, mat)
def tube(name, P, z, w, mat, closed=True):
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = w*S; c.bevel_resolution = 3; c.use_fill_caps = True; s = c.splines.new('POLY'); s.points.add(len(P)-1)
    for p, (x, y) in zip(s.points, P): p.co = (*loc(x, y, z(x, y) if callable(z) else z), 1)
    s.use_cyclic_u = closed; o = bpy.data.objects.new(name, c); c.materials.append(mat); bpy.context.collection.objects.link(o); return o
def rounded(Q, r=3):
    o = []; n = len(Q); Q = [np.array(q, float) for q in Q]
    for i in range(n):
        a, p, b = Q[i-1], Q[i], Q[(i+1) % n]; k = min(r, .45*np.linalg.norm(p-a), .45*np.linalg.norm(b-p)); s, e = p+(a-p)/np.linalg.norm(a-p)*k, p+(b-p)/np.linalg.norm(b-p)*k
        o += [(1-t)**2*s+2*t*(1-t)*p+t*t*e for t in np.linspace(0, 1, 5)]
    return o

class Mat:
    """one principled material whose values change per design"""
    def __init__(s, name, rough=.4, coat=0, bump=0, scale=900):
        s.m = bpy.data.materials.new(name); nt = s.m.node_tree; s.b = nt.nodes['Principled BSDF']; s.b.inputs['Roughness'].default_value = rough; s.b.inputs['Coat Weight'].default_value = coat; s.b.inputs['Coat Roughness'].default_value = .1; s.nt = nt; s.bump = None
        if bump:
            t, c, u = nt.nodes.new('ShaderNodeTexNoise'), nt.nodes.new('ShaderNodeTexCoord'), nt.nodes.new('ShaderNodeBump'); t.inputs['Scale'].default_value = scale; u.inputs['Strength'].default_value = bump; u.inputs['Distance'].default_value = .002
            nt.links.new(c.outputs['Object'], t.inputs['Vector']); nt.links.new(t.outputs[0], u.inputs['Height']); nt.links.new(u.outputs[0], s.b.inputs['Normal']); s.bump = u
    def set(s, col, rough=None, metal=0, coat=None, emit=0):
        v = (*lin(AR.rgb(col)), 1); i = s.b.inputs; i['Base Color'].default_value = v; i['Metallic'].default_value = metal; i['Emission Color'].default_value = v; i['Emission Strength'].default_value = emit
        if rough is not None: i['Roughness'].default_value = rough
        if coat is not None: i['Coat Weight'].default_value = coat

LETTER = dict(A=[[(-5.6,6.4),(0,-6.6),(5.6,6.4)],[(-3.5,2.2),(3.5,2.2)]], B=[[(-4.2,-6.4),(-4.2,6.4)],[(-4.2,-6.4)]+[(.6+3.2*math.cos(t),-3.4+3.0*math.sin(t)) for t in np.linspace(-1.57,1.57,12)]+[(-4.2,-.4)],[(-4.2,-.4)]+[(1.2+3.6*math.cos(t),3.0+3.4*math.sin(t)) for t in np.linspace(-1.57,1.57,12)]+[(-4.2,6.4)]],
    X=[[(-5,-6.4),(5,6.4)],[(5,-6.4),(-5,6.4)]], Y=[[(-5.2,-6.4),(0,.2),(5.2,-6.4)],[(0,.2),(0,6.4)]])

class Pad:
    def __init__(s, kind):
        s.kind = kind; g = s.g = MODELS[kind]; bpy.ops.wm.read_factory_settings(use_empty=True)
        s.shell, s.back = Mat('shell', bump=.22), Mat('back', bump=.22); s.key = [Mat('key%d' % i, .27, .5) for i in range(4)]; s.dp, s.menu, s.home, s.shoulder = Mat('dpad', .27, .5), Mat('menu', .3, .4), Mat('home', .25, .5), Mat('shoulder', .24, .6)
        s.rub, s.rim, s.dark = Mat('rubber', .6, 0, .3, 1300), Mat('rim', .2), Mat('dark', .55); s.ink = [Mat('ink%d' % i, .5) for i in range(4)]; s.small, s.light, s.mark = Mat('small', .5), Mat('light', .4), Mat('mark', .5)
        n = s.shell.nt; c, m = n.nodes.new('ShaderNodeTexImage'), n.nodes.new('ShaderNodeTexImage'); q = n.nodes.new('ShaderNodeSeparateColor'); b = s.shell.b.inputs; s.slots = c, m
        k = n.nodes.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = 2.4
        for a, z in ((c.outputs[0], b['Base Color']), (c.outputs[0], b['Emission Color']), (m.outputs[0], q.inputs[0]), (q.outputs[0], b['Roughness']), (q.outputs[1], b['Metallic']), (q.outputs[2], k.inputs[0]), (k.outputs[0], b['Emission Strength'])): n.links.new(a, z)
        s.regions(); s.model(); s.stage()
    def regions(s):
        g = s.g; X, Y = AR.X, AR.Y; one = lambda d, w=0: np.clip((d-w)*AR.S+.5, 0, 1); s.R = {}
        dp = one(AR.far(g['pad'])) if 'pad' in g else np.zeros(X.shape); ds = one(AR.far(g['plate'])) if 'plate' in g else np.zeros(X.shape)
        if 'discs' in g: ds = np.maximum.reduce([one(r-np.hypot(X-x, Y-y)) for x, y, r in g['discs']])
        s.R = dict(pad=dp, mid=ds*(1-dp), grip=1-np.maximum(ds, dp), all=np.ones(X.shape))
    def model(s):
        g, k = s.g, s.kind; st = .7; gx, gy = np.arange(130, 670, st), np.arange(118, 484, st); X, Y = np.meshgrid(gx, gy); D = sdf(g['outline'], X, Y); hyp = lambda x, y: np.hypot(X-x, Y-y)
        if k == 'ps4':
            for x, y in g['caps']: D = np.maximum(D, g['collar']-hyp(x, y))
        q = np.clip(D/60, 0, 1); H = 46*np.sqrt(np.clip(1-(1-q)**2, 0, 1)); H = np.where(D > 0, H, 0); w = smooth(4, 26, D); H = H*(1-w)+blur(H, 8)*w
        bell = lambda x, y, a, b: np.exp(-((X-x)/a)**2-((Y-y)/b)**2); H += smooth(0, 40, D)*13*(bell(196, 360, 52, 95)+bell(604, 360, 52, 95))
        groove = lambda d, a, b: a*np.exp(-(d/b)**2)
        if k == 'ps5':
            H += smooth(0, 40, D)*5*(bell(238, 228, 70, 60)+bell(560, 228, 70, 60)); H -= groove(sdf(g['plate'], X, Y), 1.7, 1.)*(D > 3); d = sdf(g['pad'], X, Y); H += 1.4*smooth(-.3, 2.2, d)-groove(d+.6, 1.8, .9)
        if k == 'ps4':
            for x, y, r in g['discs']: H += 2.4*smooth(-.5, 2.5, r-hyp(x, y))*smooth(0, 14, D)-groove(r-hyp(x, y)+1.2, 1.2, 1.)
            d = sdf(g['pad'], X, Y); H += 2.2*smooth(-.3, 2.2, d)-groove(d+.8, 2.2, 1.)
            for P in ([(136,392),(160,410),(196,418),(256,412)], [(664,392),(640,410),(604,418),(544,412)]):
                P = curve(P, 60); e = np.full(X.shape, 1e9)
                for a in P: e = np.minimum(e, hyp(*a))
                H -= groove(e, .9, 1.1)*smooth(1, 5, D)
        if k == 'xbox':
            d = 142+.00055*(X-400)**2+13-Y; H -= groove(d, .9, 1.)*(np.abs(X-400) > 26)*(np.abs(X-400) < 150)*(D > 2); x, y = g['dpad']; r = hyp(x, y); H -= 5.5*smooth(41, 34, r)*(1-.35*smooth(30, 0, r))
        hx, hy = g['home']; w = smooth(g['homer']+9, g['homer']+1, hyp(hx, hy)); H = H*(1-w)+w*np.minimum(H[int(round((hy-gy[0])/st)), int(round((hx-gx[0])/st))]+(3 if k == 'xbox' else 1), 60)
        s.H0 = H.copy(); s.gx, s.gy, s.st = gx, gy, st; at = lambda x, y, h=s.H0: h[int(round((y-gy[0])/st)), int(round((x-gx[0])/st))]
        rim = s.rim_w = (3.4, 1.6, 4.2, 2.2) if k == 'xbox' else (1.5, .5, 1.5, .5)      # trench and shadow around a face button
        for x, y in g['faces']: H -= 2.8*smooth(g['face']+rim[0], g['face']+rim[1], hyp(x, y))
        for x, y in g['caps']:
            r = hyp(x, y); p = g['pit']; H += (5 if k != 'ps4' else 4)*np.exp(-((r-p-4)/6.5)**2)*smooth(-1, 5, D); H = np.where(r < p+.5, H-24*smooth(p+.5, p-4, r), H)
        for x, y in g['menus']: d = np.hypot(X-x, np.maximum(np.abs(Y-y)-(0 if k == 'xbox' else 6), 0)); e = 12.6 if k == 'xbox' else 7.4; H -= 1.8*smooth(e, e-1.4, d)
        if k == 'ps4':
            sp = [(400+(i-(6-j)/2)*9, 266+j*7) for j in range(3) for i in range(7-j)]
        else: sp = [(400+(i-2.5)*8, 257+j*8) for i in range(6) for j in range(2)] if k == 'ps5' else []
        for x, y in sp: H -= 2.4*smooth(2.5, 1.5, hyp(x, y))
        s.holes = sp
        field('shell', gx, gy, D, H, s.shell.m, 0, st*.6, True); z = lambda x, y: at(x, y)
        if k == 'ps5':
            for q in (-1, 1): P = np.array(sorted([p for p in g['pad'] if (p[0]-400)*q > 70 and 150 < p[1] < 239], key=lambda p: p[1])); P[:, 0] += 1.6*q; tube('light', P, lambda x, y: z(x, y)+.1, .95, s.light.m, False)
        if k == 'ps4': tube('light', [(x, 172) for x in np.linspace(338, 463, 40)], lambda x, y: z(x, y)+1.9, .8, s.light.m, False)
        r = g['face']
        for i, (x, y) in enumerate(g['faces']):
            n = s.ink[i].m; T = lambda P: [(x+a, y+b) for a, b in P]
            if k == 'xbox':
                zz = at(x, y)-1; lathe('face', x, y, zz, [(0,7.2),(r*.36,7.15),(r*.66,6.8),(r*.85,6.1),(r*.94,5),(r*.99,3.4),(r,1),(r,-4)], s.key[i].m)
                for P in LETTER['ABXY'[i]]: tube('ink', T(P), zz+7, 1.35, n, False)
                continue
            # PlayStation: a flat cap with a soft edge; the symbol fills it and lies flush in the surface
            zz = at(x, y)-1; lathe('face', x, y, zz, [(0,4.5),(r*.5,4.45),(r*.8,4.25),(r*.9,3.9),(r*.96,3.2),(r*.99,2.2),(r,.8),(r,-4)], s.key[i].m); w = r*.056
            for P, closed in ([([(-.46,-.46),(.46,.46)], 0), ([(-.46,.46),(.46,-.46)], 0)], [(ring(0, 0, .6, 96), 1)], [(rrect(0, 0, .98, .98, .05, 4), 1)], [(rounded([(0,-.66),(.62,.4),(-.62,.4)], .05), 1)])[i]:
                o = tube('ink', T([(a*r, b*r) for a, b in P]), 0, w, n, bool(closed)); o.scale.z = .25; o.location.z = (zz+4.4)*S
        x0, y0 = g['dpad']; R = lambda P, t: [(x0+a*math.cos(t)-b*math.sin(t), y0+a*math.sin(t)+b*math.cos(t)) for a, b in P]; zz = at(x0, y0)
        if k == 'xbox':
            c, l = 10.2, 32; lathe('dish', x0, y0, zz-1, [(0,3.6),(20,4.2),(30,5.6),(35,7.4),(36.5,7.2),(37,5)], s.dp.m); plate('cross', rounded([(-c,-l),(c,-l),(c,-c),(l,-c),(l,c),(c,c),(c,l),(-c,l),(-c,c),(-l,c),(-l,-c),(-c,-c)], 2) and [(x0+a, y0+b) for a, b in rounded([(-c,-l),(c,-l),(c,-c),(l,-c),(l,c),(c,c),(c,l),(-c,l),(-c,c),(-l,c),(-l,-c),(-c,-c)], 2)], zz+4, 5, 2.4, s.dp.m, .6)
        else:
            a, b, e = ((13.2, 47, 7) if k == 'ps5' else (12.6, 43, 6))
            for i in range(4):
                t = i*math.pi/2; plate('dpad', R(rounded([(-a+1.8,-b),(a-1.8,-b),(a,-b+2),(a,-21),(1.6,-e),(-1.6,-e),(-a,-21),(-a,-b+2)], 4.5), t), zz, 5.4, 3.2, s.dp.m, .8); o = 38.5 if k == 'ps5' else 55; h = zz+6 if k == 'ps5' else at(*R([(0,-o+2)], t)[0])+.2; plate('arrow', R([(0,-o),(3.6,-o+5.3),(-3.6,-o+5.3)], t), h, .5, .3, s.small.m)
        c = g['cap']; f = c/25
        for x, y in g['caps']:
            zz = at(x, y)-8+(3 if f > 1 else 0); lathe('stem', x, y, zz-14, [(0,14),(15*f,14),(20*f,8),(g['pit']-1,0)], s.dark.m)
            lathe('stick', x, y, zz, [(a*f, b) for a, b in ((0,15.2),(8,15.4),(14,16.2),(17.4,17.6),(19.2,19.6),(21.2,20.6),(23.6,19.8),(25,17.6),(25.2,14.6),(23.6,12),(17,9))], s.rub.m, 288, lambda t, i: .4*math.cos(t*72) if i in (6, 7, 8) else 0); lathe('ring', x, y, zz+.3, [(a*f, b) for a, b in ((15.9,17.0),(16.6,17.9),(17.7,18.7),(18.5,19.1))], s.rim.m, 128)
        for i, (x, y) in enumerate(g['menus']):
            if k == 'xbox':
                lathe('menu', x, y, at(x, y)-1, [(0,3.4),(8,3.2),(10,2.4),(10.8,1),(10.8,-2)], s.menu.m); zt = at(x, y)+2.4
                if i: [tube('small', [(x-4.2, y+q), (x+4.2, y+q)], zt, .5, s.small.m, False) for q in (-3, 0, 3)]
                else: tube('small', rrect(x-1.2, y-1.2, 6, 5, .8, 3), zt, .5, s.small.m); tube('small', rrect(x+1.6, y+1.6, 6, 5, .8, 3), zt, .5, s.small.m)
            else: plate('menu', rrect(x, y, 10.6, 22.6, 5.2), at(x, y)-.6, 3.2, 2.2, s.menu.m, .3)
        x, y = g['home']; r = g['homer']; zz = at(x, y)-.8; lathe('home', x, y, zz, [(0,3.9),(r*.6,3.7),(r*.86,3.2),(r*.97,2.2),(r,.6),(r,-3)], s.home.m); tube('mark', ring(x, y, r*.46), zz+3.75, r*.05, s.mark.m)
        if k == 'ps5': plate('mute', rrect(400, 323, 17, 5, 2.4), at(400, 323)-.2, 1.8, 1.2, s.menu.m)
        if k == 'xbox': plate('share', rrect(400, 247, 26, 13, 6.2), at(400, 247)-1, 3.2, 2, s.menu.m, .2); tube('small', [(395,250),(395,252),(405,252),(405,250)], at(400, 247)+2.5, .5, s.small.m, False); tube('small', [(400,249.5),(400,242.5)], at(400, 247)+2.5, .5, s.small.m, False); tube('small', [(397.4,245),(400,242.3),(402.6,245)], at(400, 247)+2.5, .5, s.small.m, False)
        for m in (list, mirror): plate('bumper', m(map(tuple, g['bumper'])), -4, 13, 8, s.shoulder.m); plate('trigger', m(map(tuple, g['trigger'])), -16, 20, 15, s.back.m)
    def stage(s):
        c = bpy.context.scene; s.sc = c
        def area(x, y, z, size, power, col=(1, 1, 1), sy=None, t=(0, 0, 0)):
            l = bpy.data.lights.new('l', 'AREA'); l.energy = power; l.color = col; l.size = size
            if sy: l.shape = 'RECTANGLE'; l.size_y = sy
            o = bpy.data.objects.new('l', l); o.location = (x, y, z); o.rotation_euler = (Vector(t)-Vector((x, y, z))).to_track_quat('-Z', 'Y').to_euler(); c.collection.objects.link(o)
        area(0, 5.2, 4.2, 6, 300, sy=1.6); area(-3.8, 2.6, 6, 2.4, 150, (1, .97, .93)); area(-6, -.6, 1.3, .8, 170, (.86, .92, 1), 5); area(6, -.6, 1.3, .8, 170, (.86, .92, 1), 5); area(0, -6, 1.6, 7, 150, (.86, .92, 1), 1.2); area(0, .5, 9, 5, 60)
        w = bpy.data.worlds.new('w'); b = w.node_tree.nodes['Background'].inputs; b[0].default_value = (.74, .77, .82, 1); b[1].default_value = .42; c.world = w
        k = bpy.data.cameras.new('c'); k.type = 'ORTHO'; k.ortho_scale = 5.76; k.clip_end = 50; o = bpy.data.objects.new('c', k); o.location = loc(400, 270, 900); c.collection.objects.link(o); c.camera = o
        r = c.render; r.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'HIP'; p.get_devices()
        for d in p.devices: d.use = d.type == 'HIP'
        c.cycles.device = 'GPU' if any(d.use for d in p.devices) else 'CPU'; c.cycles.samples = SPP; c.cycles.use_denoising = True; r.resolution_x = WIDTH; r.resolution_y = round(WIDTH*500/576); r.film_transparent = True; r.use_persistent_data = True; c.view_settings.view_transform = 'Khronos PBR Neutral'; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'
    def dress(s, t):
        g = s.g; a = AR.Art(t['grip'], t.get('rough', .42), t.get('metal', 0)); R = s.R
        if s.kind != 'xbox': a.lay(R['mid'], t.get('mid', t['grip']), t.get('midr', .36), 0); a.lay(R['pad'], t.get('pad', t['grip']), t.get('padr', .45), 0)
        for region, draw in t.get('art', ()): a.clip = None if region == 'all' else R[region] if region != 'body' else R['grip']+R['mid']*(s.kind == 'ps4'); draw(a, np.ones(AR.X.shape))
        a.clip = None; X, Y = AR.X, AR.Y; dim = np.ones(X.shape); hyp = lambda x, y: np.hypot(X-x, Y-y)
        for x, y in g['faces']: dim -= .62*smooth(g['face']+s.rim_w[2], g['face']+s.rim_w[3], hyp(x, y))
        x0, y0 = g['dpad']
        if s.kind == 'xbox': dim -= .6*smooth(41.5, 38.5, hyp(x0, y0))
        else:
            a_, b_, e_ = (13.2, 47, 7) if s.kind == 'ps5' else (12.6, 43, 6); near = np.full(X.shape, -9.)
            for i in range(4): t_ = i*math.pi/2; near = np.maximum(near, AR.far([(x0+p*math.cos(t_)-q*math.sin(t_), y0+p*math.sin(t_)+q*math.cos(t_)) for p, q in ((-a_,-b_),(a_,-b_),(a_,-21),(1.6,-e_),(-1.6,-e_),(-a_,-21))]))
            dim -= .62*smooth(-2.4, -.9, near)
        for x, y in g['menus']: d = np.hypot(X-x, np.maximum(np.abs(Y-y)-(0 if s.kind == 'xbox' else 6), 0)); dim -= .55*smooth(13.2, 11.6, d) if s.kind == 'xbox' else .55*smooth(7.6, 6.2, d)
        x, y = g['home']; dim -= .55*smooth(g['homer']+2.4, g['homer']+.9, hyp(x, y))
        for x, y in g['caps']: q = smooth(g['pit']+.8, g['pit']-.8, hyp(x, y)); a.lay(q, '#08080a', .5, 0, 0)
        for x, y in s.holes: a.lay(smooth(2.6, 1.6, hyp(x, y)), '#050506', .6, 0, 0)
        if s.kind == 'ps5':
            d = AR.far(g['pad']); w = t.get('wrap')
            if w: a.lay(.4*np.exp(-np.abs(d)/4)*(Y > 141), w, glow=.2)          # light runs all the way round the touch surface
            a.lay(smooth(1.6, .5, np.abs(d+.5)), w or '#0b0c10', .5, 0, 1.2 if w else 0); d = AR.far(g['plate']); a.lay(.75*smooth(1.1, .2, np.abs(d))*(1-R['pad']), '#0b0c10', .5, 0, 0)
        if s.kind == 'ps4': d = AR.far(g['pad']); a.lay(smooth(1.7, .6, np.abs(d+.7)), '#0b0c10', .5, 0, 0)
        a.C *= np.clip(dim, 0, 1)[..., None]
        for node, F in zip(s.slots, (a.C, np.stack([a.R, a.M, a.E/1.5], -1))):
            old = node.image; im = bpy.data.images.new('shell', AR.W, AR.H)      # a fresh image: Cycles keeps showing the old pixels of a reused one
            if node is s.slots[1]: im.colorspace_settings.name = 'Non-Color'
            im.pixels.foreach_set(np.clip(np.dstack([F, np.ones(X.shape)])[::-1], 0, 1).astype(np.float32).ravel()); im.update(); im.pack(); node.image = im
            if old: bpy.data.images.remove(old)
        coat = t.get('coat', 0); s.shell.b.inputs['Coat Weight'].default_value = coat; s.shell.b.inputs['Coat Roughness'].default_value = .08; s.shell.bump.inputs['Strength'].default_value = 0 if coat or t.get('metal') or t.get('rough', .42) < .3 else .22
        k = t['key']; k4 = k if isinstance(k, list) else [k]*4; ink = t.get('ink', '#dde1e8'); i4 = ink if isinstance(ink, list) else [ink]*4; glow = t.get('inkglow', .25)
        s.back.set(t.get('trigger', t['grip']), t.get('rough', .42), t.get('metal', 0), coat); s.back.bump.inputs['Strength'].default_value = s.shell.bump.inputs['Strength'].default_value
        for i in range(4): s.key[i].set(k4[i], t.get('keyr', .27 if s.kind == 'xbox' else .36), t.get('keym', 0), .5 if s.kind == 'xbox' else .2); s.ink[i].set(i4[i], emit=glow if AR.rgb(k4[i]).mean() < .5 else 0)
        d = t.get('dpad', k4[0]); s.dp.set(d, t.get('keyr', .27), t.get('keym', 0)); s.menu.set(t.get('menu', d)); s.home.set(t.get('home', t.get('menu', d))); s.shoulder.set(t.get('bumper', d), None, t.get('bumperm', 0)); s.rub.set(t.get('stick', '#1f2024')); s.rim.set(t.get('ring', '#aeb4c0'), .35, 0, emit=.35); s.dark.set('#09090b'); s.small.set(t.get('small', i4[0]), emit=glow); s.mark.set(t.get('mark', i4[0]), emit=glow); s.light.set(t['light'], emit=t.get('lightglow', 2.6))
    def shoot(s, path): s.sc.render.filepath = path; bpy.ops.render.render(write_still=True)

os.makedirs(OUT, exist_ok=True); t0 = time.time()
if os.name == 'nt':                                         # stay out of the way of whatever else is running
    import ctypes; k = ctypes.windll.kernel32; k.GetCurrentProcess.restype = ctypes.c_void_p; k.SetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()), 0x4000)
import json
plain = lambda v: np.asarray(v, float).round(3).tolist() if isinstance(v, (list, tuple, np.ndarray)) else v
data = json.dumps(dict(models={k: {n: plain(v) for n, v in g.items()} for k, g in MODELS.items()}, themes=[{n: t[n] for n in ('id', 'name', 'accent')} for t in THEMES]))
for kind in MODELS:
    T1 = time.time(); todo = [t for t in THEMES if t['id'].split('-')[0] == kind and (t['id'] in ONLY if ONLY else not os.path.exists(os.path.join(OUT, t['id']+'.png')))]
    if not todo: continue
    open(os.path.join(OUT, kind+'.json'), 'w', encoding='utf8').write(data)     # outlines and names for pack.py
    pad = Pad(kind); print('MODELL', kind, round(time.time()-T1, 1), flush=True)
    for t in todo: pad.dress(t); pad.shoot(os.path.join(OUT, t['id']+'.png')); print('BILD', t['id'], round(time.time()-t0, 1), flush=True)

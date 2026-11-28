"""Draw the near field for the Floralia portrait using native SVG paths."""
from __future__ import annotations

from collections import defaultdict
from math import cos, exp, hypot, pi, sin, sqrt
from pathlib import Path
import random


OUT = Path(__file__).resolve().parent
DEFS, ART = [], []
NEXT_ID = 0


def fmt(n):
    value = f"{n:.2f}".rstrip('0').rstrip('.')
    return '0' if value == '-0' else value


def point(v):
    return f"{fmt(v[0])} {fmt(v[1])}"


def unique(stem):
    global NEXT_ID
    NEXT_ID += 1
    return f'fg-{stem}-{NEXT_ID}'


def blend(a, b, amount):
    aa, bb = bytes.fromhex(a[1:]), bytes.fromhex(b[1:])
    return '#' + ''.join(f'{round(x*(1-amount)+y*amount):02x}' for x, y in zip(aa, bb))


def path(d, fill, stroke=None, width=0.6, opacity=None):
    line = f' stroke="{stroke}" stroke-width="{fmt(width)}"' if stroke else ''
    alpha = f' opacity="{fmt(opacity)}"' if opacity is not None else ''
    ART.append(f'<path d="{d}" fill="{fill}"{line}{alpha}/>')


def line(d, color, width, opacity=None):
    path(d, 'none', color, width, opacity)


def group(transform=None, name=None):
    ident = f' id="fg-{name}"' if name else ''
    trans = f' transform="{transform}"' if transform else ''
    ART.append(f'<g{ident}{trans}>')


def end():
    ART.append('</g>')


def gradient(stem, stops, start=(0, 0), finish=(1, 1), user=False):
    ident = unique(stem)
    units = ' gradientUnits="userSpaceOnUse"' if user else ''
    colors = ''.join(f'<stop offset="{fmt(pos)}" stop-color="{color}"/>' for pos, color in stops)
    DEFS.append(f'<linearGradient id="{ident}" x1="{fmt(start[0])}" y1="{fmt(start[1])}" x2="{fmt(finish[0])}" y2="{fmt(finish[1])}"{units}>{colors}</linearGradient>')
    return f'url(#{ident})'


def commands(project, commands_list):
    result = []
    for command, *ps in commands_list:
        result.append(command + ' '.join(point(project(*p)) for p in ps))
    return ' '.join(result)


def add(a, b):
    return a[0] + b[0], a[1] + b[1]


def sub(a, b):
    return a[0] - b[0], a[1] - b[1]


def scale(a, m):
    return a[0]*m, a[1]*m


def unit(a):
    size = hypot(*a) or 1.0
    return scale(a, 1 / size)


def at(a, b, m):
    return add(a, scale(sub(b, a), m))


def normal(a):
    return -a[1], a[0]


def bez(curve, t):
    a, b, c, d = curve
    u = 1-t
    return tuple(u**3*a[i] + 3*u*u*t*b[i] + 3*u*t*t*c[i] + t**3*d[i] for i in range(2))


def tangent(curve, t):
    a, b, c, d = curve
    u = 1-t
    return unit(tuple(u*u*(b[i]-a[i])+2*u*t*(c[i]-b[i])+t*t*(d[i]-c[i]) for i in range(2)))


def make_curve(a, b, bow=0):
    n = normal(unit(sub(b, a)))
    return a, add(at(a, b, .34), scale(n, bow)), add(at(a, b, .72), scale(n, bow*.68)), b


def project_curve(curve, width=1):
    def project(t, w):
        return add(bez(curve, t), scale(normal(tangent(curve, t)), width*w))
    return project


# Ink, lower half, lit half, reflected light. The inks stay chromatic at the edges.
GREENS = {
    'spruce': ('#20474b', '#32675e', '#65927b', '#a1b79a'),
    'teal':   ('#255450', '#4a7d6c', '#84a889', '#b7c7a2'),
    'bottle': ('#2e574e', '#557960', '#8ba17c', '#bdc49a'),
    'reed':   ('#506952', '#76906b', '#9eb28b', '#c4d2a6'),
    'blue':   ('#355f64', '#587f7a', '#8ca9a0', '#c1ceaf'),
    'sage':   ('#547775', '#7e9d8e', '#a8bbaa', '#d1d5b2'),
}
LEAF_PAINT = {key: gradient('leaf', [(0, col[0]), (.46, col[1]), (1, col[2])], (.15, 1), (.75, 0)) for key, col in GREENS.items()}


def stem(curve, width, green='teal', tip=None, glint=True):
    """A tapered, two-edged stem. Curve normals keep both edges on the plant."""
    colors = GREENS[green]
    tip = tip if tip is not None else max(.40, width*.27)
    ns = [normal(tangent(curve, t)) for t in (0, .31, .69, 1)]
    ws = [width*.5, (width*.83+tip*.17)*.5, (width*.35+tip*.65)*.5, tip*.5]
    pp = [add(p, scale(n, w)) for p, n, w in zip(curve, ns, ws)]
    nn = [add(p, scale(n, -w)) for p, n, w in zip(curve, ns, ws)]
    path('M'+point(pp[0])+' C'+' '.join(map(point, pp[1:]))+' L'+point(nn[-1])+' C'+' '.join(map(point, nn[-2::-1]))+' Z', blend(colors[0], colors[1], .56))
    if glint and width > 2.1:
        pp = [add(p, scale(n, .41*w)) for p, n, w in zip(curve, ns, ws)]
        line('M'+point(pp[0])+' C'+' '.join(map(point, pp[1:])), colors[2], min(.95,width*.2), .80)


def leaf(curve, width, green='teal', kind='lance', flip=1, detail=True):
    """Spear, divided buttercup leaf, or chamomile's narrow compound leaflet."""
    ink, shade, light, glint = GREENS[green]
    P = project_curve(curve, width*flip)
    if kind == 'palm':
        outline = [('M',(0,0)), ('Q',(.16,.14),(.34,.67)), ('Q',(.45,.89),(.58,.99)),
            ('L',(.56,.82)), ('Q',(.65,.91),(.73,.85)), ('Q',(.67,.67),(.56,.53)),
            ('L',(.32,.24)), ('Q',(.54,.43),(.77,.38)), ('L',(.75,.27)),
            ('Q',(.90,.28),(1,.015)), ('Q',(.81,.027),(.75,-.18)), ('L',(.80,-.30)),
            ('Q',(.56,-.37),(.37,-.24)), ('Q',(.58,-.45),(.66,-.76)),
            ('L',(.58,-.72)), ('L',(.60,-.91)), ('Q',(.31,-.78),(.21,-.37)), ('Q',(.11,-.14),(0,0)), ('Z',)]
    elif kind == 'tooth':
        outline = [('M',(0,0)),('C',(.17,.09),(.29,.47),(.41,.86)), ('L',(.42,.67)),
            ('Q',(.52,1.01),(.61,.97)), ('L',(.61,.78)), ('Q',(.73,.91),(.83,.71)),
            ('Q',(.94,.5),(1,0)), ('Q',(.86,.03),(.80,-.38)), ('L',(.74,-.74)),
            ('L',(.70,-.64)), ('Q',(.54,-.93),(.48,-.91)), ('L',(.47,-.72)),
            ('Q',(.29,-.73),(.14,-.25)), ('Q',(.05,-.06),(0,0)), ('Z',)]
    else:
        outline = [('M',(0,0)),('C',(.19,.06),(.36,.72),(.50,.93)),('C',(.68,1.08),(.88,.28),(1,0)),
            ('C',(.79,-.02),(.64,-.72),(.46,-.69)),('C',(.24,-.64),(.06,-.11),(0,0)),('Z',)]
    path(commands(P, outline), LEAF_PAINT[green], blend(ink,shade,.48) if width>=5 else None, min(.72,width*.064))
    if width >= 2.1:
        face = [('M',(0,0)),('Q',(.28,.04),(.50,.05)),('Q',(.76,.1),(1,0)),('Q',(.71,.62),(.61,.64)),('Q',(.43,.96),(.30,.50)),('Q',(.13,.18),(0,0)),('Z',)]
        if kind == 'palm':
            face = [('M',(0,0)),('Q',(.57,.0),(1,.015)),('Q',(.78,.18),(.76,.27)),('L',(.70,.26)),('L',(.36,.125)),('Q',(.20,.09),(0,0)),('Z',)]
        path(commands(P,face), light, opacity=.51 if green!='spruce' else .40)
    if width > 4.0 and detail:
        line(commands(P,[('M',(.09,0)),('Q',(.42,.035),(.79,.02))]), glint, min(.89, width*.07), .73)
        if kind == 'palm':
            for r,b,t in ((.48,.72,.20),(.61,.72,.28),(.51,-.62,.23),(.67,.23,.51)):
                line(commands(P,[('M',(t,0)),('Q',((r+t)/2,b*.66),(r,b))]), glint, .55,.62)
        elif width>=9:
            for t,s in ((.28,.64),(.43,.70),(.49,-.42)):
                line(commands(P,[('M',(t,.03)),('Q',(t+.07,s*.72),(t+.16,s))]), blend(glint, light,.4), .48,.66)


def leaf_to(a,b,width,green='teal',kind='lance',bow=0,flip=1):
    leaf(make_curve(a,b,bow),width,green,kind,flip)


def fern(a,b,spread,green='teal',seed=0,bow=0):
    """A twice-divided cosmos leaf with pointed, uneven, hairline segments."""
    rng = random.Random(seed)
    curve = make_curve(a,b,bow)
    length = hypot(*sub(a,b))
    stem(curve, max(1.05,length*.026), green, .20, False)
    for i,t0 in enumerate((.11,.27,.43,.59,.75)):
        for side in (-1,1):
            t = t0 + rng.uniform(-.035,.035) + (side+1)*.017
            root, axis = bez(curve,t), tangent(curve,t)
            n = scale(normal(axis),side)
            span = spread*(.5+.54*sin((t+.15)*pi))*(1-t*.36)*rng.uniform(.82,1.10)
            adv = length*(.27-.07*t)*rng.uniform(.74,1.12)
            tip = add(root,add(scale(axis,adv),scale(n,span)))
            rachis = make_curve(root, tip, side*rng.uniform(-2,4))
            stem(rachis,max(1,length*.017),green,.15,False)
            leaf_to(bez(rachis,.40),tip, max(1.4,span*.112),green,bow=side*2,flip=side)
            forks = ((.16,.48),(.39,.43),(.59,.30)) if i < 3 else ((.28,.4),)
            for j,(subt, fraction) in enumerate(forks):
                joint = bez(rachis,subt)
                adv2 = scale(axis, adv*fraction*rng.uniform(.85,1.30))
                sway = scale(n, span*fraction*(1.05 if j%2==0 else .11))
                smalltip = add(joint,add(adv2,sway))
                leaf_to(joint,smalltip,rng.uniform(1,2.1)*(1-.27*t), green,bow=side*rng.uniform(.2,2.0),flip=side)
    leaf_to(bez(curve,.66),b,max(1.8,spread*.11),green,bow=1)


def spire(curve,span,green,seed,kind='lance',count=6):
    rng = random.Random(seed)
    length = hypot(*sub(curve[-1], curve[0]))
    stem(curve, max(2.2,length*.024),green,.56)
    for j in range(count):
        t = .12 + j*.72/max(1,count-1) + rng.uniform(-.025,.025)
        side = -1 if j%2 else 1
        base, axis = bez(curve,t),tangent(curve,t)
        lateral = span*(.85+.19*sin(pi*t))*(1-.5*t)*rng.uniform(.84,1.16)
        forward = length*(.30-.11*t)*rng.uniform(.75,1.2)
        tip = add(base, add(scale(axis, forward), scale(normal(axis), side*lateral)))
        size = lateral*(.22 if kind=='tooth' else (.31 if kind=='palm' else .17))
        leaf_to(base,tip,size,green,kind,bow=side*rng.uniform(3,10),flip=side)
    leaf_to(bez(curve,.73),curve[-1],span*.105,green,kind,bow=-1)


# The first three colors describe a petal from its folded root to its luminous rim.
PETALS = {
    'peony': ('#b56d8e','#ea9fb0','#ffd5c7','#fff1db','#a76787','#c76f95'),
    'peach': ('#c88786','#f2b3a1','#ffdfbe','#fff2d7','#ad7277','#c77f82'),
    'rose':  ('#ac6286','#e590a6','#f8c0ba','#ffe1c8','#995878','#bd688c'),
    'mauve': ('#946e9d','#cba3c4','#e9c8d5','#fee5dc','#886c91','#a980a2'),
    'lilac': ('#8f7aab','#c1acce','#e2ccdd','#fbe9df','#807491','#a18aaa'),
    'ivory': ('#b59c93','#f0dfcb','#fff4d8','#fff9e8','#a49291','#c7b6a7'),
    'gold':  ('#d19055','#f2bf74','#ffe1a1','#fff0bd','#b98555','#dca35f'),
}


def petal_outline(kind, rng):
    """Contour in distance from the receptacle and distance across the petal."""
    if kind=='daisy':
        nib = rng.uniform(-.24,.14)
        return [('M',(.09,-.08)),('C',(.29,-.18),(.58,-.97),(.82,-.97)),
            ('C',(.94,-1.02),(1.01,-.77),(1.005,-.45)),('Q',(1.032,-.21),(.987,nib)),
            ('Q',(1.024,.21),(.994,.49)),('Q',(1.008,.84),(.93,.83)),
            ('C',(.73,1),(.55,.59),(.44,.43)),('Q',(.22,.23),(.09,.08)),('Z',)]
    if kind=='butter':
        return [('M',(.10,-.06)),('C',(.27,-.24),(.44,-.78),(.69,-.99)),
            ('C',(.88,-1.14),(1.04,-.82),(1.03,-.43)),('Q',(1.10,-.03),(1.025,.20)),
            ('Q',(1.052,.64),(.92,.82)),('C',(.75,1.06),(.56,.85),(.46,.60)),
            ('Q',(.22,.28),(.10,.07)),('Z',)]
    variant = rng.randrange(3)
    ret = [('M',(.065,-.055)),('C',(.27,-.19),(.50,-.70),(.66,-.89)),
        ('C',(.78,-1.02),(.93,-1.10),(.957,-.90))]
    if variant == 0:
        ret += [('Q',(1.012,-.86),(1.005,-.71)),('Q',(1.049,-.54),(1.001,-.41)),
            ('L',(.967,-.30)),('Q',(1.037,-.30),(1.048,-.13)),('Q',(1.075,.09),(1.008,.20)),
            ('L',(.955,.29)),('Q',(1.017,.35),(.996,.49)),('Q',(1.031,.64),(.948,.75))]
    elif variant == 1:
        ret += [('Q',(1.025,-.79),(1.013,-.61)),('Q',(1.018,-.51),(.952,-.36)),
            ('Q',(.994,-.36),(1.022,-.27)),('Q',(1.076,-.14),(1.019,.014)),
            ('Q',(1.080,.17),(1.019,.34)),('L',(.980,.43)),('Q',(1.013,.64),(.942,.77))]
    else:
        ret += [('Q',(.987,-.85),(1.005,-.68)),('L',(.983,-.52)),('Q',(1.045,-.49),(1.037,-.34)),
            ('Q',(1.071,-.20),(1.025,-.075)),('L',(.956,.073)),('Q',(1.025,.071),(1.013,.225)),
            ('Q',(1.061,.39),(1.003,.49)),('Q',(1.010,.68),(.94,.77))]
    ret += [('Q',(.878,.94),(.76,.90)),('C',(.66,.92),(.49,.64),(.38,.41)),
        ('Q',(.21,.14),(.065,.055)),('Z',)]
    return ret


def single_petal(angle, length, width, q, cup, turn, kind, palette, rng, radius, twisted=False):
    e = cos(angle), sin(angle)
    n = normal(e)
    curve = rng.uniform(-.16,.16)*length
    fold = rng.uniform(-.06,.10)*length
    ridge = rng.uniform(1.1,3.6)
    if twisted:
        width *= .72
        turn += 9.0
        fold -= 9.0
    def P(t, u):
        radial = length*t + fold*u*t**2
        lateral = width*u + curve*(t*t) + turn*t*t*t
        x,y = add(scale(e,radial),scale(n,lateral))
        z = cup*(t**1.42)*length + abs(u)*ridge*t + 1.8*sin(pi*max(0,min(1,t)))
        return x,y*q-z
    dark, mid, pale, flash, outline, vein = PETALS[palette]
    lightness = .05 - .18*e[0] - .12*e[1] + rng.uniform(-.16,.12)
    tint = flash if lightness >= 0 else dark
    root_col = blend(dark,mid,.13+rng.uniform(0,.12))
    mid_col = blend(mid,tint,abs(lightness))
    rim_col = blend(pale,flash if lightness >= 0 else mid,min(.42,abs(lightness)*1.32))
    if twisted:
        mid_col = blend(mid_col,dark,.21)
        rim_col = blend(rim_col,mid,.33)
    paint = gradient('corolla', [(0,root_col),(.37,mid_col),(.76,rim_col),(1,blend(rim_col,flash,.26))], P(.09,0), P(1,.12), True)
    shape = petal_outline(kind,rng)
    edge = blend(outline,mid,.30)
    path(commands(P, shape), paint, edge, .68 if kind=='cosmos' else (.90 if kind=='butter' else .85))
    # Translucent folded planes stay inside the outline by following the mid-lamina.
    if kind == 'cosmos':
        wedge = [('M',(.105,-.015)),('Q',(.36,-.17),(.53,-.40)),('L',(.82,-.59)),
            ('Q',(.68,-.30),(.60,-.22)),('L',(.68,-.26)),('Q',(.34,-.055),(.105,-.015)),('Z',)]
        path(commands(P,wedge),vein,opacity=.45 if twisted else .34)
        light_plane = [('M',(.22,.08)),('Q',(.56,.28),(.80,.37)),('L',(.95,.34)),('Q',(.75,.49),(.60,.44)),('Z',)]
        path(commands(P,light_plane),flash,opacity=.41)
        rib_count = 5 if radius >= 40 else 3
        for j in range(rib_count):
            spread = (j/(rib_count-1)-.5)*1.55+rng.uniform(-.05,.05)
            start = rng.uniform(.14,.36)
            finish = rng.uniform(.70,.94) if j!=2 else rng.uniform(.80,.96)
            line(commands(P,[('M',(start,spread*start*.42)),('C',(.44,spread*.29),(.68,spread*.77),(finish,spread))]),vein,rng.uniform(.43,.83),rng.uniform(.53,.84))
        if radius >= 47:
            for side in (-1,1):
                line(commands(P,[('M',(.57,side*.42)),('Q',(.70,side*.72),(.82,side*.84))]),flash,.81,.74)
                line(commands(P,[('M',(.43,side*.17)),('Q',(.56,side*.24),(.68,side*.27))]),flash,.52,.60)
                fork = [('M',(.64,side*.48)),('Q',(.74,side*.67),(.86,side*.73)),
                        ('M',(.74,side*.63)),('Q',(.78,side*.78),(.86,side*.83))]
                line(commands(P,fork),vein,.40,.60)
        if twisted:
            turned_lip = [('M',(.66,.82)),('Q',(.79,.97),(.891,.848)),
                          ('Q',(.90,.78),(.86,.78)),('L',(.735,.80)),('Z',)]
            path(commands(P,turned_lip),flash,opacity=.67)
        line(commands(P,[('M',(.78,-.90)),('Q',(.86,-.981),(.925,-.965))]),flash,1.04,.73)
    elif kind == 'daisy':
        path(commands(P,[('M',(.13,-.012)),('Q',(.61,-.34),(.88,-.57)),('Q',(.59,-.10),(.39,-.05)),('Z',)]),vein,opacity=.38)
        line(commands(P,[('M',(.21,.025)),('Q',(.63,.16),(.92,.15))]),blend(vein,mid,.08),.84,.71)
        line(commands(P,[('M',(.65,.41)),('Q',(.80,.48),(.90,.39))]),flash,1.15,.93)
    else:
        path(commands(P,[('M',(.17,-.015)),('Q',(.47,-.32),(.79,-.52)),('Q',(.56,-.13),(.29,-.05)),('Z',)]),vein,opacity=.51)
        line(commands(P,[('M',(.15,.035)),('Q',(.51,.19),(.75,.30))]),vein,1.13,.62)
        line(commands(P,[('M',(.76,-.78)),('Q',(.92,-.69),(.96,-.47))]),flash,2.18,.84)


def floret_disk(q, kind, rng, small):
    """A low amber receptacle. Each dark mark and bright anther is a native path."""
    rx = {'cosmos':17.6,'daisy':21.0,'butter':20.9}[kind]*rng.uniform(.93,1.05)
    flatten = .27+.69*q
    ry = rx*flatten
    center_y = -1.05
    disk = gradient('pollen',[(0,'#f7d481'),(.35,'#eeb765'),(.72,'#cf9054'),(1,'#b37350')],(.26,.04),(.71,.96))
    def ellipse(t, gain=1.0):
        return rx*cos(t)*gain,(ry*sin(t)*gain)+center_y
    # The outer whorl of tubular florets brushes beyond the curved receptacle.
    if kind == 'cosmos' and not small:
        anthers, filaments = [], []
        for j in range(19):
            angle = (j + rng.uniform(-.28,.28))*2*pi/19
            base = ellipse(angle, .89)
            dx = cos(angle)*rng.uniform(1.2,4.1)
            dy = sin(angle)*rng.uniform(1.1,3.5)-rng.uniform(1.6,3.0)
            tip = add(base,(dx,dy))
            filaments.append(f'M{point(base)}q{point((dx*.72,dy*.35))} {point((dx,dy))}')
            anthers.append(f'M{point(tip)}q.54 -1.07 1.20 -.80q.74 .64 -.24 1.31q-.58 .46 -1.24 .25Z')
        line(' '.join(filaments),'#b77c46',.80)
        path(' '.join(anthers),'#ffde82','#d7a35b',.24)
    # A wavy rim breaks up the perfect oval before the florets are laid on top.
    rim = [ellipse(i*pi/24,1+rng.uniform(-.035,.040)) for i in range(48)]
    path('M'+' L'.join(map(point,rim))+' Z', disk, '#ad7c54', .78)
    bins = defaultdict(list)
    count = (83 if not small else 56) if kind!='butter' else 39
    for i in range(count):
        r = sqrt((i+.5)/count)*.96
        a = i*2.399963+rng.uniform(-.07,.07)
        px,py = ellipse(a,r)
        h = rng.uniform(.62,1.44)*(1 if not small else 1.23)
        w = h*rng.uniform(.70,1.16)
        color = ('#ad754d' if sin(a)>.25 else '#bf884e') if rng.random()<.71 else '#d1934c'
        bins[color].append(f'M{point((px-w,py+.32*h))}q{fmt(.50*w)} {fmt(-1.90*h)} {fmt(1.40*w)} {fmt(-1.26*h)}q{fmt(.63*w)} {fmt(.68*h)} {fmt(.21*w)} {fmt(1.36*h)}z')
        if (r>.52 or rng.random()<.50):
            gleam = '#fff0ab' if sin(a)<.38 else '#f8d98a'
            bins[gleam].append(f'M{point((px-.79*w,py-.27*h))}q{fmt(-.12*w)} {fmt(-1.42*h)} {fmt(.86*w)} {fmt(-1.56*h)}q{fmt(.74*w)} {fmt(.53*h)} {fmt(.20*w)} {fmt(.99*h)}z')
    for col,shapes in bins.items():
        path(' '.join(shapes),col)
    if kind!='butter':
        for j in range(14 if not small else 9):
            a = (j+.15)*2*pi/(14 if not small else 9)+rng.uniform(-.14,.14)
            x,y = ellipse(a,rng.uniform(.88,.99))
            dx,dy = 1.55*cos(a),1.33*sin(a)-.56
            line(f'M{point((x,y))}q{point((dx*.50,dy-1.2))} {point((dx,dy-1.55))}', '#d3924c', .63)
            line(f'M{point((x+dx-.6,y+dy-1.5))}l1.30 -.46', '#ffe4a0',1.35)
    else:
        # Green carpels distinguish the five-petaled buttercups from the composites.
        path(f'M{point((-rx*.27,-1.2))} Q{point((-rx*.29,-ry*.51))} 0 {fmt(-ry*.55)} Q{point((rx*.41,-ry*.42))} {point((rx*.28,.8))}Q0 {fmt(ry*.24)} {point((-rx*.27,-1.2))}Z','#b7a35f')
        for j in range(9):
            x,y=rng.uniform(-rx*.18,rx*.18),rng.uniform(-ry*.40,.3)
            line(f'M{point((x,y))}l.88 -1.65','#f6d381',1.35)


def flower(x,y,radius,palette,q,roll,seed,kind='cosmos',cup=None):
    rng = random.Random(seed)
    n = {'cosmos':rng.choice((7,8,8,8)),'daisy':rng.randint(18,22),'butter':5}[kind]
    cup = (1-q)*.42 + .048 if cup is None else cup
    theta0 = rng.uniform(0, 2*pi/n)
    group(f'translate({x} {y}) rotate({roll}) scale({fmt(radius/100)})')
    edge_side = q<.44 and kind=='cosmos'
    if edge_side:
        path('M-16 -3Q-18 3 -11 7Q-3 15 3 17Q9 9 17 5L23 -10Q12 -3 6 -5L-2 0L-7 -5Z','#567a68','#527164',.8)
        path('M-8 4Q-1 8 2 15Q3 3 12 -1L4 3Z','#89a285')
    petals = []
    for j in range(n):
        ang = theta0 + (j+rng.uniform(-.069,.069))*2*pi/n
        length = rng.uniform(.88,1.07)*100
        width = (pi*100/n)*({'cosmos':1.00,'butter':.87,'daisy':.86}[kind])*rng.uniform(.85,1.13)
        petals.append((ang,length,width, rng.uniform(-8,8),rng.randrange(1<<23), j==n-2 and kind=='cosmos'))
    def draw_one(item):
        a,l,w,tw,ps,twist = item
        single_petal(a,l,w,q,cup,tw,kind,palette,random.Random(ps),radius,twist)
    # A rear petal completes the cupped silhouette before individual rays overlap.
    if edge_side:
        single_petal(-pi/2+.13,87,39,q,cup+.04,0,'cosmos',palette,random.Random(seed+401),radius)
    elif kind == 'cosmos':
        # The inner color of the receptacle is glimpsed through narrow ray gaps.
        skirt = []
        for j in range(n*2):
            t = theta0+j*pi/n
            r = 22.5 if j%2 else 35.5
            skirt.append((cos(t)*r, sin(t)*r*q-cup*r*.6))
        path('M'+' L'.join(map(point,skirt))+' Z', blend(PETALS[palette][0],PETALS[palette][1],.32))
    # The front ray flowers fold over the gold disc in the profile views.
    ordered = sorted(petals,key=lambda v:sin(v[0]))
    if edge_side:
        for item in ordered:
            if sin(item[0])<=.47:
                draw_one(item)
        floret_disk(q,kind,rng,radius<39)
        for item in ordered:
            if sin(item[0])>.47:
                draw_one(item)
        path('M-16 2Q-9 2 -12 -8Q-4 -1 -1 1L0 -8Q4 -2 5 2Q13 -3 16 -5Q13 3 6 7Q0 13 -4 7Z','#82977b','#65816d',.54)
        line('M-7 2Q-3 6 1 7M4 4Q8 3 10 .8','#b0b99a',.86)
    else:
        for item in ordered:
            draw_one(item)
        floret_disk(q,kind,rng,radius<39)
    end()


def bud(x,y,size,roll,palette='mauve',green='teal'):
    root,mid,rim,shine,edge,vein=PETALS[palette]
    ink,shade,light,glint=GREENS[green]
    group(f'translate({fmt(x)} {fmt(y)}) rotate({fmt(roll)}) scale({fmt(size/24)})')
    paint=gradient('bud',[(0,root),(.47,mid),(1,rim)],(.54,1),(.35,.02))
    path('M-.8 1.3C-5.5 -1.1 -10.6 -6.6 -10.2 -12.4C-9.7 -17.6 -6.9 -20.4 -4.8 -20.8Q-3.9 -25.8 -.5 -24.9Q1 -27.3 2.8 -25.4Q7.9 -26.5 7.2 -21.7C11.1 -19.2 10.8 -10.4 7.1 -4.5Q3 1 -.8 1.3Z',paint,edge,.87)
    path('M-7.4 -14.8Q-5.2 -22.6 -2.6 -23.7Q-2.2 -17.2 -3.6 -8.3Q-4.5 -14.3 -7.4 -14.8Z',rim,opacity=.68)
    line('M-3.2 -2.8Q-6.5 -11.8 -2.1 -20.3M1.8 -5.2Q.8 -14.1 4.9 -21.6',vein,.87)
    path('M-1.4 3.8Q-8 .9 -11.4 -8.2L-12.2 -14.0Q-9.4 -12 -5.2 -8.2L-6.6 -15.0Q-.6 -8.8 1.2 -6.6Q4.6 -9.1 6.3 -13.3L5.2 -6.8Q9 -8.3 11.5 -11.4Q10.5 -2 1.0 3.8Z',shade,ink,.83)
    path('M-10.1 -10.3Q-3.7 -6.7 -.2 1.9L1.1 2.3Q.1 -5.0 -4.6 -9.8L-3.9 -6.0Z',light)
    line('M3.2 .9Q6.8 -2.0 8.2 -5.9',glint,.9)
    end()


BLUE_BELL = gradient('bell',[(0,'#8585aa'),(.34,'#aaa7cd'),(.70,'#d6cde1'),(1,'#7f91ad')],(0,.73),(1,.18))
BELL_CAP = gradient('bell-calyx',[(0,'#66887f'),(.63,'#9bad92'),(1,'#738e80')],(0,.7),(1,.22))


def bell(x,y,size,tilt,mirror=False):
    group(f'translate({fmt(x)} {fmt(y)}) rotate({fmt(tilt)}) scale({fmt((-1 if mirror else 1)*size/29)} {fmt(size/29)})')
    # The open flaring lip reveals a few pale orange stigmas beneath the hood.
    path('M-1 -.1C-5 .4 -6.3 5.1 -6.1 10.1Q-5.9 16.6 -12 23.4Q-7.3 24.0 -3.2 23.2L4.1 28.7L8.5 23.7Q12 24.9 15.6 24Q9.1 19.0 8.1 12.5Q7.2 2.9 2.1 .2Z',BLUE_BELL,'#78859d',.83)
    path('M-11.7 23.6Q-6.6 22.3 -2.0 19.4Q.5 21.6 3.8 28.6Q6.7 23.8 7.4 20.8Q11.1 23.2 15.6 23.9Q10.5 25.3 8.2 25.0L3.8 29.8L-1.6 26.3L-4.8 27.3L-4.0 24.5Z','#8c85a8')
    path('M-.8 2.4Q2.7 7.2 1.3 15.8Q1.3 21.2 4.3 25.9Q4.8 18.2 4.4 13.4Q4.5 6.8 .8 2.5Z','#e4d9df',opacity=.75)
    line('M-2.2 3.7Q-4.4 8.3 -3.3 14.8Q-3.2 18.2 -6.8 21.5M4.6 6.2Q6.7 11.5 6.6 16.5','#9590ad',.86)
    line('M.6 25.7Q-.1 28.4 -1.7 30.5M1.7 26.1Q2.0 28.6 1.5 29.8','#d6b482',1.08)
    path('M-.6 -2.1Q2.1 -2.3 4.2 .1L7.5 5.5L2.5 3.5L.7 6.0L-1.0 2.7L-5.1 5.3Q-4.4 1.0 -.6 -2.1Z',BELL_CAP,'#748d82',.55)
    end()

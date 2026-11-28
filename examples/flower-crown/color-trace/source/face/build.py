"""Build the two editable user-space SVG layers, local calibration optional."""
import json, math
from pathlib import Path
from lxml import etree as E
from geometry import ROOT,SPECS,CLIPS,GLINT,beziers,subpath,fmt
from fit_cheeks import base_stops

N='http://www.w3.org/2000/svg'; T=lambda s:'{'+N+'}'+s

def el(parent,tag,**attrs):
    r=E.SubElement(parent,T(tag));r.attrib.update({k.replace('_','-'):str(v) for k,v in attrs.items()});return r

def doc(name,des):
    r=E.Element(T('svg'),nsmap={None:N},width='960',height='960',viewBox='0 0 960 960',version='1.1');el(r,'title').text=name;el(r,'desc').text=des
    return r,el(r,'defs')

def save(doc,path): (ROOT/path).write_bytes(E.tostring(doc,encoding='utf-8',xml_declaration=True,pretty_print=True))
def ref(x):return 'url(#'+x+')'
def hexcol(c):return '#'+''.join('%02x'%max(0,min(255,round(s))) for s in c)
def srgbfilter(defs,name,sigma,expanded=35):
    f=el(defs,'filter',id=name,x=f'-{expanded}%',y=f'-{expanded}%',width=f'{100+2*expanded}%',height=f'{100+2*expanded}%',color_interpolation_filters='sRGB');el(f,'feGaussianBlur',stdDeviation=fmt(sigma))
def group(parent,ident,title=None,**attrs):
    g=el(parent,'g',id=ident,**attrs)
    if title:el(g,'title').text=title
    return g

def grad(defs,ident,xs,cols,y0=0,k=0):
    # t is the oblique eye-coordinate x+k(y-y0).
    diff=xs[-1]-xs[0];x0=xs[0];g=el(defs,'linearGradient',id=ident,gradientUnits='userSpaceOnUse',x1=fmt(x0),x2=fmt(x0+diff/(1+k*k)),y1=fmt(y0),y2=fmt(y0+k*diff/(1+k*k)))
    for x,c in zip(xs,cols):el(g,'stop',offset=fmt((x-x0)/diff*100)+'%',stop_color=hexcol(c))
    return ref(ident)

GEO={k:beziers(spec) for k,spec in SPECS.items()};PATH={k:subpath(v,True) for k,v in GEO.items()};EYES=['left-eye','right-eye'];SMALL=['left-brow','right-brow','nose','mouth']
# Positions of pigment knots, not geometry samples: interpolated in sRGB.
STOPS={
 'left-eye':([327,337,348,359,368,376,386,395,404,412,424,436,447,456],589,-.10),
 'right-eye':([643,656,665,676,689,697,704,714,723,732,741,751,763,772,786],633,.23),
 'left-brow':([411,420,430,439,446,455],558,0),
 'right-brow':([649,658,666,674,684,695],596,0),
 'nose':([520,525.5],623,0),
 'mouth':([502,508,512,519,527,532,539,547,555,563],671,0),
 'left-glint':([377,382,390,398.5],589,0),
 'right-glint':([701,706,716,724,728],635,0)
}
DEFAULTS={'left-eye':[[85,6,2],[99,4,2],[84,2,2],[64,1,3],[54,1,2],[28,6,8],[22,5,6],[25,4,5],[52,3,5],[63,2,4],[63,2,4],[70,2,4],[72,3,5],[75,7,10]],
 'right-eye':[[93,6,10],[93,1,3],[87,2,1],[70,1,2],[65,2,1],[53,6,5],[25,4,6],[22,2,3],[24,3,4],[39,1,0],[54,0,2],[78,0,4],[101,0,0],[100,6,4],[82,15,16]],
 'left-brow':[[235,228,216],[184,173,157],[164,148,132],[153,133,118],[157,141,124],[176,164,148]],
 'right-brow':[[189,178,166],[152,138,127],[137,123,112],[143,128,117],[154,143,130],[173,162,151]],
 'nose':[[166,166,159],[151,150,143]],
 'mouth':[[139,127,118],[121,109,104],[129,113,110],[165,145,139],[144,124,118],[159,140,130],[164,148,140],[148,130,127],[126,110,107],[137,119,120]],
 'left-glint':[[242,232,235],[250,241,243],[250,242,244],[234,223,225]],
 'right-glint':[[235,224,220],[239,224,224],[248,235,240],[244,229,237],[234,222,227]]}
HALO={'left-eye':[126,56,56],'right-eye':[137,65,65],'left-brow':[194,181,161],'right-brow':[196,182,169],'mouth':[187,148,144],'nose':[177,176,164]}
RIMS={'left-eye':[25,12,10],'right-eye':[28,13,11]}
# Relative soft core and halo; blur is in the SOURCE pixel frame, not percentages.
SOFT={'left-eye':.82,'right-eye':.91,'left-brow':1.13,'right-brow':.97,'mouth':.88,'nose':.89,'left-glint':.83,'right-glint':.89}
HALOP={'left-eye':(.26,1.5,2.05),'right-eye':(.29,1.7,2.15),'left-brow':(.33,2.85,2.85),'right-brow':(.28,2.25,2.35),'mouth':(.25,1.2,1.9),'nose':(.18,.85,1.34)}

def tone_defs(side,defs,prefix):
    s=base_stops[side];g=el(defs,'linearGradient',id=prefix+'-skin-'+side,gradientUnits='userSpaceOnUse',x1='0',x2='0',y1=str(s[0][0]),y2=str(s[-1][0]));
    for y,rgb in s:el(g,'stop',offset=fmt(100*(y-s[0][0])/(s[-1][0]-s[0][0]))+'%',stop_color=hexcol(rgb))
    return ref(prefix+'-skin-'+side)

def safe_gates(defs,p):
    # Hard exclusion AND a tiny taper on its skin side, so skin never whites out hair.
    srgbfilter(defs,p+'-safe-soft',1.48,10)
    for side,d in CLIPS.items():
        c=el(defs,'clipPath',id=p+'-safe-'+side,clipPathUnits='userSpaceOnUse');el(c,'path',d=d)
        a=el(defs,'mask',id=p+'-guard-'+side,maskUnits='userSpaceOnUse',x='290',y='525',width='540',height='230')
        el(a,'path',d=d,fill='#fff',stroke='#000',stroke_width='2.2',stroke_linejoin='round',filter=ref(p+'-safe-soft'))

def knockout():
    r,defs=doc('五官 · 局部近白肤底','独立的半透明过渡肤底，仅在五官与腮红区域内部不透明。以皮肤裁剪和内缘羽化保护两侧发丝与脸部轮廓。在主体描图之后、五官图层之前。')
    p='cfk';safe_gates(defs,p)
    broad=el(defs,'radialGradient',id='cfk-patch-fade',gradientUnits='userSpaceOnUse',cx='0',cy='0',fx='0',fy='0',r='1')
    for t,a in [(0,1),(.79,1),(.85,.966),(.91,.62),(.96,.18),(1,0)]:el(broad,'stop',offset=str(t),stop_color='#fff',stop_opacity=str(a))
    srgbfilter(defs,'cfk-fade',2.25,155)
    for side in 'LR':
        fill=tone_defs(side,defs,p);eye,brow=('left-eye','left-brow') if side=='L' else ('right-eye','right-brow')
        m=el(defs,'mask',id='cfk-pass-'+side,maskUnits='userSpaceOnUse',x=300 if side=='L' else 597,y=535 if side=='L' else 569,width=200 if side=='L' else 220,height='180')
        trans='translate(373 636) rotate(-15) scale(76 50)' if side=='L' else 'translate(693 680) rotate(15) scale(87 52)'
        el(m,'circle',cx='0',cy='0',r='1',transform=trans,fill=ref('cfk-patch-fade'))
        for name,w in [(eye,16),(brow,18)]:el(m,'path',d=PATH[name],fill='#fff',stroke='#fff',stroke_linejoin='round',stroke_width=w,filter=ref('cfk-fade'))
        g=group(r,'cfk-paint-'+side,('画面左' if side=='L' else '画面右')+'：局部留白',clip_path=ref('cfk-safe-'+side),mask=ref('cfk-guard-'+side));el(g,'rect',x=300 if side=='L' else 595,y=530 if side=='L' else 565,width=205 if side=='L' else 235,height=195,fill=fill,mask=ref('cfk-pass-'+side))
    m=el(defs,'mask',id='cfk-pass-center',maskUnits='userSpaceOnUse',x='484',y='601',width='100',height='96')
    el(m,'circle',cx='0',cy='0',r='1',transform='translate(523.44 623.52) scale(12.4 12.1)',fill=ref('cfk-patch-fade'))
    el(m,'path',d=PATH['mouth'],fill='#fff',stroke='#fff',stroke_width='13.5',stroke_linejoin='round',filter=ref('cfk-fade'))
    el(r,'rect',id='cfk-center-skin',x='483',y='602',width='100',height='95',fill='#fffffd',mask=ref('cfk-pass-center'))
    save(r,'knockout.svg')


def cheeks(r,defs):
    glazes=json.loads((ROOT/'glazes.json').read_text())
    for side in 'LR':
        g=group(r,'cf-cheek-'+side,('画面左' if side=='L' else '画面右')+'：水彩腮红、细斜纸纹',clip_path=ref('cf-safe-'+side),mask=ref('cf-guard-'+side))
        for i,layer in enumerate(glazes[side]):
            # One very soft rotated radial-gradient glaze or individual thin mark.
            # Compact at ~0.2% peak transmittance so there is no diffuse full-page fill.
            pw=layer['falloff'];extent=(12.6**(1/(2*pw)));ink=hexcol(layer['rgb']);ident='cf-pigment-'+side+'-'+str(i+1)
            rg=el(defs,'radialGradient',id=ident,cx='.5',cy='.5',r='.5');
            for of in [0,.075,.15,.24,.33,.425,.52,.625,.73,.84,.925,1]:
                profile=math.exp(-.5*(of*extent)**(2*pw));op=layer['opacity']*profile if of<1 else 0
                el(rg,'stop',offset=fmt(of*100)+'%',stop_color=ink,stop_opacity=f'{op:.5f}')
            el(g,'circle',id='cf-'+side+'-'+layer['name'],cx=0,cy=0,r=1,transform=f'translate({fmt(layer["cx"])} {fmt(layer["cy"])}) rotate({fmt(layer["angle"])}) scale({fmt(layer["sx"]*extent)} {fmt(layer["sy"]*extent)})',fill=ref(ident))

def build(mode='art', use_fit=True):
    r,defs=doc('五官 · 酒红闭眼与淡彩腮红','原坐标独立透明层。两只闭眼和倾斜四边形高光为不同的贝塞尔路径，眉、鼻、嘴保留不对称；多层径向色晕及细斜暗纹收在真皮肤范围内。')
    fitpath=ROOT/'pigments.json';fit=json.loads(fitpath.read_text()) if (use_fit and fitpath.exists()) else {}
    if mode=='art': safe_gates(defs,'cf');cheeks(r,defs)
    inps=EYES+SMALL if mode=='cal' else (['left-glint','right-glint'] if mode=='lights' else EYES+SMALL+['left-glint','right-glint'])
    for name in inps:
        b='cf-'+name;S=SOFT.get(name,1);px=fit.get(name,{});xs,y0,theta=STOPS[name];k=px.get('k',theta)
        lin=lambda:grad(defs,b+'-ink',xs,px.get('stops',DEFAULTS[name]),y0,k)
        srgbfilter(defs,b+'-soft',S,140)
        if name in EYES+SMALL:
            g=group(r,b,{'left-eye':'画面左闭眼：酒红色带','right-eye':'画面右闭眼：酒红色带','left-brow':'画面左：淡褐眉褶','right-brow':'画面右：淡褐眉褶','mouth':'浅栗色的短嘴线','nose':'极小鼻尖'}[name]);op,sw,sd=HALOP[name];srgbfilter(defs,b+'-bleed',sd,200)
            hc='#0000ff' if mode=='cal' else hexcol(px.get('halo',HALO[name]));el(g,'path',d=PATH[name],fill=hc,stroke=hc,stroke_width=fmt(sw),stroke_linejoin='round',opacity=fmt(op),filter=ref(b+'-bleed'))
            base='#ff0000' if mode=='cal' else lin()
            if name in EYES:
                # The two external borders taper into the wine fill; the middle stays dark,
                # not a second solid black eyebrow. The highlight is added separately.
                clip=el(defs,'clipPath',id=b+'-silhouette',clipPathUnits='userSpaceOnUse');el(clip,'path',d=PATH[name]);srgbfilter(defs,b+'-rim',3.4,100)
                shell=el(g,'g',filter=ref(b+'-soft'));inside=el(shell,'g',clip_path=ref(b+'-silhouette'))
                x1,y1,x2,y2=SPECS[name][0];el(inside,'rect',x=x1-1,y=y1-1,width=x2-x1+2,height=y2-y1+2,fill=base)
                rs='#00ff00' if mode=='cal' else hexcol(px.get('rim',RIMS[name]));rb=el(inside,'g',filter=ref(b+'-rim'),fill='none',stroke=rs,stroke_width='6.7',stroke_linecap='round',opacity='.86')
                seq=GEO[name];top,bottom=(seq[5:10],seq[:3]) if name=='left-eye' else (seq[3:10],seq[13:]);el(rb,'path',d=subpath(top));el(rb,'path',d=subpath(bottom))
            else:el(g,'path',d=PATH[name],fill=base,filter=ref(b+'-soft'))
        else:
            side=name.split('-')[0];g=group(r,b,('画面左' if side=='left' else '画面右')+'：倾斜的四边形光片');base='#fff' if mode=='lights' else lin();el(g,'path',d=GLINT[side],fill=base,filter=ref(b+'-soft'))
    save(r,{'art':'face.svg','cal':'calibration.svg','lights':'light-calibration.svg'}[mode])

if __name__=='__main__':
    import sys
    knockout()
    if 'cal' in sys.argv:build('cal',False);build('lights',False)
    else:build()

"""Combine editable vector groups, pack path coordinates, and verify all paint references."""
from pathlib import Path
import sys,re,copy
from collections import Counter
from lxml import etree as E
D=Path(__file__).resolve().parent;root=D.parent
S='http://www.w3.org/2000/svg';I='http://www.inkscape.org/namespaces/inkscape'
q=lambda n:'{'+S+'}'+n
qi=lambda n:'{'+I+'}'+n
n_re=r'[-+]?(?:\d*\.\d+|\d+\.?\d*)(?:[eE][-+]?\d+)?'
parse_re=re.compile('([A-Za-z])([^A-Za-z]*)')
numbers=re.compile(n_re)

def compact_d(s):
    # Changes coordinates by at most .05 user unit. Relative integer tenths avoid the
    # accumulation of independent rounding errors across a long, finely tapered stroke.
    out=[];x=y=sx=sy=0.;ix=iy=icx=icy=0;last='';wasc=False
    def pair(X,Y):return round(X*10),round(Y*10)
    def emit(cmd,nums,omit=False):
        nonlocal last
        txt=' '.join(str(i) for i in nums).replace(' -','-')
        if omit and cmd==last:out.append(('' if txt.startswith('-') else ' ')+txt)
        else:out.append(cmd+txt)
        last=cmd
    for m in parse_re.finditer(s):
        op=m[1];num=tuple(map(float,numbers.findall(m[2])));low=op.lower()
        if low=='z':
            out.append('z');x=sx;y=sy;ix,iy=pair(x,y);last='z';wasc=False;continue
        per={'m':2,'l':2,'c':6,'h':1,'v':1}.get(low)
        if per is None:raise ValueError('Unexpected path instruction '+op)
        if len(num)%per:raise ValueError('Incomplete path command '+op)
        for k in range(0,len(num),per):
            t=num[k:k+per];ab=(op==op.upper())
            if low=='m':
                x=t[0]+(0 if ab else x);y=t[1]+(0 if ab else y);nx,ny=pair(x,y)
                if k==0:
                    # explicit absolute move allows the editor to keep subpaths independent
                    emit('M',(nx,ny));sx=x;sy=y
                else:emit('l',(nx-ix,ny-iy),True)
                wasc=False
            elif low=='c':
                p1=pair(t[0]+(0 if ab else x),t[1]+(0 if ab else y));p2=pair(t[2]+(0 if ab else x),t[3]+(0 if ab else y));x=t[4]+(0 if ab else x);y=t[5]+(0 if ab else y);nx,ny=pair(x,y)
                if wasc and abs(p1[0]-(2*ix-icx))+abs(p1[1]-(2*iy-icy))<=1:
                    emit('s',(p2[0]-ix,p2[1]-iy,nx-ix,ny-iy),True)
                else:emit('c',(p1[0]-ix,p1[1]-iy,p2[0]-ix,p2[1]-iy,nx-ix,ny-iy),True)
                wasc=True;icx,icy=p2
            else:
                if low=='h':x=t[0]+(0 if ab else x)
                elif low=='v':y=t[0]+(0 if ab else y)
                elif low=='l':x=t[0]+(0 if ab else x);y=t[1]+(0 if ab else y)
                nx,ny=pair(x,y);dx=nx-ix;dy=ny-iy
                if dx==dy==0:pass
                elif dy==0:emit('h',(dx,),True)
                elif dx==0:emit('v',(dy,),True)
                else:emit('l',(dx,dy),True)
                wasc=False
            ix=nx;iy=ny
    return ''.join(out)

def parse(file):return E.parse(str(file),E.XMLParser(remove_blank_text=True,huge_tree=True)).getroot()
def label(g,name):g.set(qi('groupmode'),'layer');g.set(qi('label'),name);return g

def pack(g):
    for p in g.iter(q('path')):
        p.set('d',compact_d(p.get('d')))
    for e in g.iter():
        if e.tag in (q('radialGradient'),q('linearGradient')):
            assert e.get('gradientUnits')=='userSpaceOnUse';e.set('gradientTransform',('scale(10) '+e.get('gradientTransform','')).rstrip())

def face_layer(parent,defs,path,ident,name):
    r=parse(path);layer=label(E.SubElement(parent,q('g'),id=ident),name)
    for c in list(r):
        if c.tag==q('defs'):defs.extend(list(c))
        elif c.tag not in (q('title'),q('desc')):layer.append(c)
    return layer

def main():
    import argparse
    arg=argparse.ArgumentParser();arg.add_argument('output');arg.add_argument('--paint',default=str(D/'paint.svg'));arg.add_argument('--ink',default=str(root/'ink/ink.svg'));arg.add_argument('--face',action='store_true');arg.add_argument('--unpacked',action='store_true');args=arg.parse_args()
    svg=E.Element(q('svg'),nsmap={None:S,'inkscape':I},width='960',height='960',viewBox='0 0 960 960',version='1.1',role='img');svg.set('aria-labelledby','portrait-title portrait-description');svg.set('{http://www.w3.org/XML/1998/namespace}lang','zh-CN')
    E.SubElement(svg,q('title'),id='portrait-title').text='花冠 · 闭眼微笑'
    E.SubElement(svg,q('desc'),id='portrait-description').text='原构图的彩色矢量描摹。银白色长发垂落，紫粉花冠与薄荷绿叶片沿额前展开。人物微笑闭眼，领口饰有天蓝色宝石。图形由分层曲线路径和渐变绘成，不含位图。'
    defs=E.SubElement(svg,q('defs'))
    paint=parse(args.paint)
    if not args.unpacked:pack(paint)
    defs.extend(list(paint.find(q('defs'))))
    paper=paint.find(q('rect'));svg.append(paper)
    glazes=label(E.SubElement(svg,q('g'),id='portrait-underpainting'),'01 · 水彩底色与银发阴影')
    if not args.unpacked:glazes.set('transform','scale(.1)')
    glazes.extend(list(paint.findall(q('g'))))
    ink=parse(args.ink);ink=ink.find(q('g'));label(ink,'02 · 轮廓与墨线')
    if not args.unpacked:pack(ink);ink.set('transform','scale(.1)')
    svg.append(ink)
    if args.face:
        face_layer(svg,defs,root/'face/knockout.svg','expression-paper','03 · 面部肤底')
        face_layer(svg,defs,root/'face/face.svg','expression','04 · 腮红、闭眼和微笑')
    E.indent(svg,space='  ')
    out=Path(args.output);out.write_bytes(E.tostring(svg,xml_declaration=True,encoding='UTF-8',pretty_print=True))
    s=out.read_text();ids=[e.get('id') for e in svg.iter() if e.get('id')];assert len(set(ids))==len(ids),'duplicate IDs';refs=re.findall(r'url\(#([^)]+)\)',s);assert set(refs)<=set(ids),('unresolved paint reference',set(refs)-set(ids));assert not any(E.QName(e).localname in ('image','foreignObject','script') for e in svg.iter() if isinstance(e.tag,str))
    print('saved',out,'bytes',out.stat().st_size,'tags',Counter(E.QName(e).localname for e in svg.iter() if isinstance(e.tag,str)).most_common(15))
if __name__=='__main__':main()

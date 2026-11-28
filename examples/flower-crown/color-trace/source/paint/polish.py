"""Fit the final expression washes in the source coordinate system."""
from pathlib import Path
from lxml import etree as E
import sys
D=Path(__file__).resolve().parent
S='http://www.w3.org/2000/svg'; I='http://www.inkscape.org/namespaces/inkscape'
q=lambda s:f'{{{S}}}{s}'

def elem(parent,tag,**attrib):
    return E.SubElement(parent,q(tag),{k.replace('_','-'):str(v) for k,v in attrib.items()})

def one(doc,ident):return doc.xpath('//*[@id=$ident]',ident=ident)[0]

def polish(svg,blend=True):
    # The units are local to each transformed petal of color. Make them explicit
    # to keep the rendered cheek falloff consistent across SVG renderers.
    for rg in svg.iter(q('radialGradient')):
        if rg.get('id','').startswith('cf-pigment-'):
            rg.attrib.update({'gradientUnits':'userSpaceOnUse','cx':'0','cy':'0','fx':'0','fy':'0','r':'1'})
    for iden in ('left-glint','right-glint'):
        one(svg,'cf-'+iden+'-soft')[0].set('stdDeviation','1.10')
    for iden in ('left-brow','right-brow','mouth','nose'):
        one(svg,'cf-'+iden+'-soft')[0].set('stdDeviation','1.13')
    if not blend:return
    defs=svg.find(q('defs'))
    # Mix two complementary descriptions: continuous color for the face, and the
    # traced contour at the eyelid edges, corner of the mouth, and reflected light.
    mix=elem(defs,'mask',id='face-paint-strength',maskUnits='userSpaceOnUse',x=295,y=530,width=526,height=220)
    elem(mix,'rect',x=295,y=530,width=526,height=220,fill='#e4e4e4')
    for side in ('left','right'):
        path=one(svg,'cf-'+side+'-eye-silhouette')[0].get('d')
        elem(mix,'path',d=path,fill='#a9a9a9',stroke='#303030',stroke_width='6.2',stroke_linejoin='round',filter='url(#cf-'+side+'-eye-soft)')
        glint=one(svg,'cf-'+side+'-glint')[-1].get('d')
        elem(mix,'path',d=glint,fill='#4b4b4b',stroke='#393939',stroke_width='4.7',stroke_linejoin='round',filter='url(#cf-'+side+'-glint-soft)')
    for feature in ('mouth','left-brow','right-brow','nose'):
        base=one(svg,'cf-'+feature)[-1].get('d')
        elem(mix,'path',d=base,fill='#434343',stroke='#434343',stroke_width=8,stroke_linejoin='round',filter=f'url(#cf-{feature}-soft)')
    g=elem(svg,'g',id='expression-painting',mask='url(#face-paint-strength)')
    g.set(f'{{{I}}}groupmode','layer');g.set(f'{{{I}}}label','03 · 五官与腮红')
    for ident,n in [('expression-paper','肤底'),('expression','腮红、眼部高光与微笑')]:
        child=one(svg,ident);child.set(f'{{{I}}}label',n);g.append(child)

if __name__=='__main__':
    svg=E.parse(str(D/'composed-face.svg'),E.XMLParser(remove_blank_text=True,huge_tree=True)).getroot();polish(svg,'unmixed' not in sys.argv)
    E.indent(svg,space='  ')
    out=Path(sys.argv[1]);out.write_bytes(E.tostring(svg,encoding='UTF-8',xml_declaration=True,pretty_print=True));print(out,out.stat().st_size)

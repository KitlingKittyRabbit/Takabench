#!/usr/bin/python3 -s
"""Render actual paths with librsvg, then combine with the exact sRGB base.
Run via /usr/bin/python3 -s verify.py to use the matching system NumPy/SciPy.
"""
from pathlib import Path
import argparse, re, json
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
import cairo, gi
gi.require_version('Rsvg','2.0')
from gi.repository import Rsvg
HERE=Path(__file__).resolve().parent
REF=HERE.parent/'../../function-trace/reference.jpg'

def main():
    parser=argparse.ArgumentParser();parser.add_argument('svg',nargs='?',default='ink.svg')
    parser.add_argument('--scale',default=1,type=int);parser.add_argument('--name',default='')
    a=parser.parse_args();svg=HERE/a.svg;root=ET.parse(svg).getroot()
    assert root.get('viewBox')=='0 0 960 960'
    tags={el.tag.split('}')[-1] for el in root.iter()}
    assert tags<={'svg','g','title','desc','path'}
    assert any(el.get('fill')=='#000' for el in root.iter())
    for el in root.iter():
        assert el.get('fill') in (None,'#000','#000000') and el.get('stroke') in (None,'none')
    im=np.asarray(Image.open(REF).convert('RGB'),dtype=np.float32);v=im.max(2)
    depth=np.maximum(0,1-v/212)
    base=im.copy();nonblack=(v>0)&(v<212);scale=np.ones_like(v);scale[nonblack]=212/v[nonblack]
    base*=scale[:,:,None];base[v==0]=212
    handle=Rsvg.Handle.new_from_file(str(svg)); res=960*a.scale
    surface=cairo.ImageSurface(cairo.FORMAT_ARGB32,res,res);ctx=cairo.Context(surface)
    rect=Rsvg.Rectangle();rect.x=rect.y=0;rect.width=rect.height=res
    ok=handle.render_document(ctx,rect);assert ok
    surface.flush();bgra=np.frombuffer(surface.get_data(),np.uint8).reshape(res,res,4)
    assert bgra[:,:,:3].max()==0, 'Ink contains non-black pixels'
    ink=bgra[:,:,3].astype(np.float32)/255
    if a.scale>1:ink=ink.reshape(960,a.scale,960,a.scale).mean((1,3))
    assert ink[0,0]==0 and np.count_nonzero(ink==0)>960*960*.7
    out=HERE
    pfx=a.name+'-' if a.name else ''
    Image.fromarray(np.uint8(np.rint(ink*255))).save(out/(pfx+'alpha.png'))
    comp=np.uint8(np.clip(np.rint(base*(1-ink[:,:,None])),0,255))
    Image.fromarray(comp).save(out/(pfx+'composite.png'))
    err=np.abs(comp.astype(np.float32)-im);ae=abs(ink-depth)
    masks={'all':np.ones_like(ink,dtype=bool),'ink':depth>.02,'core':depth>.7,'faint':(depth>.01)&(depth<.2)}
    report={'size':[960,960],'svg_bytes':svg.stat().st_size,'path_count':sum(el.tag.endswith('}path') for el in root.iter()),'all_shapes_black':True,'render_scale':a.scale}
    for key,m in masks.items():
        report[key]={'rgb_mae':float(err[m].mean()),'rgb_rmse':float(np.sqrt(np.mean(err[m]**2))),'alpha_mae':float(ae[m].mean()),'alpha_bias':float((ink-depth)[m].mean())}
    report['max_channel_error_percentiles']={k:float(z) for k,z in zip(['50','95','99','99.9'],np.percentile(err.max(2),[50,95,99,99.9]))}
    geom={}; st=np.ones((3,3),bool)
    for th in [.04,.15,.35,.55,.75,.9]:
        ref=depth>=th;inkmask=ink>=th;iou=np.count_nonzero(ref&inkmask)/np.count_nonzero(ref|inkmask)
        re=ref & ~ndi.binary_erosion(ref,st,border_value=1);ie=inkmask & ~ndi.binary_erosion(inkmask,st,border_value=1)
        r=np.count_nonzero(re & ndi.binary_dilation(ie,st))/np.count_nonzero(re)
        p=np.count_nonzero(ie & ndi.binary_dilation(re,st))/np.count_nonzero(ie)
        geom[th]={'iou':round(iou,4),'within1px_boundary_f1':round(2*r*p/(r+p),4)}
    report['geometry']=geom
    def ssim(a,b):
        g=lambda x:ndi.gaussian_filter(x,1.5);m=g(a);n=g(b);z=m*n
        return ((2*z+6.5025)/(m*m+n*n+6.5025)*(2*(g(a*b)-z)+58.5225)/(g(a*a)-m*m+g(b*b)-n*n+58.5225)).mean()
    report['mean_rgb_ssim']=float(np.mean([ssim(im[:,:,i],comp[:,:,i].astype(np.float32)) for i in range(3)]))
    text=json.dumps(report,ensure_ascii=False,indent=2); print(text)
    (out/(pfx+'verification.json')).write_text(text+'\n',encoding='utf8')

if __name__=='__main__':main()

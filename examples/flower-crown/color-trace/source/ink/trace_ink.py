#!/usr/bin/env python3
"""Trace only the multiplicative, neutral ink component of the crown portrait.

The field is sampled in the sRGB code-value domain. A light directional filter
follows rather than crosses ridges; isolated JPEG islands are not preserved.
Continuous isocurves are evaluated on a half-pixel grid, then fitted with true
closed cubic paths. No grid geometry is written. Run in this directory after
    g++ -std=c++17 -O3 -fPIC -shared fit.cpp -o fit.so
"""
from pathlib import Path
from collections import defaultdict
from functools import lru_cache
import argparse, ctypes as ct, time, json
import numpy as np
from PIL import Image
import cv2
import contourpy
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / '../../function-trace/reference.jpg'
# Small optical steps in the faint/near-solid parts of the line. The other
# bands usually fit within a couple of screen pixels of the adjacent bands.
LEVELS = np.array([0,.034,.071,.109,.150,.194,.240,.287,.335,.384,.434,.485,
                   .537,.589,.641,.693,.744,.794,.842,.886,.924,.956,.982,1.])

def field(rgb, tangential, sharp, correction):
    v = rgb.astype(np.float32).max(2)
    depth = (212.0-v)/212.0
    # Keep a little of the negative side: the first ink isocurve should not
    # become a halo in near-white areas. The renderer still only receives black.
    raw = np.maximum(depth,-.052)
    u = cv2.GaussianBlur(raw,(0,0),.42,borderType=cv2.BORDER_REPLICATE)
    sx = ndi.gaussian_filter(depth, .93, order=(0,1), mode='nearest')
    sy = ndi.gaussian_filter(depth, .93, order=(1,0), mode='nearest')
    def g(a): return cv2.GaussianBlur(a,(0,0),1.75,borderType=cv2.BORDER_REPLICATE)
    xx,xy,yy = g(sx*sx),g(sx*sy),g(sy*sy)
    discr = np.hypot(xx-yy,2*xy); coh = discr/(xx+yy+.00015)
    theta = np.arctan2(2*xy,xx-yy)*.5
    tx,ty = -np.sin(theta),np.cos(theta)
    y,x = np.indices(u.shape,dtype=np.float32)
    def sample(a,x,y,cubic=False):
        return cv2.remap(a,x,y,cv2.INTER_CUBIC if cubic else cv2.INTER_LINEAR,
                         borderMode=cv2.BORDER_REPLICATE)
    total = u.copy(); weights=np.ones_like(u)
    for step,weight in ((.78,.865),(1.56,.558),(2.34,.272),(3.12,.098)):
        for sign in [-1,1]:
            # Midpoint tangent prevents straight smoothing across curved locks.
            d = sign*step*tangential*(.43+.63*coh)
            xt=x+d*.5*tx;yt=y+d*.5*ty
            mx=sample(tx,xt,yt);my=sample(ty,xt,yt)
            cos=mx*tx+my*ty
            signflip=np.where(cos<0,-1,1).astype(np.float32)
            mx*=signflip;my*=signflip
            # Tangent vectors have arbitrary signs. Fall back to the centre
            # where the interpolated double-cover representation cancels.
            mlen=np.hypot(mx,my); ok=mlen>.65
            mx=np.where(ok,mx/(mlen+1.e-6),tx);my=np.where(ok,my/(mlen+1.e-6),ty)
            val=sample(u,x+d*mx,y+d*my,True)
            wt=weight*np.exp(-((val-u)/(.31+.06*coh))**2)
            total+=wt*val;weights+=wt
    iso=cv2.GaussianBlur(u,(0,0),.56,borderType=cv2.BORDER_REPLICATE)
    coherent=np.minimum(1,coh*2.2)
    smooth=(total/weights)*coherent+iso*(1-coherent)
    # Restore the slight blur subsequently introduced by raster coverage.
    blur = cv2.GaussianBlur(smooth,(0,0),.9,borderType=cv2.BORDER_REPLICATE)
    smooth=smooth+(smooth-blur)*sharp
    if correction:
        # Pixel coverage compositing of nested edges is slightly darker than
        # sampling the continuous field. It is strongest near steep dark edges.
        gx,gy=np.gradient(smooth); grad=np.hypot(gx,gy)
        smooth-=correction*np.minimum(.055,grad*grad/(np.maximum(.145,1-smooth))*0.065)
    return smooth.astype(np.float32)

def fine_field(u, scale):
    h,w=u.shape
    x=np.arange(w*scale+1,dtype=np.float64)/scale
    y=np.arange(h*scale+1,dtype=np.float64)/scale
    xx,yy=np.meshgrid(x.astype(np.float32)-.5,y.astype(np.float32)-.5)
    fine=cv2.remap(u,xx,yy,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    return x,y,fine

LIB=ct.CDLL(str(HERE/'fit.so'))
DP=np.ctypeslib.ndpointer(np.float64,ndim=2,flags='C_CONTIGUOUS')
LIB.fit_ring.argtypes=[DP,ct.c_int,ct.c_double,ct.c_double,ct.c_double,ct.c_double,DP,ct.c_int]
LIB.fit_ring.restype=ct.c_int
@lru_cache(65536)
def num(i):
    if i<0:return '-'+num(-i)
    q,r=divmod(i,10)
    if not r:return str(q)
    return (str(q) if q else '')+'.'+str(r)

def svg_ring(points,tol,w,h,fair):
    count=len(points)
    if count<4:return '',0,0
    points=np.ascontiguousarray(points,dtype=np.float64)
    out=np.empty((count+2,7),dtype=np.float64)
    n=LIB.fit_ring(points,count,tol,w,h,fair,out,count+2)
    if n<2:return '',0,0
    xy=np.rint(out[:n,1:]*10).astype(np.int32).tolist()
    kinds=out[:n,0].astype(np.uint8).tolist()
    x,y=xy[0][4:]; start=(x,y); buf=['M',num(x),' ',num(y)]; lines=cubics=0
    previous='M'
    for i in range(1,n):
        a,b,c,d,xx,yy=xy[i]
        if kinds[i]==1:
            if i==n-1 and (xx,yy)==start:break
            if (xx,yy)==(x,y): continue
            if yy==y: cmd='h';args=(xx-x,)
            elif xx==x: cmd='v';args=(yy-y,)
            else: cmd='l';args=(xx-x,yy-y)
            lines+=1
        else:
            if (xx,yy)==(x,y)==(a,b)==(c,d):continue
            cmd='c';args=(a-x,b-y,c-x,d-y,xx-x,yy-y);cubics+=1
        buf.append(' ' if cmd==previous else cmd);buf.append(' '.join(num(v) for v in args))
        previous=cmd;x,y=xx,yy
    buf.append('z');return ''.join(buf).replace(' -','-'),lines,cubics

def region(poly):
    x0,y0=poly.min(0);x1,y1=poly.max(0)
    if y1<372:return 'floral-crown'
    if x0>306 and x1<805 and y0>546 and y1<696:return 'facial-details'
    if y0>750 and x0>340 and x1<736:return 'collar-and-jewel'
    if y0>716:return 'lower-locks-and-clothing'
    if x0>235 and y0>282 and y1<618:return 'fringe'
    if x1<375 or x0>740:return 'side-locks'
    return 'connected-contours'

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--tangent',type=float,default=1.0)
    ap.add_argument('--sharp',type=float,default=.28);ap.add_argument('--correction',type=float,default=1.)
    ap.add_argument('--tol',type=float,default=.215);ap.add_argument('--scale',type=int,default=2)
    ap.add_argument('--count',type=int);ap.add_argument('--output',default='ink.svg');ap.add_argument('--fair',default=1.0,type=float)
    args=ap.parse_args(); rgb=np.asarray(Image.open(SRC).convert('RGB'));h,w=rgb.shape[:2]
    assert (w,h)==(960,960)
    fname=HERE/args.output
    if fname.resolve().parent!=HERE: raise ValueError('Output must stay in the ink working directory')
    levels=LEVELS if args.count is None else np.interp(np.linspace(0,1,args.count+1),np.linspace(0,1,len(LEVELS)),LEVELS)
    u=field(rgb,args.tangent,args.sharp,args.correction);x,y,u=fine_field(u,args.scale)
    cg=contourpy.contour_generator(x=x,y=y,z=u,fill_type='OuterOffset',name='serial')
    parts=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 960" width="960" height="960">',
           '  <g id="crown-ink" fill="#000" fill-rule="evenodd" stroke="none">',
           '    <title>花冠头像 · 中性墨线</title>']; log=[]
    for k,(last,new) in enumerate(zip(levels[:-1],levels[1:]),1):
        thr=.5*(new+last);opacity=(new-last)/(1-last)
        regions=defaultdict(list); nr=nl=nc=raw_vertices=0
        rr,offs=cg.filled(thr,10.)
        for p,offset in zip(rr,offs):
            if len(p)<5:continue
            pieces=[]
            for j in range(len(offset)-1):
                ring=p[offset[j]:offset[j+1]]
                area=abs(cv2.contourArea(ring.astype(np.float32)))
                # Specks in nearly-black cores are predominantly JPEG texture.
                # The threshold applies to area, not line length or thickness.
                small=.52+1.05*thr**4
                if area<small:
                    if j==0: break
                    continue
                d,lines,cubs=svg_ring(ring,args.tol*(.95+.17*thr),w,h,args.fair)
                if not d:
                    if j==0:break
                    continue
                pieces.append(d);nr+=1;nl+=lines;nc+=cubs;raw_vertices+=len(ring)
            if pieces: regions[region(p[:offset[1]])].append(''.join(pieces))
        if not regions: continue
        name='veil' if new<.25 else 'line' if new<.75 else 'core'
        parts.append(f'    <g id="ink-{name}-{k:02d}" data-total-alpha="{new:.5f}" fill-opacity="{opacity:.7f}">')
        for tag,paths in regions.items():
            parts.append(f'      <path id="ink-{k:02d}-{tag}" d="'+''.join(paths)+'"/>')
        parts.append('    </g>');log.append((k,round(thr,4),nr,nl,nc,raw_vertices))
    parts+=['  </g>','</svg>'];fname.write_text('\n'.join(parts)+'\n',encoding='utf-8')
    print('threshold rings lines cubics sampled_vertices:',log)
    print('totals:',np.array(log)[:,2:].sum(0).astype(int).tolist(),'bytes:',fname.stat().st_size)
if __name__=='__main__':main()

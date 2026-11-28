#!/usr/bin/env python3
"""Reconstruct this portrait with restricted separable polynomial curves.

Build mode (needs reference.jpg): python trace_portrait.py
Render from saved equations only: python trace_portrait.py --render-only
Dependencies: numpy scipy pillow matplotlib scikit-image
The rendered portrait contains no embedded or displayed source pixels.
"""
from __future__ import annotations
import argparse
import json
import os
import tempfile
from pathlib import Path
from collections import Counter
import numpy as np
from PIL import Image
from scipy import ndimage
from skimage.morphology import skeletonize
os.environ.setdefault('MPLCONFIGDIR', str(Path(tempfile.gettempdir())/'flower-function-mpl'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection

ROOT = Path(__file__).resolve().parent
SIZE = 960
SCALE = 100.0  # x=(u-480)/100, y=(480-v)/100
TOL = 0.70    # maximum dependent-coordinate residual to smoothed samples, pixels


def image_to_math(p):
    p = np.asarray(p, dtype=float)
    return np.stack(((p[..., 0]-480)/SCALE, (480-p[..., 1])/SCALE), axis=-1)


def skeleton_paths(skel):
    """Trace every skeleton edge once; avoid redundant diagonal triangles."""
    yy, xx = np.nonzero(skel)
    coords = set(zip(xx.tolist(), yy.tolist()))
    graph = {}
    for x, y in coords:
        ns = []
        for dx, dy in ((-1,0),(1,0),(0,-1),(0,1),(-1,-1),(1,-1),(-1,1),(1,1)):
            q = (x+dx, y+dy)
            if q not in coords:
                continue
            if dx and dy and ((x+dx,y) in coords or (x,y+dy) in coords):
                continue
            ns.append(q)
        graph[(x,y)] = sorted(ns)
    visited = set()
    paths = []
    edge = lambda a,b: tuple(sorted((a,b)))
    def follow(p, q):
        chain = [p, q]
        visited.add(edge(p,q))
        while len(graph[q]) == 2:
            nxt = graph[q][0] if graph[q][1] == p else graph[q][1]
            if edge(q,nxt) in visited:
                break
            chain.append(nxt)
            visited.add(edge(q,nxt))
            p,q=q,nxt
        return np.array(chain, dtype=float)
    for p in sorted(graph):
        if len(graph[p]) != 2:
            for q in graph[p]:
                if edge(p,q) not in visited:
                    paths.append(follow(p,q))
    for p in sorted(graph):
        for q in graph[p]:
            if edge(p,q) not in visited:
                paths.append(follow(p,q))
    return paths


def smooth_path(p):
    if len(p) < 5:
        return p.copy()
    d = np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    s = np.linspace(0,d[-1],max(3,int(d[-1])+1))
    r = np.column_stack([np.interp(s,d,p[:,k]) for k in (0,1)])
    closed = np.linalg.norm(p[0]-p[-1]) < 1e-6
    sm = ndimage.gaussian_filter1d(r,2.1,axis=0,mode='wrap' if closed else 'nearest')
    if closed:
        sm[-1]=sm[0]
    else:
        # Keep actual junctions shared, while relaxing raster stair-steps.
        w=np.minimum(np.arange(len(r)),np.arange(len(r))[::-1])
        w=np.minimum(1,w/5)[:,None]
        sm=r*(1-w)+sm*w
        sm[0],sm[-1]=p[0],p[-1]
    return sm


def lagrange_eval(nodes, values, t):
    """Evaluate Lagrange basis directly (at most four distinct nodes)."""
    t=np.asarray(t,dtype=float)
    out=np.zeros_like(t)
    for i,(xi,yi) in enumerate(zip(nodes,values)):
        term=np.full_like(t,yi)
        for j,xj in enumerate(nodes):
            if i!=j:
                term *= (t-xj)/(xi-xj)
        out += term
    return out


def classify(p):
    u,v=np.mean(p,axis=0)
    if v < 362 and ((u>220 and v<240) or u>390):
        return 'crown'
    if (315<u<465 and 553<v<628) or (632<u<800 and 593<v<689):
        return 'eyes'
    if 495<u<574 and 652<v<690:
        return 'mouth'
    if v>755 and 295<u<790:
        return 'costume'
    if 275<u<860 and 570<v<764:
        return 'face'
    return 'hair'


def fit_path(p, width, path_id):
    result=[]
    category=classify(p)
    def rec(q):
        if len(q)<2 or np.linalg.norm(np.ptp(q,axis=0))<0.04:
            return
        candidates=[]
        for axis in (0,1):
            d=np.diff(q[:,axis])
            if np.all(d>=-1e-9) or np.all(d<=1e-9):
                candidates.append(axis)
        if candidates:
            axis=max(candidates,key=lambda a:np.ptp(q[:,a]))
            t=q[:,axis]
            z=q[:,1-axis]
            if t[-1]<t[0]:
                t,z=t[::-1],z[::-1]
            # Raster plateaus can have several dependent values. Reject those
            # wider than tolerance instead of silently making a multivalued fit.
            tu,ii,counts=np.unique(t,return_index=True,return_counts=True)
            plateau=max((np.ptp(z[i:i+c]) for i,c in zip(ii,counts)),default=0)
            if len(tu)>1 and plateau<=TOL:
                zu=np.array([np.mean(z[i:i+c]) for i,c in zip(ii,counts)])
                degree=min(3,len(tu)-1)
                if tu[-1]-tu[0] < 3:
                    degree=min(degree,1)
                nodes=np.linspace(tu[0],tu[-1],degree+1)
                vals=np.interp(nodes,tu,zu)
                # Never displace the endpoints: adjacent graphs meet exactly.
                vals[0],vals[-1]=z[0],z[-1]
                pred=lagrange_eval(nodes,vals,t)
                err=float(np.max(np.abs(pred-z)))
                if err<=TOL or len(q)==2:
                    pixels=np.column_stack((nodes,vals)) if axis==0 else np.column_stack((vals,nodes))
                    mp=image_to_math(pixels)
                    mt,mz=(mp[:,0],mp[:,1]) if axis==0 else (mp[:,1],mp[:,0])
                    order=np.argsort(mt)
                    mt,mz=mt[order],mz[order]
                    # Stable shifted-power representation; equivalent to the
                    # exported Lagrange formula, not a regression fit.
                    center=float((mt[0]+mt[-1])/2)
                    coeff=np.polynomial.polynomial.polyfit(mt-center,mz,degree)
                    result.append(dict(axis='x' if axis==0 else 'y',
                        nodes=mt.tolist(),values=mz.tolist(),domain=[float(mt[0]),float(mt[-1])],
                        center=center,coefficients=coeff.tolist(),degree=degree,
                        width=float(width),category=category,path=path_id,
                        fit_error_px=err))
                    return
        middle=len(q)//2
        rec(q[:middle+1])
        rec(q[middle:])
    rec(p)
    return result


def sample_segment(seg,n=65):
    a,b=seg['domain']
    t=np.linspace(a,b,n)
    z=lagrange_eval(seg['nodes'],seg['values'],t)
    return np.column_stack((t,z)) if seg['axis']=='x' else np.column_stack((z,t))


def build():
    image=np.asarray(Image.open(ROOT/'reference.jpg').convert('RGB'))
    if image.shape[:2]!=(SIZE,SIZE):
        raise ValueError('This tracing uses the supplied 960 x 960 source image.')
    gray=np.einsum('ijk,k->ij',image,[0.299,0.587,0.114])
    gray=ndimage.gaussian_filter(gray,.45)
    labels,_=ndimage.label(gray<140)
    sizes=np.bincount(labels.ravel());sizes[0]=0
    mask=sizes[labels]>=15
    # Broad solid eyes and very pale facial strokes are not well represented by
    # a threshold skeleton. Replace only these local regions with hand-sampled
    # low-degree polynomial graphs. All other retained contours are automatic.
    for x0,y0,x1,y1 in [(325,569,461,622),(639,601,793,682),(498,651,568,688),
                         (402,548,462,568),(645,580,700,603),(515,616,530,631),
                         (530,38,790,104)]:
        mask[y0:y1,x0:x1]=False
    skeleton=skeletonize(mask)
    distance=ndimage.distance_transform_edt(mask)
    paths=skeleton_paths(skeleton)
    segments=[]
    lengths=[]
    for pi,p in enumerate(paths):
        length=np.linalg.norm(np.diff(p,axis=0),axis=1).sum()
        if length<5:
            continue
        lengths.append(length)
        xy=np.round(p).astype(int)
        radius=distance[xy[:,1],xy[:,0]]
        width=float(np.clip(np.median(radius)*1.10,1.0,3.5))
        segments+=fit_path(smooth_path(p),width,pi)
    def manual(points,category,width,label,cap='round',stroke=None):
        p=np.asarray(points,dtype=float)
        axis=0 if np.ptp(p[:,0])>=np.ptp(p[:,1]) else 1
        mp=image_to_math(p)
        mt,mz=(mp[:,0],mp[:,1]) if axis==0 else (mp[:,1],mp[:,0])
        order=np.argsort(mt);mt,mz=mt[order],mz[order]
        assert len(np.unique(mt))==len(mt)
        center=float((mt[0]+mt[-1])/2)
        segments.append(dict(axis='x' if axis==0 else 'y',nodes=mt.tolist(),values=mz.tolist(),
            domain=[float(mt[0]),float(mt[-1])],center=center,
            coefficients=np.polynomial.polynomial.polyfit(mt-center,mz,len(mt)-1).tolist(),
            degree=len(mt)-1,width=width,category=category,path=-1,fit_error_px=None,
            label=label,manual=True,cap=cap,stroke=stroke))
    manual([(330,601),(371,590),(413,586),(455,585)],'eyes',21,'左眼','butt')
    manual([(647,617),(691,628),(738,645),(783,660)],'eyes',22,'右眼','butt')
    manual([(378,590),(398,587)],'highlight',5,'左眼高光','butt','#ffffff')
    manual([(702,632),(722,639)],'highlight',5,'右眼高光','butt','#ffffff')
    manual([(505,667),(513,671),(522,672),(532,669)],'mouth',1.7,'嘴部左弧')
    manual([(532,669),(540,674),(551,676),(563,674)],'mouth',1.7,'嘴部右弧')
    manual([(411,558),(433,558),(454,561)],'detail',1.25,'左眉')
    manual([(653,592),(674,595),(693,600)],'detail',1.25,'右眉')
    manual([(524,621),(523,626)],'detail',1.0,'鼻尖')
    manual([(542,84),(577,66),(616,57),(647,64)],'detail',1.25,'顶部发丝左')
    manual([(690,69),(716,80),(744,108),(765,133)],'detail',1.25,'顶部发丝右')
    for i,s in enumerate(segments,1):
        s['id']=f'C{i:04d}'
    conics=[]
    for i,(u,v,r) in enumerate([(364,144,9),(462,205,11),(615,212,10),
                               (767,259,10),(870,238,9),(902,139,10)],1):
        h,k=image_to_math([u,v])
        conics.append(dict(id=f'K{i:02d}',h=float(h),k=float(k),r=r/SCALE,
            category='flower_center',label=f'花心{i}',width=1.25))
    data=dict(title='花冠头像 · 分段拉格朗日函数描图',
        coordinate_map='x=(u-480)/100, y=(480-v)/100',
        viewport=[-4.8,4.8,-4.8,4.8],source_size=[960,960],
        method='dark-ink skeleton; Gaussian path smoothing; adaptive monotone pieces; degree <= 3 Lagrange interpolation',
        tolerance_px=TOL,
        notes=['Each segment is y=P(x) or x=Q(y), restricted to its independent-variable interval.',
               'The portrait is a UNION of separable relations, not a single global f(x)=g(y).',
               'fit_error_px measures error against smoothed skeleton samples, not the original photograph.'],
        segments=segments,conics=conics)
    (ROOT/'curves.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Retained paths:',len(lengths),'segments:',len(segments))
    print('Degrees:',dict(Counter(s['degree'] for s in segments)))
    print('Categories:',dict(Counter(s['category'] for s in segments)))
    return data


COLORS=dict(hair='#292433',crown='#70527a',eyes='#550f24',mouth='#69404b',face='#553540',costume='#4c536d',highlight='#ffffff',detail='#9991a8',flower_center='#b29951')


def render(data):
    segs=data['segments']
    for filename,colored,grid in [('function_portrait.png',False,False),('function_portrait_color.png',True,False),('coordinate_plot.png',True,True)]:
        fig=plt.figure(figsize=(10,10),dpi=180)
        ax=fig.add_axes([.07,.07,.88,.88] if grid else [0,0,1,1])
        # Convert source-pixel widths to point sizes at the display scale.
        factor=(10*72)/960*(.88 if grid else 1)
        for cap in ('round','butt'):
            subset=[s for s in segs if s.get('cap','round')==cap]
            curves=[sample_segment(s) for s in subset]
            widths=[s['width']*factor for s in subset]
            colors=[s.get('stroke') or (COLORS[s['category']] if colored else ('#96909c' if s['category']=='detail' else '#24212a')) for s in subset]
            lc=LineCollection(curves,linewidths=widths,colors=colors,capstyle=cap,joinstyle='round',zorder=3 if cap=='round' else 4)
            ax.add_collection(lc)
        # These are exact separable equations (x-h)^2 = r^2 - (y-k)^2.
        # Sampling the two square-root branches is solely a rendering step.
        for c in data.get('conics',[]):
            t=np.linspace(c['h']-c['r'],c['h']+c['r'],151)
            z=np.sqrt(np.maximum(0,c['r']**2-(t-c['h'])**2))
            for sign in (-1,1):
                ax.plot(t,c['k']+sign*z,color=COLORS['flower_center'] if colored else '#79717a',lw=c['width']*factor,zorder=5)
        ax.set(xlim=(-4.8,4.8),ylim=(-4.8,4.8),aspect='equal')
        if grid:
            ax.set_xticks(np.arange(-4,5));ax.set_yticks(np.arange(-4,5))
            ax.grid(color='#e4e5ed',linewidth=.5,zorder=0)
            ax.axhline(0,color='#a8aabc',lw=.7);ax.axvline(0,color='#a8aabc',lw=.7)
            ax.set_xlabel('x');ax.set_ylabel('y',rotation=0)
            for spine in ax.spines.values():spine.set_color('#d8d8df')
        else:
            ax.axis('off')
        fig.savefig(ROOT/filename,dpi=180,facecolor='white')
        if filename=='function_portrait.png':
            fig.savefig(ROOT/'function_portrait.svg',facecolor='white')
        plt.close(fig)


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--render-only',action='store_true')
    args=ap.parse_args()
    if args.render_only:
        data=json.loads((ROOT/'curves.json').read_text(encoding='utf-8'))
    else:
        data=build()
    render(data)
    print('Rendered mathematical curves without source-image pixels.')

if __name__=='__main__':
    main()

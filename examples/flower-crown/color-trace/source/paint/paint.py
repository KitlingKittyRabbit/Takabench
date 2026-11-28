"""Reconstruct the portrait's transparent color washes as native SVG paths / gradients.
Six triangular gamut sectors put two tints over white; then a shallow neutral wash
restores value. The final dark ink and facial details are separate editable layers.
"""
from pathlib import Path
import ctypes as ct
import html, sys, time, json
import numpy as np
import cv2
from PIL import Image
from scipy import ndimage as ndi
from skimage.measure import find_contours

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
SRC=ROOT/'../../function-trace/reference.jpg'
W=H=960
fit=ct.CDLL(str(HERE/'fitcurve.so')).trace
fit.argtypes=(np.ctypeslib.ndpointer(np.float64,flags='C_CONTIGUOUS'),ct.c_int,ct.c_double,ct.c_double)
fit.restype=ct.c_char_p
PI=['#00ffff','#ff00ff','#ffff00','#ff0000','#00ff00','#0000ff','#000000']
IDS=['cyan','magenta','yellow','red','green','blue','silver']
NAMES=['薄荷与天青 · 冷色底染','紫罗兰 · 花瓣底染','鹅黄 · 暖色底染','蔷薇 · 暖红罩色','玉绿 · 叶片罩色','鸢尾 · 冷紫罩色','银灰 · 发丝与淡墨']

def fmt(x,d=3):
    t=f'{float(x):.{d}f}'.rstrip('0').rstrip('.')
    return t if t not in ('','-0') else '0'

def gblur(a,s):return cv2.GaussianBlur(a,(0,0),s,borderType=cv2.BORDER_REPLICATE)

def trace_contours(a,level,tol=.45,smooth=.64,minarea=2.5,origin=(0,0)):
    # extend boundary color beyond viewBox; the crop is the original framing, not a stroked border
    p=np.pad(np.pad(a,2,mode='edge'),1,mode='constant',constant_values=-1.)
    paths=[]
    for cs in find_contours(p,level,fully_connected='high'):
        if len(cs)<5:continue
        xy=np.ascontiguousarray(cs[:,::-1]); xy[:,0]+=origin[0]-2.5;xy[:,1]+=origin[1]-2.5
        if abs(cv2.contourArea(xy.astype('float32')))<minarea:continue
        result=fit(xy,len(xy),tol,smooth).decode('ascii')
        if result:paths.append(result)
    return ''.join(paths)

def fields_make():
    f=np.array(Image.open(SRC).convert('RGB')).astype(np.float32)
    v=f.max(2)
    # Do not let a couple of dark JPEG chroma codes turn an ink tip into a rainbow.
    c1=cv2.bilateralFilter(f,7,14.,1.55)
    c2=cv2.bilateralFilter(f,11,35.,3.1)
    w=np.clip((105-v)/82.,0,1)[...,None]
    c=c1*(1-w)+c2*w+np.power(w,1.5)*2.5+.04
    hi=c.max(2); lo=c.min(2); md=np.median(c,axis=2)
    fields=[]
    for k in range(3):fields.append(255*np.maximum(0,1-lo/md)*(c[:,:,k]==lo))
    for k in range(3):fields.append(255*np.maximum(0,1-md/hi)*(c[:,:,k]==hi))
    # tiny paper/codec fluctuations disappear, while the drawing's local color remains.
    for j,a in enumerate(fields):
        a=gblur(a.astype(np.float32),.68)
        b=gblur(a,1.6); low=np.clip((97.-v)/80,0,1)*.68
        fields[j]=np.maximum(0,(a*(1-low)+b*low)-.27).astype(np.float32)
    value=cv2.bilateralFilter(v.astype(np.float32),5,4.3,1.4)
    fields.append(np.clip(255.-value,0,43).astype(np.float32))
    return f,v,fields

def silver_fields(a,v):
    # Separate expansive pale shadows from the fast, subpixel transition around ink.
    # Seven nearly coincident full-page silhouettes would otherwise describe the same tip.
    k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(13,13))
    broad=cv2.morphologyEx(a,cv2.MORPH_OPEN,k)
    broad=np.minimum(a,gblur(broad,1.35))
    ridge=255*(a-broad)/np.maximum(1,255-broad)
    # Smooth *along*, not across, the pen edge. With a 1.6 px tangent window
    # this removes JPEG tooth from long silver strands without rounding their ends.
    cov=gblur(v.astype(np.float32),1.);gy,gx=np.gradient(cov)
    xx=gblur(gx*gx,1.6);yy=gblur(gy*gy,1.6);xy=gblur(gx*gy,1.6)
    th=.5*np.arctan2(2*xy,xx-yy);u=-np.sin(th);vv=np.cos(th)
    coherence=np.clip(np.hypot(2*xy,xx-yy)/(xx+yy+2),0,1)**2
    Y,X=np.mgrid[:H,:W].astype(np.float32);acc=ridge.copy();total=np.ones_like(ridge)
    for step,ww in ((1.15,.72),(-1.15,.72),(2.45,.30),(-2.45,.30)):
        samp=cv2.remap(ridge,X+u*step,Y+vv*step,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        wt=ww*coherence*np.exp(-((samp-ridge)/37.)**2);acc+=wt*samp;total+=wt
    return broad,acc/total

def reduce_stops(stops,err=.86):
    used={0,len(stops)-1};todo=[(0,len(stops)-1)]
    while todo:
        l,r=todo.pop()
        if r-l<2:continue
        d=np.abs(stops[l:r+1]-np.linspace(stops[l],stops[r],r-l+1));i=l+int(np.argmax(d))
        if d.max()>err:used.add(i);todo.extend(((l,i),(i,r)))
    return sorted(used)

def pigment_regions(v):
    ink=np.uint8(v<163); kernel=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(3,3));ink=cv2.morphologyEx(ink,cv2.MORPH_CLOSE,kernel)
    _,lab,st,cent=cv2.connectedComponentsWithStats(1-ink,connectivity=4)
    pts=ndi.distance_transform_edt(lab==0,return_distances=False,return_indices=True)
    # extend each closed region from the lighter interior to the medial ink edge
    labels=lab[pts[0],pts[1]]
    result=[]
    for i in range(1,len(st)):
        a=st[i,cv2.CC_STAT_AREA];x,y,w,h=st[i,:4]
        if a<125 or a>58000 or min(w,h)<8:continue
        x0=max(0,x-15);y0=max(0,y-15);x1=min(W,x+w+15);y1=min(H,y+h+15)
        m=labels[y0:y1,x0:x1]==i;b=lab[y0:y1,x0:x1]==i
        if np.sum(m)<160:continue
        result.append((i,x0,y0,m,b))
    return result

def grad_candidates(x,y,a,cen_hint):
    p=np.column_stack((x,y));cent=p.mean(0);pp=p-cent
    weights=np.maximum(a-np.percentile(a,42),0)**1.5+.05
    hi=(p*weights[:,None]).sum(0)/weights.sum()
    eig,axes=np.linalg.eigh(pp.T@pp/len(pp)+.8*np.eye(2));eigenvecs=axes.T
    # gradient slopes / orthogonal axes / direction to blossom heart
    vv=np.linalg.lstsq(pp,a-a.mean(),rcond=None)[0]
    axis_list=[vv,hi-cent,eigenvecs[0],eigenvecs[1],np.array([1.,0.]),np.array([0.,1.])]
    centers=[hi]
    if cen_hint is not None:
        centers.append(cen_hint); axis_list.append(cen_hint-cent)
    seen=[]
    for ax in axis_list:
        length=np.linalg.norm(ax)
        if length<.001:continue
        ax=ax/length
        if any(abs(np.dot(t,ax))>.985 for t in seen):continue
        seen.append(ax);proj=p@ax;mn=proj.min();sp=proj.max()-mn
        if sp<=2:continue
        start=cent+(mn-cent@ax)*ax;end=start+ax*sp
        yield ('linear',(*start,*end)),(proj-mn)/sp
    # radial t is measured along the principal axes of the closed region
    for c in centers:
        for anis in (True,False):
            if anis:
                # keep petal-shaped ellipses from becoming strips when a region is very elongated
                rad=np.sqrt(np.maximum(eig,eig.max()*.07))
            else:rad=np.array([1.,1.])
            M=axes@np.diag(rad)
            rr=np.linalg.norm((p-c)@np.linalg.inv(M).T,axis=1);mx=rr.max()
            if mx<1e-3:continue
            M=M*mx
            yield ('radial',(M[0,0],M[1,0],M[0,1],M[1,1],c[0],c[1])),rr/mx

def tgrid(spec,x,y):
    kind,p=spec
    if kind=='linear':
        x0,y0,x1,y1=p;dx=x1-x0;dy=y1-y0
        return ((x-x0)*dx+(y-y0)*dy)/(dx*dx+dy*dy)
    a,b,c,d,xx,yy=p;det=a*d-c*b
    return np.hypot((d*(x-xx)-c*(y-yy))/det,(-b*(x-xx)+a*(y-yy))/det)

FLOWERS=np.array([(365,146),(462,205),(614,212),(768,257),(871,236),(902,138),(395,25)],float)

def gradient_paints(a,j,regions,v):
    base=np.zeros_like(a);body=[];defs=[]
    for i,x0,y0,mask,interior in regions:
        sh=mask.shape; sl=np.s_[y0:y0+sh[0],x0:x0+sh[1]];s=a[sl]; yy,xx=np.where(interior & (v[sl]>168))
        if len(yy)<125:continue
        vals=s[yy,xx];mag=np.percentile(vals,83)
        if mag<9 or vals.mean()<4.3:continue
        # Choose the best one-dimensional pigment profile within an ink-bounded object.
        y=yy.astype(float)+y0+.5;x=xx.astype(float)+x0+.5
        if len(x)>1600:
            ix=np.linspace(0,len(x)-1,1600).astype(int);x=x[ix];y=y[ix];vals=vals[ix]
        avg=np.array([x.mean(),y.mean()]);nearest=FLOWERS[np.argmin(np.linalg.norm(FLOWERS-avg,axis=1))];hint=nearest if np.linalg.norm(nearest-avg)<105 else None
        nbin=11;tc=np.linspace(0,1,nbin);best=None;bestscore=-1e8
        for spec,t in grad_candidates(x,y,vals,hint):
            iv=np.clip(np.rint(t*(nbin-1)).astype(int),0,nbin-1)
            z=np.array([np.percentile(vals[iv==k],27) if (iv==k).sum()>=2 else np.nan for k in range(nbin)])
            valid=np.isfinite(z)
            if valid.sum()<3:continue
            z=np.interp(tc,tc[valid],z[valid]);z=ndi.gaussian_filter1d(z,.55,mode='nearest')*.86
            g=np.interp(t,tc,z);over=np.maximum(0,g-vals)
            score=(g-5*over).mean()
            if score>bestscore:bestscore=score;best=(spec,z)
        if best is None or bestscore<4.:continue
        spec,stops=best
        Y,X=np.mgrid[y0:y0+sh[0],x0:x0+sh[1]]; t=tgrid(spec,X+.5,Y+.5)
        pos=reduce_stops(stops);g=np.interp(t,tc[pos],stops[pos]).astype(np.float32)
        # Restrict the base wash to places that really carry this pigment. The remainder
        # is traced below, so petals can keep non-radial veins and asymmetries.
        support=(mask&(s+.9>g)&(g>1.2)).astype('float32')
        support=gblur(support,.83)
        if ((support>.5)*g).sum()<3200:continue
        # The local mask is a crop of a region, not an image frame: give it a true empty margin.
        mm=np.pad(support,3)
        path=trace_contours(mm,.50,.48,.59,4,(x0-3,y0-3))
        if not path:continue
        effective=np.clip((support-.5)*1.9+.5,0,1)*g
        base[sl]=np.maximum(base[sl],effective)
        ident=f'w{j}-{i}'
        if np.ptp(stops)<2.8:
            body.append(f'<path fill-opacity="{fmt(stops.mean()/255,5)}" d="{path}"/>')
        else:
            kind,p=spec
            if kind=='linear':
                x1,y1,x2,y2=p;opening=f'<linearGradient id="{ident}" gradientUnits="userSpaceOnUse" x1="{fmt(x1,2)}" y1="{fmt(y1,2)}" x2="{fmt(x2,2)}" y2="{fmt(y2,2)}">';closing='</linearGradient>'
            else:
                opening=f'<radialGradient id="{ident}" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="1" gradientTransform="matrix({" ".join(fmt(q,3) for q in p)})">';closing='</radialGradient>'
            defs.append(opening+''.join(f'<stop offset="{fmt(tc[k])}" stop-color="{PI[j]}" stop-opacity="{fmt(stops[k]/255,5)}"/>' for k in pos)+closing)
            body.append(f'<path fill="url(#{ident})" d="{path}"/>')
    return np.maximum(0,255*(a-base)/np.maximum(1,255-base)),defs,body

def ink_neutral_stub(v):
    # An internal approximation for checking the chromatic reconstruction before the separate ink is ready.
    a=np.maximum(0,1-v/212.)*255;group=['<g id="temporary-value-check" fill="#000" fill-rule="evenodd">'];prev=0
    for lev in [18,46,76,104,132,158,182,203,222,237,248,255]:
        th=(lev+prev)/2;path=trace_contours(a,th,tol=.29,smooth=.39,minarea=1.25)
        if path:group.append(f'<path fill-opacity="{fmt((lev-prev)/(255-prev),5)}" d="{path}"/>')
        prev=lev
    return ''.join(group)+'</g>'

def main():
    start=time.time(); f,v,fields=fields_make();regions=pigment_regions(v);all_defs=[];layers=[]
    print(f'{len(regions)} closed color regions',flush=True)
    for j,a in enumerate(fields):
        if j==6:a,ridge=silver_fields(a,v)
        residual,defs,grad=gradient_paints(a,j,regions,v)
        all_defs.extend(defs)
        fname=IDS[j]; outf=[f'<g id="wash-{fname}" inkscape:groupmode="layer" inkscape:label="{NAMES[j]}" fill="{PI[j]}" fill-rule="evenodd">\n']
        if grad:outf.append('<g id="'+fname+'-glazes">\n'+'\n'.join(grad)+'\n</g>\n')
        if j<6:levels=[4,8.5,13,18,23,28,34,40,47,54,61.5,69,77,85,93.5,102,111,120,130,140,151,162,174,187,200,214,229,243,254]
        else:levels=[3.8,8.1,13.4,20,27,35,43]
        prev=0.;tot=0
        if j<6:residual=gblur(residual.astype('float32'),.37)
        for lev in levels:
            if not (residual>(lev+prev)*.5).any():break
            th=(lev+prev)/2
            if j<6:
                tol=.46 if th<10 else .43;smooth=.67 if th<35 else .60;area=4.8 if th<8 else 2.9
            else:tol=.47;smooth=.59;area=6.5
            path=trace_contours(residual,th,tol,smooth,area)
            if path:outf.append(f'<path fill-opacity="{fmt((lev-prev)/(255-prev),5)}" d="{path}"/>\n');tot+=len(path)
            prev=lev
        if j==6:
            # At a strong outline these passes lie within one display pixel of each other.
            # The broad, low-contrast silver shading was already modeled separately.
            prev=0.
            for lev in [8,24,42.7]:
                path=trace_contours(ridge,(lev+prev)/2,.45,.58,4.5)
                if path:outf.append(f'<path fill-opacity="{fmt((lev-prev)/(255-prev),5)}" d="{path}"/>\n');tot+=len(path)
                prev=lev
        outf.append('</g>\n');layers.append(''.join(outf));print(f'{fname}: {len(grad)} fitted glazes; {tot:,} contour characters ({time.time()-start:.1f}s)',flush=True)
    head='<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="960" height="960" viewBox="0 0 960 960" version="1.1">\n'
    head=head.replace('www.inkscape.org/namespaces/inkscape','www.inkscape.org/namespaces/inkscape')
    content='<defs>\n'+'\n'.join(all_defs)+'\n</defs>\n<rect id="paper" width="960" height="960" fill="#fff"/>\n'+''.join(layers)
    (HERE/'paint.svg').write_text(head+content+'</svg>\n')
    if 'stub' in sys.argv:(HERE/'test-full.svg').write_text(head+content+ink_neutral_stub(v)+'</svg>\n')
    print(f'{len(all_defs)} gradients; {len(content):,} chars. Done.',flush=True)
if __name__=='__main__':main()

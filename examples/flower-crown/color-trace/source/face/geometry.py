"""Sub-pixel contour fitting for broad eyelid ribbons and small features.
Editable cubic knots are chosen manually at turns; the marker placement is from
one image-coordinate contour, *not* a tiling or a bitmap approximation.
"""
from pathlib import Path
from PIL import Image
import numpy as np
from scipy.ndimage import gaussian_filter,gaussian_filter1d
from skimage.measure import find_contours
from scipy.optimize import lsq_linear

ROOT=Path(__file__).resolve().parent
SRC=np.asarray(Image.open(ROOT.parent/'../../function-trace/reference.jpg')).astype(float)

# These clips are forgiving on the interior, tight but slightly inset at hair.
# They do not draw or replace the facial outline.  Separate left and right clips
# matter at the pale lock tip immediately above and outside the right eye.
CLIPS={
 'L': 'M 321.8 583.1 C 325.8 583.5 331.6 583.3 336.4 580.3 C 337.5 577.3 338.0 573.8 339.5 571.8 C 358 558 387 548.5 407.5 545.9 C 427 544.9 454 546.5 472 550 C 479 568 484 587 479 606 C 468 634 453 670 431 686 C 399 692 363 687 344 679.5 C 339 675 334.3 669.5 332 663.1 C 331.2 661.8 330.8 660.7 330.5 659.7 C 333.2 660.7 336.7 661.1 339.7 660.7 C 336.2 654.6 333 647.6 330.9 640.9 C 328.7 633.6 325.5 625.4 323.3 617.1 C 321.9 612.7 320.3 608.2 319.8 604.2 C 321.6 604.8 323.9 605.3 325.5 605.4 C 324.1 600.5 322.2 594.8 321.8 590.3 Z',
 'R': 'M 611 617 C 614.5 602 623 585.2 637 581.5 C 658 577.8 684 576.8 704 578.5 C 716 583.4 727 596.9 738 605 C 747.8 612.2 762 615.7 771.6 611.8 C 781.6 607.8 790.9 601.5 802.4 598.9 L 808.3 600.2 C 807.3 613.8 802.1 629.3 798.1 639.9 C 794.5 650.7 788.8 662.4 785.5 671.9 L 782.7 678.4 C 778.6 687.4 766.2 695.1 757.1 701.8 C 752.5 705 747.4 707.1 742.7 709.4 L 734.1 712.4 C 737.3 716 742.3 718.1 748.4 719.7 C 740 729.3 719.4 738.1 693 738.3 L 607 732.4 C 600 694 601.2 647 611 617 Z'
}
# ROI, 50% threshold, hand-chosen knot locations in traversal order, contour sigma.
SPECS={
 'left-eye': ((324,567,466,621),123,[(332.7,616.4),(367,607.7),(408.5,600.5),(453.2,595.4),(455.1,593.5),(455.9,577.0),(452.0,574.3),(411,573.1),(353,579.6),(329.4,588.8),(328.1,592.4),(334.6,608.8)],.57),
 'right-eye': ((635,602,793,679),123,[(766.5,674.6),(770.1,668.6),(775,664.9),(786.1,652.3),(784.2,648.4),(771.8,643.5),(752.9,634.1),(709.2,618.4),(671.1,609.1),(646.0,607.1),(645.1,609.0),(647.2,615.1),(645.8,620.1),(643.2,623.1),(644.4,626.5),(675.1,635.4),(702.5,645.3),(733.0,658.1),(756.4,670.7)],.7),
 'left-brow': ((403,547,464,568),203,[(452.8,561.4),(440.5,556.6),(422.0,555.2),(415.7,558.7),(432,560.2),(448.9,562.4)],.97),
 'right-brow': ((639,585,701,604),201,[(692.7,600.4),(675.8,594.6),(657.2,591.5),(653.9,593.2),(662,596.1),(678.8,598.9),(688.5,601.0)],.94),
 'mouth': ((496,651,573,687),196,[(563.6,674.8),(561.4,672.2),(552.8,675.0),(543.9,674.4),(531.2,667.0),(518.1,669.9),(505,663.7),(503.1,665.7),(510.2,672.2),(518.8,674.3),(530.5,671.4),(544.8,677.7),(554.8,678.0)],.8),
 'nose': ((512,605,540,635),208,[(525.1,623.9),(524.1,620.6),(521.6,622.8),(521.6,624.8),(523.6,625.9)],.85)
}
# Faceted light glints: four directionally distinct edges, not round catchlights.
GLINT={'left': 'M 378.05 587.94 Q 378.48 587.13 380.72 586.54 C 385.04 585.48 392.00 584.08 397.10 584.07 Q 398.73 584.04 398.52 586.19 L 397.83 590.13 Q 397.62 591.02 395.50 591.56 L 380.49 594.21 Q 378.24 594.51 377.77 592.67 L 377.42 590.57 Q 377.27 589.43 378.05 587.94 Z',
       'right': 'M 702.33 627.73 Q 703.12 626.65 705.09 627.44 C 712.40 629.60 719.01 632.13 725.92 634.47 Q 727.59 634.94 727.61 636.40 L 727.49 639.66 Q 727.60 641.85 725.46 641.03 L 705.43 633.59 Q 702.78 632.59 702.23 631.28 L 701.72 629.78 Q 701.38 628.66 702.33 627.73 Z'}


def fmt(v):
    return ('%.2f'%float(v)).rstrip('0').rstrip('.') if abs(v)>=.005 else '0'
def xy(v): return ' '.join(fmt(x) for x in v)

def beziers(spec):
    (x1,y1,x2,y2),th,knots,sigma=spec
    S=gaussian_filter(SRC[y1:y2,x1:x2,1],sigma,mode='nearest')
    q=max(find_contours(S,th,fully_connected='high'),key=len)[:-1]
    p=np.stack((q[:,1]+x1+.5,q[:,0]+y1+.5),1)
    # Re-sample at a uniform arc length, using near-half-pixel knot smoothing.
    cc=np.r_[p,p[:1]]; ar=np.r_[0,np.cumsum(np.linalg.norm(np.diff(cc,axis=0),axis=1))]
    s=np.arange(0,ar[-1],.25)
    p=np.stack([np.interp(s,ar,cc[:,k]) for k in range(2)],1)
    p=gaussian_filter1d(p,.52/.25,axis=0,mode='wrap'); n=len(p)
    ids=np.array([int(np.argmin(abs(p-pt).__pow__(2).sum(1))) for pt in knots])
    if np.sum(np.mod(np.roll(ids,-1)-ids,n))!=n:
        p=p[::-1]; ids=n-1-ids
    assert np.sum(np.mod(np.roll(ids,-1)-ids,n))==n, (knots,ids)
    out=[]
    def tangent(i,k):
        d=p[(i+k)%n]-p[(i-k)%n];return d/np.linalg.norm(d)
    for i,j in zip(ids,np.roll(ids,-1)):
        seg=p[(np.arange((j-i)%n+1)+i)%n]
        lens=np.r_[0,np.cumsum(np.linalg.norm(np.diff(seg,axis=0),axis=1))]; t=lens/lens[-1]
        k=max(2,min(13,round(.18*len(seg))))
        u,v=tangent(i,k),tangent(j,k)
        start,end=seg[0],seg[-1]
        for _ in range(5):
            a,b=3*(1-t)**2*t,3*(1-t)*t*t
            base=((1-t)**3+a)[:,None]*start+(t**3+b)[:,None]*end
            des=np.stack(((a[:,None]*u).ravel(),(-b[:,None]*v).ravel()),1)
            h=lsq_linear(des,(seg-base).ravel(),bounds=(.01,lens[-1]*.82)).x
            c1=start+u*h[0]; c2=end-v*h[1]
            pred=(1-t[:,None])**3*start+a[:,None]*c1+b[:,None]*c2+t[:,None]**3*end
            der=3*((1-t[:,None])**2*(c1-start)+2*(1-t[:,None])*t[:,None]*(c2-c1)+t[:,None]**2*(end-c2))
            dt=np.sum((pred-seg)*der,1)/np.maximum(1.e-6,np.sum(der*der,1))
            t=np.maximum.accumulate(np.clip(t-dt,0,1));t[0]=0;t[-1]=1
        out.append((start,c1,c2,end))
    return out

def subpath(seq,close=False):
    return 'M '+xy(seq[0][0])+' '+' '.join('C '+' '.join(xy(p) for p in controls[1:]) for controls in seq)+(' Z' if close else '')

if __name__=='__main__':
    for name,spec in SPECS.items():
        b=beziers(spec); print(name,subpath(b,True))

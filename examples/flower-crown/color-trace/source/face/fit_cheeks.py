"""Recover a small set of editable watercolor glazes from each cheek.
Three broad peach glazes plus several elongated, very slight brush marks.
No photo, raster mask or sampler is stored in the SVG.
"""
import json
import numpy as np
from scipy.optimize import least_squares,lsq_linear
from scipy.ndimage import distance_transform_edt,gaussian_filter
from geometry import ROOT,SRC

base_stops={
 'L':[(545,(255,255,252)),(580,(255,255,252)),(608,(255,255,249)),(638,(255,254,249)),(661,(255,254,249)),(686,(255,255,251))],
 'R':[(578,(255,255,253)),(614,(255,255,252)),(644,(255,255,249)),(672,(255,254,249)),(699,(255,254,249)),(727,(255,255,252))]
}
def local_base(side,y):
 s=base_stops[side];return np.stack([np.interp(y,[b[0] for b in s],[b[1][c] for b in s]) for c in range(3)],-1)

# cx, cy, x-sigma, y-sigma, angle, green deficit, falloff power per layer.
specs={
 'L':{
 'region':(317,595,449,679),
 'large':[(381,628,28,15,-15,14,1.05),(368,644,20,14,-20,12,1.2),(361,621,15,13,12,4,1.05)],
 'fine':[(357.3,641,2.6,11,21,8,1),(370.1,643,2.8,12,24,7,1),(384,641,3.1,10,26,5,1),(400,634,2.5,8,23,2.2,1),(348,648,2.5,9,20,2.1,1)]
 },
 'R':{
 'region':(610,629,780,729),
 'large':[(686,674,33,16,13,17,1.05),(712,687,24,13,12,11,1.15),(663,670,18,14,-12,4,1.0)],
 'fine':[(689.6,684,3,12,29,5,1),(707,687,3.2,12,24,6.4,1),(722,688,3,11,23,4.8,1),(735,686,2.5,7,20,2.2,1),(674,681,3,10,24,2.2,1)]
 }}

def glazes(p,X,Y):
 P=np.asarray(p).reshape(-1,7);C,S=np.cos(np.radians(P[:,4])),np.sin(np.radians(P[:,4])); dx=X[:,None]-P[:,0];dy=Y[:,None]-P[:,1];s=(dx*C+dy*S)/P[:,2];t=(dy*C-dx*S)/P[:,3];z=np.maximum(s*s+t*t,1.e-12); profile=np.exp(-.5*z**P[:,6]);return profile

def fit(side):
 spec=specs[side];x,y,xx,yy=spec['region'];X,Y=np.meshgrid(np.arange(x,xx)+.5,np.arange(y,yy)+.5)
 dist=distance_transform_edt(SRC[...,1]>180)[y:yy,x:xx];keep=dist>4
 if side=='L':
  keep&=X>np.interp(Y,[597,605,615,630,643,655,660,667,677],[322,320,323,328,333,337,339,335,341]);keep&=Y>np.interp(X,[316,335,367,409,457],[608,617,607,601,596])+4.3
 else:
  keep&=X<np.interp(Y,[630,646,662,677,687,701,711,716,729],[799,794,788,782,775,757,740,734,735]);keep&=Y>np.interp(X,[610,638,646,674,705,735,767,779],[626,627,630,636,648,661,676,669])+4.7
 xs=X[keep];ys=Y[keep];bg=local_base(side,ys)
 smooth=np.stack([gaussian_filter(SRC[...,c],.64)[y:yy,x:xx] for c in range(3)],-1)[keep]; deficit=(bg-smooth)
 g=deficit[:,1]; ini=np.array(spec['large']+spec['fine']);lo=ini.copy();hi=ini.copy()
 for i,(cx,cy,sx,sy,a,amp,p) in enumerate(ini):
  if i<3:
   lo[i]=[cx-17,cy-14,max(7,sx-12),max(5,sy-9),a-48,0.08,.78];hi[i]=[cx+17,cy+14,sx+18,sy+15,a+48,35,2.1]
  else:
   lo[i]=[cx-5,cy-5,1.3,5,a-17,.12,.75];hi[i]=[cx+5,cy+5,5.3,18,a+17,15,1.8]
 # Sparse samples retain the slow pigment structure; avoid oversmoothing strokes.
 ids=(np.arange(len(xs))%3==0);xxs=xs[ids];yys=ys[ids];gs=g[ids]
 def lum(q): return glazes(q,xxs,yys)@q.reshape(-1,7)[:,5]-gs
 q=least_squares(lum,ini.ravel(),bounds=(lo.ravel(),hi.ravel()),loss='soft_l1',f_scale=1.65,x_scale='jac',max_nfev=170,ftol=2.e-6,gtol=1.e-6).x.reshape(-1,7)
 A=glazes(q,xs,ys)*q[:,5]/130.
 # Exact SVG source-over weights for the chosen deposit order.
 W=A.copy()
 for i in range(A.shape[1]-2,-1,-1):W[:,i]*=np.prod(1-A[:,i+1:],axis=1)
 white=np.array([255,254,249]);offset=(white[None,:]-bg)*(1-np.prod(1-A,axis=1))[:,None];target=deficit+offset
 colors=[]
 for c in range(3):
  w=np.ones(len(xs)); sol=None
  for _ in range(4):
   # Weak flat prior prevents insignificant lobes from becoming dirty-grey.
   priorMean=[6,135,174][c];reg=.022
   sol=lsq_linear(np.vstack([W*w[:,None],np.eye(W.shape[1])*reg]), np.r_[target[:,c]*w,np.full(W.shape[1],priorMean*reg)],bounds=(0,white[c])).x
   err=abs(W@sol-target[:,c]);w=np.sqrt(np.minimum(1,2.7/np.maximum(err,.0001)))
  colors.append(np.rint(white[c]-sol).astype(int))
 output=[]
 for i,(p,color) in enumerate(zip(q,np.stack(colors,1))):
  output.append(dict(name=('glaze-'+str(i+1)) if i<3 else ('hatching-'+str(i-2)),cx=round(p[0],3),cy=round(p[1],3),sx=round(p[2],3),sy=round(p[3],3),angle=round(p[4],3),opacity=round(p[5]/130,5),falloff=round(p[6],4),rgb=color.tolist()))
 print(side,'green residual MAE', round(np.mean(abs(W@colors[1]*0+glazes(q,xs,ys)@q[:,5]-g)),2));return output
if __name__=='__main__':
 out={side:fit(side) for side in 'LR'};(ROOT/'glazes.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,ensure_ascii=False))

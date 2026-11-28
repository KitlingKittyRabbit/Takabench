from pathlib import Path
import sys
import numpy as np
import cv2
from PIL import Image
from skimage.metrics import structural_similarity

D=Path(__file__).parent; root=D.parent
src=np.array(Image.open(root/'artwork/花冠-函数描图/reference.jpg').convert('RGB'))
im=np.array(Image.open(sys.argv[1]).convert('RGB')).copy();H,W=im.shape[:2]
if W!=960:im=cv2.resize(im,(960,960),interpolation=cv2.INTER_AREA)
if 'trueink' in sys.argv:
    im=np.rint(im*np.minimum(1,src.max(2).astype(float)/212.)[:,:,None]).astype(np.uint8)
    Image.fromarray(im).save(D/'underpaint-check.png')
err=im.astype(float)-src;mae=np.mean(abs(err),axis=2);rm=np.sqrt(np.mean(err*err,axis=2));v=src.max(2);y,x=np.mgrid[0:960,0:960];
ss=structural_similarity(im,src,data_range=255,channel_axis=-1)
for n,m in [('full',v> -1),('ink',v<160),('edges',(v>=160)&(v<215)),('light',v>=215),('crown',(y<365)&(x>220)),('hair+body',(y>=365)&((x<320)|(y>765)|(x>810))),('facebox',(x>320)&(x<790)&(y>550)&(y<720))]:
    e=err[m];print(n, 'MAE %.2f RMS %.2f signed %s |e| percentiles %s' % (np.mean(abs(e)),np.sqrt(np.mean(e**2)),np.round(e.mean(0),2),np.round(np.percentile(mae[m],[50,75,97,99]),1)))
print(f'SSIM: {ss:.5f}, PSNR: {20*np.log10(255/np.sqrt(np.mean(err**2))):.2f} dB')
# Coarse region ranking for review, without amplifying codec blocks.
e=cv2.blur(rm,(29,29));k=np.argpartition(e.ravel(),-5)[-5:];print('largest local residuals: ',[(int(i%960),int(i//960),round(float(e.ravel()[i]),1)) for i in k]);

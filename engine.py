import io
import numpy as np
import cv2
from PIL import Image, ImageOps, ExifTags

def load(data,name):
    if name.lower().endswith('.dng'):
        import rawpy
        with rawpy.imread(io.BytesIO(data)) as r:
            im=Image.fromarray(r.postprocess(use_camera_wb=True, no_auto_bright=True, output_bps=8))
        meta={'Format':'DNG (rendered preview)'}
    else:
        with Image.open(io.BytesIO(data)) as p:
            meta={ExifTags.TAGS.get(k,str(k)):str(v) for k,v in p.getexif().items() if ExifTags.TAGS.get(k) in ['Make','Model','ExposureTime','ISOSpeedRatings','FNumber','DateTime']}
            im=ImageOps.exif_transpose(p).convert('RGB')
    meta['Dimensions']=f'{im.width} × {im.height}'
    im.thumbnail((1800,1800)); return np.asarray(im),meta

def analyze(a):
    g=cv2.cvtColor(a,cv2.COLOR_RGB2GRAY).astype(np.float32)/255
    smooth=cv2.GaussianBlur(g,(0,0),1.2); residual=g-smooth
    grad=cv2.magnitude(cv2.Sobel(smooth,-1,1,0),cv2.Sobel(smooth,-1,0,1))
    flat=(grad<.045)&(g>.08)&(g<.92)
    noise=float(np.median(np.abs(residual[flat]))*1.4826*255) if flat.sum()>100 else None
    hsv=cv2.cvtColor(a,cv2.COLOR_RGB2HSV); yy=np.indices(g.shape)[0]/g.shape[0]
    sky=(hsv[:,:,0]>85)&(hsv[:,:,0]<135)&(hsv[:,:,1]>35)&(yy<.55)
    shadow=g<.25
    return dict(median=float(np.median(g)),dark=float((g<.03).mean()*100),bright=float((g>.97).mean()*100),channel_clip=float((a.max(axis=2)>=254).mean()*100),noise=noise,range=float(np.percentile(g,95)-np.percentile(g,5)),saturation=float(hsv[:,:,1].mean()/255),sky=sky,shadow=shadow,heat=cv2.GaussianBlur(np.abs(residual),(0,0),3),hist=np.stack([np.bincount(a[:,:,i].ravel(),minlength=256) for i in range(3)],axis=1))

def recipe(m,style,editor,raw):
    ev=float(np.clip(np.log2(.43/max(m['median'],.03)),-.7,.7)); ev=min(ev,0) if m['bright']>2 else ev
    lift=.35 if m['range']>.65 else .15
    sat={'Natural':.03,'Cinematic':-.08,'Moody':-.12,'Vibrant':.12}[style]
    noise=m['noise']; strength=0 if noise is None or noise<1 else min(12,noise*2)
    dt=editor=='Darktable'
    steps=[('Crop / rotate' if dt else 'Crop / straighten','Inspect horizon and edge distractions; preserve intentional reflections. No automatic crop.'),('Denoise (profiled)' if dt and raw else 'Denoise (non-local means)' if dt else 'Noise reduction',f'{"Start with gentle denoising" if strength else "Skip unless noise is visible at 100%"}; preview filter strength {strength:.1f}/12 is illustrative, not an editor slider. For profiled denoise use auto profile if available.'),('Exposure',f'Try {ev:+.2f} EV; inspect clipping and adjust.'),('Tone equalizer' if dt else 'Shadows / highlights',f'Lift dark zones about {lift:+.2f} EV if needed; protect bright areas. Use a feathered mask for selective corrections.'),('AgX or filmic RGB' if dt else 'Tone mapping / curves','For RAW use one scene-to-display tone mapper, not both. For JPEG avoid adding a second strong tone mapping curve.'),('Color balance RGB' if dt else 'Color / saturation',f'{style} look: try a subtle {sat*100:+.0f}% relative saturation change; preserve natural colors.'),('Drawn / parametric mask' if dt else 'Local adjustment mask','Inspect candidate sky and shadow masks. Refine edges manually; avoid halos.'),('Diffuse or sharpen' if dt else 'Sharpening','Apply mild sharpening only after noise reduction; skip if edges already look crunchy.'),('Export','Use sRGB JPEG for sharing; retain original and editor history.')]
    return steps,dict(ev=ev,lift=lift,sat=sat,strength=strength,style=style)

def preview(a,p):
    b=a.copy(); s=p['strength']
    if s>0: b=cv2.fastNlMeansDenoisingColored(b,None,s,s,7,21)
    x=b.astype(np.float32)/255
    # approximate display-referred preview, not editor-equivalent
    x=np.clip(x*2**(p['ev']/2.2),0,1); y=x.mean(2,keepdims=True)
    x=np.clip(x+(1-y)**3*p['lift']*.25,0,1); y=x.mean(2,keepdims=True)
    x=np.clip(y+(x-y)*(1+p['sat']),0,1)
    return (x*255).astype(np.uint8)

import io
import numpy as np
import cv2
from PIL import Image, ImageOps, ExifTags

def load(data,name):
    # Limit preview size for shared cloud hosting; never alter the uploaded bytes.
    if name.lower().endswith('.dng'):
        import rawpy
        with rawpy.imread(io.BytesIO(data)) as r:
            width,height=r.sizes.width,r.sizes.height
            im=Image.fromarray(r.postprocess(use_camera_wb=True, no_auto_bright=True, output_bps=8, half_size=True, output_color=rawpy.ColorSpace.sRGB))
        meta={'Format':'DNG (half-size rendered RAW preview)','Dimensions':f'{width} × {height}'}
    else:
        from PIL import ImageCms
        with Image.open(io.BytesIO(data)) as p:
            meta={ExifTags.TAGS.get(k,str(k)):str(v) for k,v in p.getexif().items() if ExifTags.TAGS.get(k) in ['Make','Model','ExposureTime','ISOSpeedRatings','PhotographicSensitivity','FNumber','DateTime']}
            meta.update(Format='JPEG',Dimensions=f'{p.width} × {p.height}')
            im=ImageOps.exif_transpose(p)
            im.thumbnail((1200,1200))
            icc=p.info.get('icc_profile')
            if icc:
                try:
                    im=ImageCms.profileToProfile(im,ImageCms.ImageCmsProfile(io.BytesIO(icc)),ImageCms.createProfile('sRGB'),outputMode='RGB')
                    meta['Color']='Embedded profile converted to sRGB'
                except Exception:
                    meta['Color']='Profile conversion unavailable; assumed sRGB'
            else: meta['Color']='Assumed sRGB'
            im=im.convert('RGB')
    im.thumbnail((1200,1200)); meta['Analysis preview']=f'{im.width} × {im.height}'
    if min(im.size)<8: raise ValueError('Image is too small for analysis (minimum 8 pixels per side).')
    return np.asarray(im),meta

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


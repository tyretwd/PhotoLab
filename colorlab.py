"""Offline display-referred diagnostics; all suggested editor values are starting points."""
import numpy as np
import cv2
from PIL import Image, ImageDraw

HUES=['Red','Orange','Yellow','Green','Cyan','Blue','Purple','Magenta']
CENTERS=np.array([0,30,60,120,180,230,275,315])

def rgb_hex(rgb): return '#'+''.join(f'{int(x):02x}' for x in np.clip(rgb,0,255))

def components(a):
    x=a.astype(np.float32)/255
    hsv=cv2.cvtColor(x,cv2.COLOR_RGB2HSV)
    y=x@np.array([.2126,.7152,.0722],dtype=np.float32)
    lab=cv2.cvtColor(x,cv2.COLOR_RGB2LAB)
    return x,hsv,y,lab

def diagnostics(a):
    x,hsv,y,lab=components(a)
    h,s=hsv[:,:,0],hsv[:,:,1]
    idx=np.zeros(h.shape,np.uint8); best=np.full(h.shape,361,np.float32)
    for i,center in enumerate(CENTERS):
        distance=np.abs((h-center+180)%360-180); update=distance<best; idx[update]=i; best[update]=distance[update]
    colorful=(s>.17)&(y>.08)&(y<.96)
    rows=[]
    for i,name in enumerate(HUES):
        mask=(idx==i)&colorful
        n=mask.sum()
        rows.append(dict(color=name,coverage=float(n/y.size*100),saturation=float(np.median(s[mask])*100) if n else None,swatch=rgb_hex(np.median(a[mask],axis=0)) if n else '#808080'))
    zones=[]
    for name,mask in [('Shadows',y<.25),('Midtones',(y>=.25)&(y<.7)),('Highlights',y>=.7)]:
        count=mask.sum()
        zones.append(dict(zone=name,coverage=float(count/y.size*100),swatch=rgb_hex(np.median(a[mask],axis=0)) if count else '#808080',a=float(np.median(lab[:,:,1][mask])) if count else None,b=float(np.median(lab[:,:,2][mask])) if count else None))
    candidate=(s<.18)&(y>.25)&(y<.85)
    q=np.percentile(y,[1,10,50,90,99])
    return dict(hues=rows,zones=zones,neutral_coverage=float(candidate.mean()*100),high_sat=float((colorful&(s>.8)).mean()*100),near_white=float((y>.97).mean()*100),black=float((y<.025).mean()*100),channel_clip=[float((a[:,:,i]>=254).mean()*100) for i in range(3)],q=[float(v) for v in q])

def sample(a,x_pct,y_pct,size_pct):
    h,w=a.shape[:2]; x=int(round((w-1)*x_pct/100)); y=int(round((h-1)*y_pct/100)); r=max(1,int(min(w,h)*size_pct/200))
    x0,x1=max(0,x-r),min(w,x+r+1); y0,y1=max(0,y-r),min(h,y+r+1)
    patch=a[y0:y1,x0:x1]; _,_,l,lab=components(patch)
    rgb=np.median(patch.reshape(-1,3),axis=0); aa,bb=np.median(lab[:,:,1]),np.median(lab[:,:,2])
    spread=float(np.std(l)); valid=bool(.15<np.median(l)<.9 and spread<.12 and np.max(rgb)<250 and np.min(rgb)>15)
    # Preview controls are small RGB offsets; not physical WB or Kelvin.
    return dict(rgb=[int(round(v)) for v in rgb],hex=rgb_hex(rgb),a=float(aa),b=float(bb),valid=valid,spread=spread,box=(x0,y0,x1-1,y1-1),warm=float(np.clip(-bb*.75,-15,15)),tint=float(np.clip(-aa*.75,-15,15)))

def marked(a,s):
    im=Image.fromarray(a.copy()); d=ImageDraw.Draw(im); d.rectangle(s['box'],outline='white',width=max(2,im.width//500)); return im

def scope(a,kind='Vectorscope'):
    # Display RGB scope, not a calibrated video/RYB scope.
    small=cv2.resize(a,(min(600,a.shape[1]),max(1,round(a.shape[0]*min(600,a.shape[1])/a.shape[1]))),interpolation=cv2.INTER_AREA)
    x,hsv,y,_=components(small)
    if kind=='Vectorscope':
        n=384; h=np.deg2rad(hsv[:,:,0]); r=hsv[:,:,1]*(n/2-24); xx=np.clip((n/2+r*np.cos(h)).astype(int),0,n-1); yy=np.clip((n/2-r*np.sin(h)).astype(int),0,n-1)
        counts=np.zeros((n,n),np.float32); np.add.at(counts,(yy.ravel(),xx.ravel()),1)
        v=np.clip(np.log1p(counts)*38,0,220).astype(np.uint8); bg=np.maximum(v,18); im=Image.fromarray(np.stack([bg,bg,bg],2)); d=ImageDraw.Draw(im)
        for rr in [42,84,126,168]: d.ellipse((192-rr,192-rr,192+rr,192+rr),outline='#545454')
        for h0,label in zip([0,60,120,180,240,300],['R','Y','G','C','B','M']):
            ang=np.deg2rad(h0); d.text((192+177*np.cos(ang)-4,192-177*np.sin(ang)-5),label,fill='white')
        return im
    n=256; w=480; out=np.full((n,w,3),16,np.uint8); cols=np.broadcast_to(np.linspace(0,w-1,small.shape[1]).astype(int),y.shape)
    channels=[y] if kind=='Luma waveform' else [x[:,:,i] for i in range(3)]
    for i,channel in enumerate(channels):
        counts=np.zeros((n,w),np.float32); np.add.at(counts,((255-channel*255).astype(int).ravel(),cols.ravel()),1); v=np.clip(np.log1p(counts)*60,0,255).astype(np.uint8)
        if len(channels)==1: out=np.maximum(out,v[:,:,None])
        else: out[:,:,i]=np.maximum(out[:,:,i],v)
    im=Image.fromarray(out); d=ImageDraw.Draw(im)
    for level in [0,25,50,75,100]:
        yy=int((100-level)*2.55); d.line((0,yy,w-1,yy),fill='#545454'); d.text((3,min(yy+2,242)),str(level),fill='white')
    return im

def defaults(m,c,style):
    q=c['q']; ev=0.
    if q[2]<.27 and q[4]<.92: ev=.35
    elif q[2]>.72 and q[3]>.85: ev=-.25
    lift=.3 if q[1]<.16 and q[3]>.55 else 0.
    high=-.25 if q[4]>.96 else 0.
    sat=-5 if c['high_sat']>12 else 0
    if style=='Cinematic': sat-=5
    if style=='Moody': sat-=8
    if style=='Vibrant': sat+=8
    noise=m['noise']; denoise=0 if noise is None or noise<1.4 else float(np.clip(noise*1.5,1,8))
    return dict(ev=ev,lift=lift,high=high,sat=float(sat),denoise=denoise,warm=0.,tint=0.,split=4. if style=='Cinematic' else 0.,contrast=4. if style in ['Cinematic','Moody'] else 0.,hue='Blue',hue_sat=0.)

def render(a,p):
    b=a.copy(); strength=p['denoise']
    if strength>0:
        b=cv2.cvtColor(cv2.fastNlMeansDenoisingColored(cv2.cvtColor(b,cv2.COLOR_RGB2BGR),None,strength,strength,7,11),cv2.COLOR_BGR2RGB)
    x=b.astype(np.float32)/255
    # sRGB transfer for approximate exposure; no scene-referred reconstruction.
    linear=np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)*2**p['ev']; x=np.where(linear<=.0031308,12.92*linear,1.055*np.maximum(linear,0)**(1/2.4)-.055)
    y=(x@np.array([.2126,.7152,.0722],np.float32))[:,:,None]; yc=np.clip(y,0,1)
    x=x+(1-yc)**3*p['lift']*.18+yc**3*p['high']*.18
    x=(x-.5)*(1+p['contrast']/100)+.5
    x=x+np.array([p['warm']*.003-p['tint']*.001, -p['tint']*.002,-p['warm']*.003-p['tint']*.001],np.float32)
    x=x+((yc-.5)*2)*p['split']*.003*np.array([1,.15,-1],np.float32)
    y=(x@np.array([.2126,.7152,.0722],np.float32))[:,:,None]; x=np.clip(y+(x-y)*(1+p['sat']/100),0,1)
    hsv=cv2.cvtColor(x.astype(np.float32),cv2.COLOR_RGB2HSV); center=CENTERS[HUES.index(p['hue'])]; delta=np.abs((hsv[:,:,0]-center+180)%360-180); weight=np.clip(1-delta/35,0,1); hsv[:,:,1]=np.clip(hsv[:,:,1]*(1+weight*p['hue_sat']/100),0,1)
    return np.round(np.clip(cv2.cvtColor(hsv,cv2.COLOR_HSV2RGB),0,1)*255).astype(np.uint8)

def instructions(m,c,p,editor,raw,neutral=None):
    dt=editor=='Darktable'; steps=[]
    def add(priority,module,action,check): steps.append(dict(priority=priority,module=module,action=action,check=check))
    add('Check','Crop / rotate' if dt else 'Crop / straighten','In the editor, inspect the horizon and frame edges. Correct only a genuinely tilted horizon; preserve intentional reflections.','Compare with original composition.')
    add('Apply' if p['denoise']>0 else 'Check','Denoise (profiled)' if dt and raw else 'Surface blur' if dt else 'Noise reduction',('Enable the camera/ISO profile if available; start at default strength (1.0), compare at 100%, then adjust gradually. If no matching profile, use surface blur instead.' if dt and raw else f'For a JPEG, start with the default surface blur settings and trial blend opacity {int(np.clip(p["denoise"]*6,10,70))}%. Increase only if smooth sky still looks grainy.' if dt else 'Start with luminance noise reduction around 10/100 and color noise reduction around 15/100, if controls use a 0–100 scale.') if p['denoise']>0 else 'Leave off unless visible grain remains at 100%.','Smooth regions should look cleaner without smearing fine branches. Preview denoise is not an editor slider.')
    if raw: add('Check','AgX or filmic RGB' if dt else 'RAW tone mapping','Keep one active scene-to-display mapper, usually the default. Do not stack both AgX and filmic.' if dt else 'Keep the default RAW rendering; avoid double tone mapping.','Retain highlight transitions; no invented detail in clipped areas.')
    add('Apply' if p['ev'] else 'Check','Exposure',f'Search for Exposure; set an adjustment of {p["ev"]:+.2f} EV relative to the current baseline.' if p['ev'] else 'Leave exposure at its current baseline unless the subject looks too dark or bright.','Watch bright areas; do not brighten a deliberately dark scene just to center the histogram.')
    if p['lift'] or p['high']:
        add('Apply','Tone equalizer' if dt else 'Shadows / highlights',f'Enable the module; use its masking preview and target the actual dark/bright regions. In the simple tab, try adding {p["lift"]:+.2f} EV to the dark zones around -5 to -3 EV, and {p["high"]:+.2f} EV to the brightest zones around -1 to 0 EV, only where needed.' if dt else f'Start with Shadows {p["lift"]*50:+.0f} and Highlights {p["high"]*50:+.0f} on a ±100 scale, if available.','Check for halos and lifted noise; the rendered histogram is not the editor’s scene EV mask.')
    else: add('Check','Tone equalizer' if dt else 'Shadows / highlights','Leave neutral unless a specific area needs correction.','Preserve intentional contrast.')
    if neutral and neutral['valid']:
        add('Check','Color calibration → CAT' if dt and raw else 'RGB curve / color balance' if dt else 'White balance / tint',f'Chosen neutral patch: RGB {neutral["rgb"]}; Lab a* {neutral["a"]:+.1f}, b* {neutral["b"]:+.1f}. Only if this object is genuinely neutral, '+('use the illuminant area picker on the same patch, then inspect the rest of the image.' if dt and raw else 'adjust color balance until the same patch is neutral; avoid white-balancing a deliberately colored object.'),'No automatic color-cast diagnosis from scenery alone.')
    if p['warm'] or p['tint']:
        add('Optional','Color balance RGB' if dt else 'Temperature / tint',f'Adjust toward {"warmer" if p["warm"]>0 else "cooler" if p["warm"]<0 else "unchanged temperature"} and {"magenta" if p["tint"]>0 else "green" if p["tint"]<0 else "unchanged tint"}. Start with a small move; match the preview visually.','Preview warmth/tint units are not Kelvin or native editor units.')
    add('Apply' if p['sat'] else 'Check','Color balance RGB → master' if dt else 'Saturation',f'Set global saturation to {p["sat"]:+.0f}% as a trial adjustment; leave global chroma and vibrance neutral.' if dt else f'Try saturation {p["sat"]:+.0f} on a ±100 scale if available.','Check foliage, sky and skin; preserve natural color and watch channel clipping.')
    if p['split']:
        add('Optional','Color balance RGB → 4 ways' if dt else 'Split toning / color grading',f'Add {"cool blue shadows and warm orange highlights" if p["split"]>0 else "warm shadows and cool highlights"}. '+(f'In shadows lift and highlights gain choose a blue and an orange swatch, swapping them for the reverse look; start chroma near {min(3,abs(p["split"])*.25):.1f}% each.' if dt else 'Start with saturation around 5/100 in each range.'),'Hue scales differ; use the visible color swatch. Keep midtones neutral and avoid tinted whites.')
    if p['contrast']:
        add('Optional','Tone equalizer or RGB curve' if dt else 'Contrast',f'Try a gentle {"S" if p["contrast"]>0 else "reverse-S"} curve; move mid-shadow and mid-highlight points by about {abs(p["contrast"])*.5:.1f}% in opposite directions.','Stop before shadow or highlight detail disappears.')
    if p['hue_sat']:
        add('Optional','Color equalizer → saturation' if dt else 'HSL / selective color',f'Sample a {p["hue"].lower()} area with the picker and move the corresponding saturation node {"up" if p["hue_sat"]>0 else "down"}; trial change about {abs(p["hue_sat"]):.0f}% relative to neutral.','Check neighboring hues. Use a drawn mask if other objects share that hue.')
    add('Check','Diffuse or sharpen' if dt else 'Sharpening','Inspect at 100%. If already crunchy or noisy, skip. Otherwise use a mild sharpening preset at reduced blend opacity (start 30%).' if dt else 'Apply mild sharpening only if fine detail looks soft.','No halos or exaggerated grain.')
    add('Finish','Export','Export sRGB JPEG at quality around 90–95; keep original and edit history.','Inspect final image at intended display size.')
    return steps

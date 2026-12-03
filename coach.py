"""Readable interpretation of measurements; not a semantic or aesthetic classifier."""
from colorlab import defaults, instructions, HUES, CENTERS

def assess(m,c,style):
    p=defaults(m,c,style); q=c['q']; notes=[]
    def add(topic,status,why,do): notes.append(dict(topic=topic,status=status,why=why,action=do))
    add('Brightness','Try' if p['ev'] else 'Keep / check',f'Middle brightness is {q[2]*100:.0f}% on the rendered image. Dark or bright scenes can be intentional.',f'Test {p["ev"]:+.2f} EV; check the main subject.' if p['ev'] else 'Keep exposure unless the subject needs a change.')
    add('Shadow detail','Try' if p['lift'] else 'Keep / check',f'{c["black"]:.1f}% of pixels are near black; the darkest tenth is below {q[1]*100:.0f}% brightness.', 'Lift only shaded areas a little; stop if grain appears.' if p['lift'] else 'Preserve depth; do not lift every dark region.')
    add('Bright areas','Check' if max(c['channel_clip'])>1 or p['high'] else 'Keep / check',f'{c["near_white"]:.1f}% is near white; at least one channel is near maximum in {m["channel_clip"]:.1f}% of pixels. This is rendered data, not RAW clipping.', 'Check clouds, reflections and bright surfaces; lower highlights if there is detail to preserve.' if p['high'] or max(c['channel_clip'])>1 else 'Keep highlights; avoid unnecessary darkening.')
    n=m['noise']; add('Grain and texture','Check' if n is None else 'Try' if p['denoise'] else 'Keep / check', 'Not enough smooth regions for a reliable proxy.' if n is None else f'Fine-scale variation in relatively flat preview areas: {n:.2f}/255. Texture, compression and downsampling affect it.', 'Inspect original at 100%; test gentle noise reduction on smooth areas.' if p['denoise'] else 'Inspect original at 100%; leave denoise off unless needed.')
    add('Color intensity','Try' if c['high_sat']>12 else 'Keep / check',f'{c["high_sat"]:.1f}% of pixels are strongly saturated; vivid real subjects are not necessarily a problem.', 'Try reducing global saturation by 5% or selectively reduce the distracting color.' if c['high_sat']>12 else 'No broad high-saturation flag. Keep natural color as the baseline.')
    add('White balance','Check','Color measurements alone cannot tell whether the light or subject was intentionally warm or cool.','Use the neutral sampler only on a known gray or white object.')
    return p,notes

def palette_strategy(c):
    r=sorted(c['hues'],key=lambda x:x['coverage'],reverse=True); a,b=r[:2]
    if b['coverage']<5: return 'No two substantial colorful families. Preserve a simple or neutral palette; grading is optional.', a['color']
    d=abs((int(CENTERS[HUES.index(a['color'])])-int(CENTERS[HUES.index(b['color'])])+180)%360-180)
    lead=f'{a["color"]} ({a["coverage"]:.0f}%) and {b["color"]} ({b["coverage"]:.0f}%) lead the palette. '
    advice='These colors are nearly opposite; keep that natural contrast.' if d>=145 else 'These colors are close; a unified palette may already work well.' if d<=45 else 'These colors are separated; choose which should attract attention.'
    return lead+advice+' If one distracts, try reducing only its saturation by 5–10%. No forced grading.',a['color']

EXPLAIN={
 'Crop':'Remove distractions around the edge or straighten an actual horizon; never crop just to fit a rule.',
 'Denoise':'Reduce grain and colored speckles. Too much removes texture, so inspect at original size.',
 'Surface blur':'Smooth noisy areas while retaining edges. Use a mask to protect detail.',
 'Noise reduction':'Reduce visible noise before sharpening; a small amount preserves texture.',
 'AgX':'Map the broad RAW brightness range onto a display without harsh highlight transitions.',
 'RAW tone':'Convert RAW brightness into viewable tones; do not stack aggressive curves.',
 'Exposure':'Brighten or darken the whole photograph. One EV doubles or halves linear exposure.',
 'Tone equalizer':'Change different brightness ranges independently instead of brightening everything.',
 'Shadows':'Recover visible detail in darker regions and control the brightest regions.',
 'Color calibration':'Neutralize unwanted lighting color using a known neutral reference.',
 'RGB curve':'Correct a verified color imbalance, taking care not to change intended colors.',
 'White balance':'Adjust blue–yellow and green–magenta balance so neutral objects look neutral.',
 'Color balance':'Control intensity and mood of colors; use subtle changes and avoid clipping.',
 'Saturation':'Control how strong colors appear. Natural photos often need little or none.',
 'Temperature':'Change warmth and green–magenta tint. Correct real casts before creative grading.',
 'Split toning':'Give shadows and highlights different color moods; optional, not a technical fix.',
 'Contrast':'Adjust separation between light and dark; too much can hide detail.',
 'Color equalizer':'Target a single color family without changing everything else.',
 'HSL':'Change a selected color family instead of the entire photo.',
 'Diffuse':'Improve fine detail if it is soft; skip when noise or halos are already visible.',
 'Sharpening':'Enhance existing edge detail, not missing focus. Use sparingly.',
 'Export':'Create a shareable copy while keeping the original and edit history.'}

def explain(module):
    return next((v for k,v in EXPLAIN.items() if module.startswith(k)), 'Make a small adjustment, compare against the original, and keep only improvements.')

def recipe(m,c,p,editor,raw,neutral=None):
    steps=instructions(m,c,p,editor,raw,neutral)
    for s in steps:
        s['why']=explain(s['module']); s['category']='Color' if any(k in s['module'] for k in ['Color','Saturation','White balance','Temperature','Split toning','HSL','RGB curve']) else 'General'
        if s['module'].startswith(('Diffuse','Sharpening','Export')): s['category']='Finish'
        if s['module']=='Color balance RGB → 4 ways': s['category']='Color';s['why']=EXPLAIN['Split toning']
        if s['module']=='Color balance RGB → master' and not p['sat']: s['action']='Leave saturation at its current baseline. Do not change colors just because the module is available.'
        if s['module']=='Color balance RGB → master' and p['sat']: s['action']=f'Try a {p["sat"]:+.0f}% change to global saturation from the neutral baseline. Keep chroma and vibrance neutral at first.';s['priority']='Optional' if c['high_sat']<=12 else 'Apply'
        if editor=='LightCraft':
            names={'Exposure':'Light → Exposure','Shadows / highlights':'Light → Shadows / Highlights','White balance / tint':'Color → White Balance','Temperature / tint':'Color → Temperature / Tint','Saturation':'Color → Saturation','Split toning / color grading':'Color → Color Grading','Contrast':'Light → Contrast','HSL / selective color':'Color → Color Mixer (HSL)','RAW tone mapping':'Light → RAW rendering','Noise reduction':'Noise reduction (if available in your build)'}
            if s['module']=='Saturation' and c['high_sat']<=12 and p['sat']: s['priority']='Optional'
            if s['module']=='Noise reduction' and p['denoise']: s['action']='If your installed build provides noise reduction, start with a small amount. Otherwise denoise externally before sharpening. Inspect the full-resolution photo.'
            if s['module']=='HSL / selective color': s['action']=f'Open the Color Mixer, select {p["hue"]}, and try {p["hue_sat"]:+.0f} saturation points if the scale is ±100. Keep hue and luminance unchanged initially.'
            if s['module']=='Split toning / color grading': s['action']=('In the three-way wheels, use blue shadows and warm orange highlights.' if p['split']>0 else 'In the three-way wheels, use warm shadows and cool highlights.')+' Start near the center of each wheel, leave midtones neutral and adjust balance visually.'
            s['module']=names.get(s['module'],s['module'])
    order={'General':0,'Color':1,'Finish':2}
    return sorted(steps,key=lambda s:order[s['category']])

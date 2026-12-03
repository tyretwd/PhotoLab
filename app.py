import io, json, hashlib
import numpy as np
import streamlit as st
import streamlit.components.v1 as components
from PIL import Image
from engine import load, analyze
from colorlab import diagnostics, render, scope, sample, marked, HUES
from wheel import wheel_html
from coach import assess, recipe, palette_strategy
from brand import CSS, HERO, FLOW
from ai_workspace import workspace as ai_workspace

st.set_page_config(page_title='PhotoLab | Your photographic darkroom companion',page_icon='✳',layout='wide')
st.markdown(CSS,unsafe_allow_html=True)
st.markdown(HERO,unsafe_allow_html=True)
st.markdown(FLOW,unsafe_allow_html=True)
st.caption('PhotoLab is an independent editing companion, not a replacement for your editor. Standard tools need no AI API; optional AI coaching requires a configured free-tier Gemini key. On hosted deployments, uploaded photos are processed on the host, not entirely in your browser.')

# Avoid cross-session image caches. Retain only the current photo in session state.
def process(data,name):
    a,meta=load(data,name)
    return a,meta,analyze(a),diagnostics(a)

editor=st.sidebar.selectbox('Your editing software',['Darktable','LightCraft'],help='Changes the editing recipe to match your selected software. LightCraft controls may vary by version.')
style=st.sidebar.selectbox('Desired look',['Natural','Cinematic','Moody','Vibrant'],help='Natural starts with technical corrections. Other looks add optional creative suggestions; they are not quality rankings.')
level=st.sidebar.radio('Experience',['Guided','Professional'],help='Guided mode emphasizes practical steps. Professional mode exposes numerical diagnostics and scopes.')
st.sidebar.caption('PHOTOLAB / 1.1.0')
with st.sidebar.expander('How PhotoLab works'):
    st.write('It measures a rendered image using computer vision, then suggests trial edits. Standard analysis does not recognize subjects. Optional AI coaching interprets a rendered photo and the measurements; you decide what looks right.')
    st.markdown('[Darktable manual](https://docs.darktable.org/usermanual/) · [LightCraft](https://getartcraft.com/apps/lightcraft)')

st.subheader('01 / Open a photograph')
st.caption('Use the original JPEG or DNG for the most useful analysis. DNG is a RAW file that gives your editor more freedom when changing exposure and white balance.')
files=st.file_uploader('Drop JPEG or DNG files here',type=['jpg','jpeg','dng'],accept_multiple_files=True,help='Select multiple files to review them individually. Only the active photo is decoded, to reduce cloud memory use.')
if not files:
    st.info('Upload a photo to begin. PhotoLab will explain what to keep, what to check and what to try next.')
    with st.expander('Explore the tools',expanded=True):
        st.write('**Guided recipe:** follow editor-specific steps with explanations and stopping points. **AI coach:** request photo-specific critique, follow-ups, reference matching and edit review. **Color studio:** sample colors and explore harmony, correct verified casts and compare scopes. **Preview:** experiment without touching your original. **Diagnostics:** see exposure distribution and texture maps. **Review & export:** save your editing plan and reassess an edited image.')
    st.stop()
i=st.selectbox('Active photograph',range(len(files)),format_func=lambda i:files[i].name,help='Switch between your uploaded files; analysis runs on one file at a time.')
f=files[i]; data=f.getvalue(); ident=hashlib.sha256(data).hexdigest(); key=ident[:16]+'-'+style+'-'
if st.session_state.get('active_id')!=ident:
    st.session_state.pop('active_result',None)
    try:
        with st.spinner('Reading your photo and measuring light, color and texture…'):
            st.session_state['active_result']=process(data,f.name)
        st.session_state['active_id']=ident
    except Exception as e:
        st.error(f'Could not open {f.name}: {e}. If this is a large RAW file, try a JPEG export or run PhotoLab locally.'); st.stop()
a,meta,m,c=st.session_state['active_result']; raw=f.name.lower().endswith('.dng')
base,notes=assess(m,c,style); p={}
sliders=[('ev','Exposure (EV)',-1.5,1.5,.05,'Brightens or darkens the entire image. Adjust for the subject, not simply to center the histogram.'),('lift','Shadow lift (trial EV)',0.,1.,.05,'Reveals dark detail. Too much can expose noise and flatten depth.'),('high','Highlight reduction (trial EV)',-1.,0.,.05,'Darkens bright areas; cannot reconstruct detail that is already clipped in the preview.'),('denoise','Preview denoise',0.,12.,.5,'Smooths small grain and colored speckles. Inspect your original at 100% before deciding.'),('sat','Global saturation (%)',-35.,35.,1.,'Changes color intensity everywhere. Reduce if colors compete; increase only if the image needs it.'),('warm','Warmth (preview units)',-15.,15.,.5,'Moves colors toward blue or yellow; use for a verified cast or deliberate mood.'),('tint','Magenta / green (preview units)',-15.,15.,.5,'Balances green and magenta lighting casts. Positive is magenta.'),('split','Cool shadows / warm highlights',-15.,15.,.5,'Adds opposite colors to dark and bright regions. Positive gives cool shadows and warm highlights; zero is neutral.'),('contrast','Contrast (preview %)',-20.,20.,1.,'Separates light and dark. Too much can erase detail.'),('hue_sat','Selected hue saturation (%)',-50.,50.,1.,'Changes intensity only around the chosen hue. It may affect other objects of the same color.')]
with st.sidebar:
    st.subheader('Develop your preview')
    if st.button('Reset photo-specific suggestions'):
        for k in base: st.session_state.pop(key+k,None)
    with st.expander('General edits',expanded=True):
        for k,label,lo,hi,step,helptext in sliders[:4]: p[k]=st.slider(label,lo,hi,float(base[k]),step,key=key+k,help=helptext)
        k,label,lo,hi,step,helptext=sliders[8];p[k]=st.slider(label,lo,hi,float(base[k]),step,key=key+k,help=helptext)
    with st.expander('Color grading',expanded=level=='Professional'):
        for k,label,lo,hi,step,helptext in sliders[4:8]: p[k]=st.slider(label,lo,hi,float(base[k]),step,key=key+k,help=helptext)
        p['hue']=st.selectbox('Target color',HUES,index=HUES.index(base['hue']),key=key+'hue',help='Choose a color family, such as blue for sky. This is a hue selection, not an object mask.')
        k,label,lo,hi,step,helptext=sliders[9];p[k]=st.slider(label,lo,hi,float(base[k]),step,key=key+k,help=helptext)
    st.caption('These controls simulate changes and update your recipe. They are not exact editor slider equivalents.')
# A small per-session preview cache prevents expensive rerenders for unrelated controls.
preview_key=(ident,tuple(sorted(p.items())))
if st.session_state.get('preview_key')!=preview_key:
    st.session_state['preview_result']=render(a,p);st.session_state['preview_key']=preview_key
b=st.session_state['preview_result']; bc=diagnostics(b)
st.subheader('02 / See the difference')
cols=st.columns(2);cols[0].image(a,caption='Original rendering',use_container_width=True);cols[1].image(b,caption='Suggested preview · approximate',use_container_width=True)
st.caption('Compare the same region in both images. The preview is an experiment, not a full-resolution edit or an exact Darktable/LightCraft render. Adjust the controls in the sidebar.')
strategy,dominant=palette_strategy(c)
workspace=st.radio('Workspace',['Guided recipe','AI coach','Color studio','Diagnostics','Review & export'],horizontal=True,key='workspace',help='Start with the recipe, then move to color if needed. Diagnostics and export are available whenever you want them.')
neutral=st.session_state.get('neutral-'+ident)
if workspace=='AI coach':
    ai_workspace(a,meta,m,c,ident,editor,style,level)
if workspace=='Color studio':
    st.subheader('Grade with intention')
    st.write('Color correction fixes unwanted casts or excessive intensity. Color grading creates a deliberate mood. You do not have to grade every photograph.')
    st.info(strategy)
    if c['high_sat']>12: st.write('**Correction to consider:** inspect the strongest colors first; try a small saturation reduction if they look unnatural.')
    else: st.write('**Correction to consider:** no broad saturation warning. Keep color neutral unless you see an actual problem.')
    st.subheader('Sample the colors you care about')
    st.caption('Hue wheel: click an area of the photo to plot its color. The angle is hue and distance from center is saturation. Sample a subject and background to see whether they compete. Opposite colors can create contrast; nearby colors can create unity. Neither is mandatory.')
    source=st.radio('Sample source',['Original','Preview'],horizontal=True,key=key+'wheelsource')
    components.html(wheel_html(a if source=='Original' else b),height=850,scrolling=True)
    st.caption('Change sample radius to average noisy pixels, remove mistaken samples, and export the wheel or CSV to keep a reference. Samples may reset when the app reruns. HSV angles do not map directly to native Darktable color-space angles.')
    st.subheader('Palette breakdown')
    st.caption('Use coverage to identify colors that occupy much of the image. It does not measure which color is most important to the subject.')
    for row in sorted(c['hues'],key=lambda r:r['coverage'],reverse=True):
        if row['coverage']>.1:
            x,y,z=st.columns([1,3,2]);x.color_picker(row['color'],row['swatch'],disabled=True,key=key+'swatch'+row['color']);y.progress(row['coverage']/100,text=f"{row['coverage']:.1f}% of image");z.write(f"Median saturation {row['saturation']:.0f}%")
    st.caption('Weakly colored, near-black and near-white pixels are excluded; percentages need not add to 100%.')
    st.subheader('Check white balance with a neutral object')
    st.write('Choose a real gray card, white paper or another object you know is neutral under the relevant lighting. Never assume the sky, foliage or skin should be gray.')
    if st.checkbox('I know a neutral object in this photo',value=neutral is not None,key=key+'neutral_on'):
        x,y,z=st.columns(3);xp=x.slider('Horizontal position (%)',0,100,50,key=key+'xp');yp=y.slider('Vertical position (%)',0,100,50,key=key+'yp');radius=z.slider('Patch diameter (%)',1,15,3,key=key+'radius');neutral=sample(a,xp,yp,radius);st.session_state['neutral-'+ident]=neutral
        x,y=st.columns(2);x.image(marked(a,neutral),caption='White box = selected patch');y.write(f"RGB {neutral['rgb']} · {neutral['hex']}");y.write(f"Lab a* {neutral['a']:+.1f} (green ↔ magenta), b* {neutral['b']:+.1f} (blue ↔ yellow)")
        if neutral['valid']:
            y.write(f"Trial preview correction: warmth {neutral['warm']:+.1f}, tint {neutral['tint']:+.1f}. Adjust those sidebar controls and compare.")
            y.caption('The selected patch is sufficiently even, but only you can confirm that it is actually neutral.')
        else: y.warning('Choose a brighter, evenly lit patch without clipping.')
    else:
        neutral=None;st.session_state.pop('neutral-'+ident,None)
    st.subheader('Read the color scopes')
    kinds={'Vectorscope':'Shows hue and saturation together. Points farther out represent stronger colors. Compare spread before and after grading.','RGB waveform':'Shows red, green and blue brightness across the image from left to right. Use it to check potential channel clipping, not to force every channel to match.','Luma waveform':'Shows brightness across the image from left to right. Low values are dark; high values are bright. Use it to locate regions that need tonal attention.'}
    kind=st.selectbox('Scope',list(kinds));st.write(kinds[kind]);x,y=st.columns(2);x.image(scope(a,kind),caption='Original');y.image(scope(b,kind),caption='Preview')
    st.caption('Display-referred scopes; not calibrated video measurements.')
    with st.expander('Tonal color balance',expanded=level=='Professional'):
        st.write('See the typical color of shadows, midtones and highlights. Use this to choose a grading direction; naturally colorful objects affect the numbers. Lab a* describes green/magenta and b* blue/yellow.')
        st.dataframe(c['zones'],hide_index=True)
steps=recipe(m,c,p,editor,raw,neutral)
if workspace=='Guided recipe':
    st.subheader('What does your photo need?')
    st.caption('PhotoLab measures the image and offers conservative suggestions. A flag is not proof that a photo is bad. Check the subject and the intended look first.')
    for n in notes:
        with st.container(border=True):
            st.markdown(f"**{n['topic']} · {n['status']}**")
            st.write(n['action']);st.caption(n['why'])
    st.subheader('Your editing checklist')
    st.write('Open your original in '+editor+'. Follow the steps in order. “Apply” means try it, “Check” means inspect first, and “Optional” is a creative choice. Keep only changes you like.')
    if editor=='LightCraft':st.caption('LightCraft is in development. Menu labels and slider scales can differ across builds; numerical values are conditional starting points, not verified defaults.')
    for category in ['General','Color','Finish']:
        if category=='Color':st.subheader('Color corrections & creative grading');st.write(strategy)
        elif category=='General':st.subheader('General corrections')
        else:st.subheader('Finishing touches')
        for j,s in enumerate(steps,1):
            if s['category']!=category or s['priority']=='Finish':continue
            with st.container(border=True):
                st.checkbox(f"{j:02d} · {s['module']} · {s['priority']}",key=key+editor+str(j)+hashlib.md5(s['action'].encode()).hexdigest()[:8])
                st.write(s['action']);st.caption('What it does: '+s['why']);st.markdown('**When to stop:** '+s['check'])
    st.write('**Finish:** '+steps[-1]['action'])
    st.markdown('[Darktable manual](https://docs.darktable.org/usermanual/) · [LightCraft features](https://getartcraft.com/apps/lightcraft)')
elif workspace=='Diagnostics':
    st.subheader('Understand the measurements')
    cols=st.columns(3);cols[0].metric('Near-white pixels',f"{c['near_white']:.2f}%");cols[1].metric('Strong color',f"{c['high_sat']:.2f}%");cols[2].metric('Texture / noise proxy','N/A' if m['noise'] is None else f"{m['noise']:.2f}")
    st.caption('Near-white = potentially bright detail to inspect; strong color = potentially competing saturation; texture proxy = fine variation, not a calibrated sensor-noise measurement.')
    st.subheader('RGB histogram');st.write('Left is dark, right is bright. Peaks show common brightness levels. A pileup at an edge may suggest clipping. A dark scene need not have a centered histogram.')
    st.line_chart({'Red':m['hist'][:,0],'Green':m['hist'][:,1],'Blue':m['hist'][:,2]},color=['#dd5555','#55aa55','#5588ee'])
    st.subheader('Candidate regions');st.write('These maps help you find areas to inspect or mask in your editor; they do not identify objects reliably.')
    cols=st.columns(3);cols[0].image(m['sky'].astype('uint8')*255,caption='Blue regions · possible sky');cols[1].image(m['shadow'].astype('uint8')*255,caption='Dark regions · possible shadow edits');cols[2].image(np.clip(m['heat']*12,0,1),caption='Fine texture · grain or detail')
    with st.expander('Camera and technical data',expanded=level=='Professional'):
        st.write('Metadata can identify the capture settings if the file retains them. RAW values here describe a rendered preview, not sensor clipping.')
        st.json(meta);st.write({k:v for k,v in m.items() if not isinstance(v,np.ndarray)});st.write('Channel near-clipping (R/G/B %):',c['channel_clip'])
elif workspace=='Review & export':
    st.subheader('Take the recipe with you')
    st.write('Save the text guide to follow in your editor, or JSON for a structured record. Export the preview for comparison only; it is not a full-resolution developed RAW.')
    report=dict(version='1.1.0',file=f.name,editor=editor,style=style,metadata=meta,measurements={k:v for k,v in m.items() if not isinstance(v,np.ndarray)},color=c,neutral=neutral,steps=steps,preview_controls=p)
    text='PhotoLab 1.1.0 | '+f.name+' | '+editor+'\n\n'+ '\n\n'.join(f'{j}. [{s["priority"]}] {s["module"]}\n{s["action"]}\nWhy: {s["why"]}\nVerify: {s["check"]}' for j,s in enumerate(steps,1))
    st.download_button('Download editing guide (.txt)',text,file_name='photolab-guide.txt');st.download_button('Download analysis (.json)',json.dumps(report,indent=2),file_name='photolab-recipe.json')
    buf=io.BytesIO();Image.fromarray(b).save(buf,format='JPEG',quality=95);st.download_button('Download preview (.jpg)',buf.getvalue(),file_name='photolab-preview.jpg')
    st.subheader('Review your finished edit');st.write('After editing the original in your desktop editor, export a JPEG and compare it with the starting point. Use similar crops and color profiles. Numbers are not an aesthetic grade.')
    revised=st.file_uploader('Upload edited JPEG',type=['jpg','jpeg'],key='revised')
    if revised:
        try:
            ra,_,rm,rc=process(revised.getvalue(),revised.name);x,y=st.columns(2);x.image(a,caption='Original');y.image(ra,caption='Your actual edit');st.table([{'Metric':k,'Original':m[k],'Edited':rm[k]} for k in ['noise','dark','bright','range','saturation']]);st.write(palette_strategy(rc)[0]);st.caption('Inspect grain, highlight detail and the main subject visually before making further changes.')
        except Exception as e: st.error(f'Could not review the edited JPEG: {e}')
st.markdown('<div class="pl-foot">PHOTOLAB 1.1.0 &nbsp; / &nbsp; Understand light. Refine color. Make it yours.</div>',unsafe_allow_html=True)

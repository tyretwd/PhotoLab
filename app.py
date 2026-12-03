import io, json, hashlib, shutil, subprocess, tempfile
from pathlib import Path
import numpy as np
import streamlit as st
import streamlit.components.v1 as components
from PIL import Image
from engine import load, analyze
from colorlab import diagnostics, defaults, render, instructions, scope, sample, marked
from wheel import wheel_html
st.set_page_config(page_title='PhotoLab 2',layout='wide')
st.title('PhotoLab 2 · Photo editing coach')
st.caption('Offline • JPEG + DNG • correction first, creative grading second')
editor=st.sidebar.selectbox('Editing software',['Darktable','Lightcraft (generic workflow)'])
style=st.sidebar.selectbox('Target look',['Natural','Cinematic','Moody','Vibrant'])
if editor!='Darktable': st.sidebar.warning('Lightcraft identity/version is unconfirmed. Instructions use generic editing controls, not verified menus.')
files=st.file_uploader('Upload original photographs',type=['jpg','jpeg','dng'],accept_multiple_files=True)
@st.cache_data(show_spinner=False,max_entries=6)
def process(data,name):
    a,meta=load(data,name); return a,meta,analyze(a),diagnostics(a)
@st.cache_data(show_spinner=False,max_entries=4)
def make_preview(a,p): return render(a,p)
@st.cache_data(show_spinner=False,max_entries=4)
def make_wheel(a): return wheel_html(a)
if not files: st.info('Upload a photograph to receive a prioritized editing recipe.'); st.stop()
rows=[]
for f in files:
    try:
        a,meta,m,c=process(f.getvalue(),f.name); rows.append((f,a,meta,m,c))
    except Exception as e: st.error(f'{f.name}: {e}')
if not rows: st.stop()
if len(rows)>1: st.dataframe([{'File':f.name,'Noise proxy':m['noise'],'Near white %':c['near_white'],'Highly saturated %':c['high_sat']} for f,a,meta,m,c in rows],hide_index=True)
i=st.selectbox('Active photo',range(len(rows)),format_func=lambda i:rows[i][0].name)
f,a,meta,m,c=rows[i]; raw=f.name.lower().endswith('.dng'); ident=hashlib.sha256(f.getvalue()).hexdigest()[:12]; key=ident+'-'+style
base=defaults(m,c,style); p={}
sliders=[('ev','Exposure (EV)',-1.5,1.5,.05),('lift','Shadow lift (trial EV)',0.,1.,.05),('high','Highlight reduction (trial EV)',-1.,0.,.05),('denoise','Preview denoise',0.,12.,.5),('sat','Global saturation (%)',-35.,35.,1.),('warm','Warmth (preview units)',-15.,15.,.5),('tint','Magenta / green (preview units)',-15.,15.,.5),('split','Cool shadows / warm highlights',-15.,15.,.5),('contrast','Contrast (preview %)',-20.,20.,1.),('hue_sat','Selected hue saturation (%)',-50.,50.,1.)]
with st.sidebar:
    st.subheader('Adjust the recipe')
    if st.button('Reset to photo-specific defaults'):
        for k in base: st.session_state.pop(key+k,None)
    for k,label,lo,hi,step in sliders[:4]: p[k]=st.slider(label,lo,hi,float(base[k]),step,key=key+k)
    with st.expander('Color grading controls',expanded=True):
        for k,label,lo,hi,step in sliders[4:9]: p[k]=st.slider(label,lo,hi,float(base[k]),step,key=key+k)
        hues=['Red','Orange','Yellow','Green','Cyan','Blue','Purple','Magenta']
        p['hue']=st.selectbox('Selective color',hues,index=hues.index(base['hue']),key=key+'hue')
        k,label,lo,hi,step=sliders[9]; p[k]=st.slider(label,lo,hi,float(base[k]),step,key=key+k)
    st.caption('Slider values drive the approximate preview and the editing guide. Preview-only units do not map 1:1 to editor controls.')
b=make_preview(a,p); bc=diagnostics(b)
t1,t2,t3,t4=st.tabs(['Editing guide','Color lab','Technical diagnostics','Review & export'])
with t2:
    st.subheader('Is color grading necessary?')
    st.write('Correction is justified by a verified cast, objectionable saturation or a specific tonal problem. Creative grading is optional. A blue sky or warm foliage is not evidence of an incorrect white balance.')
    if c['high_sat']>12: st.warning(f"{c['high_sat']:.1f}% of the image is highly saturated. Inspect the strongest colors before adding saturation.")
    else: st.info('No broad high-saturation flag. Start with a natural grade; do not force a color change.')
    st.subheader('Interactive hue wheel')
    st.caption('Inspired by Darktable Landscapes’ Hue Wheel Picker. Click several meaningful colors, compare hue spacing, and save the wheel. Original implementation; no external requests.')
    which=st.radio('Sample source',['Original','Preview'],horizontal=True,key=key+'wheel_source')
    components.html(make_wheel(a if which=='Original' else b),height=850,scrolling=True)
    st.caption('The wheel is an independent local sampler; changing its source or rerunning the app may reset its samples. Export samples before changing other settings.')
    st.subheader('Suggested color strategy')
    ranked=sorted(c['hues'],key=lambda r:r['coverage'],reverse=True)
    first,second=ranked[:2]
    if first['coverage']>5 and second['coverage']>5:
        from colorlab import HUES,CENTERS
        h1,h2=[int(CENTERS[HUES.index(r['color'])]) for r in (first,second)]
        distance=abs((h1-h2+180)%360-180)
        st.write(f"Your two leading color families are **{first['color']} ({first['coverage']:.1f}%)** and **{second['color']} ({second['coverage']:.1f}%)**. Their representative hue centers are about {distance}° apart.")
        if distance>=145: st.success('You already have a strong near-complementary palette. Preserve it before adding split toning.')
        elif distance<=45: st.info('The leading colors are closely related. Consider keeping the subtle, unified palette rather than forcing complementary colors.')
        else: st.info('The leading colors are separated. Decide which should be the subject color; keep competing colors restrained.')
        if first['coverage']>40: st.write(f"Optional: if {first['color'].lower()} distracts from your subject, select it in the sidebar and try −5% selective saturation first. Avoid reducing all colors globally.")
    else: st.info('No two substantial color families detected. Do not force a color scheme.')
    st.subheader('Dominant hue distribution')
    for row in sorted(c['hues'],key=lambda r:r['coverage'],reverse=True):
        if row['coverage']>.1:
            col1,col2,col3=st.columns([1,3,2]); col1.color_picker(row['color'],row['swatch'],disabled=True,key=ident+'swatch'+row['color']); col2.progress(min(1.,row['coverage']/100),text=f"{row['coverage']:.1f}% of image"); col3.write(f"Median saturation: {row['saturation']:.0f}%")
    st.caption('Coverage excludes weakly colored, very dark and near-white pixels. Percentages need not sum to 100%.')
    st.subheader('Tonal color balance')
    st.dataframe(c['zones'],hide_index=True); st.caption('Lab a*: green (−) to magenta (+); b*: blue (−) to yellow (+). Real subject colors affect these medians; they are not automatic cast estimates.')
    st.subheader('Neutral patch check')
    st.write('Select a region that you know should be gray or white. Do not use sky, skin, foliage or colored reflections as a white-balance reference.')
    neutral_on=st.checkbox('I can identify a genuinely neutral object',key=key+'neutral_on'); neutral=None
    if neutral_on:
        cols=st.columns(3); xp=cols[0].slider('Horizontal position (%)',0,100,50,key=key+'xp'); yp=cols[1].slider('Vertical position (%)',0,100,50,key=key+'yp'); radius=cols[2].slider('Patch diameter (%)',1,15,3,key=key+'radius'); neutral=sample(a,xp,yp,radius)
        cols=st.columns(2); cols[0].image(marked(a,neutral),caption='White outline marks sample'); cols[1].write({k:neutral[k] for k in ['rgb','hex','a','b','valid']}); cols[1].write('A positive b* means yellow; negative b* means blue. Positive a* means magenta; negative a* means green.')
        if not neutral['valid']: st.warning('Patch too dark, clipped or uneven. Choose another neutral object.')
        else:
            st.write(f"Trial preview correction: warmth {neutral['warm']:+.1f}, tint {neutral['tint']:+.1f}. Use the sidebar to test these values; judge visually. These are not Kelvin or native editor units.")
    st.subheader('Color scopes')
    kind=st.selectbox('Scope',['Vectorscope','RGB waveform','Luma waveform']); cols=st.columns(2); cols[0].image(scope(a,kind),caption='Original'); cols[1].image(scope(b,kind),caption='Edited preview'); st.caption('Vectorscope is HSV-based, not a calibrated video scope. Waveforms show display RGB / luma across the image.')
steps=instructions(m,c,p,editor,raw,neutral)
with t1:
    cols=st.columns(2); cols[0].image(a,caption='Original rendered image'); cols[1].image(b,caption='Approximate edited preview')
    cols=st.columns(3); cols[0].metric('Near white pixels',f"{bc['near_white']:.2f}%",f"{bc['near_white']-c['near_white']:+.2f} pp",delta_color='off'); cols[1].metric('High saturation',f"{bc['high_sat']:.2f}%",f"{bc['high_sat']-c['high_sat']:+.2f} pp",delta_color='off'); cols[2].metric('Noise proxy', 'N/A' if m['noise'] is None else f"{m['noise']:.2f}")
    st.subheader('Your editing recipe')
    st.caption('Apply = suggested trial; Check = inspect before changing; Optional = artistic choice. Values are starting points, not guaranteed results.')
    for j,s in enumerate(steps,1):
        done=st.checkbox(f'{j:02d} · {s["priority"]} · {s["module"]}',key=key+editor+str(j)+hashlib.md5(s['action'].encode()).hexdigest()[:8]); st.write(s['action']); st.caption('Verify: '+s['check']); st.divider()
    st.markdown('[Darktable: color balance RGB manual](https://docs.darktable.org/usermanual/5.8/en/module-reference/processing-modules/color-balance-rgb/) · [Color equalizer manual](https://docs.darktable.org/usermanual/5.8/en/module-reference/processing-modules/color-equalizer/)')
with t3:
    st.subheader('RGB histogram'); st.line_chart({'Red':m['hist'][:,0],'Green':m['hist'][:,1],'Blue':m['hist'][:,2]},color=['#dd5555','#55aa55','#5588ee']); st.caption('Rendered preview only; not RAW sensor clipping.')
    st.json(meta); st.write({k:v for k,v in m.items() if not isinstance(v,np.ndarray)}); st.write('Channel near-clipping percentages (R/G/B):',c['channel_clip'])
    cols=st.columns(3); cols[0].image(m['sky'].astype('uint8')*255,caption='Candidate blue sky regions'); cols[1].image(m['shadow'].astype('uint8')*255,caption='Shadow regions'); cols[2].image(np.clip(m['heat']*12,0,1),caption='Texture/noise residual'); st.caption('Masks are heuristic, not semantic selections. Residual includes detail as well as noise.')
with t4:
    report=dict(file=f.name,editor=editor,style=style,metadata=meta,measurements={k:v for k,v in m.items() if not isinstance(v,np.ndarray)},color=c,neutral=neutral,steps=steps,preview_controls=p)
    text='\n\n'.join(f'{j}. [{s["priority"]}] {s["module"]}\n{s["action"]}\nVerify: {s["check"]}' for j,s in enumerate(steps,1))
    st.download_button('Export editing guide',text,file_name='editing-guide.txt'); st.download_button('Export analysis and recipe JSON',json.dumps(report,indent=2),file_name='recipe.json')
    buf=io.BytesIO(); Image.fromarray(b).save(buf,format='JPEG',quality=95); st.download_button('Export preview JPEG (not full resolution)',buf.getvalue(),file_name='preview.jpg')
    if st.button('Open original working copy in Darktable'):
        exe=shutil.which('darktable'); mac=Path('/Applications/darktable.app')
        if not exe and not mac.exists(): st.error('Darktable not found.')
        else:
            folder=Path(tempfile.mkdtemp(prefix='photolab-')); path=folder/Path(f.name).name; path.write_bytes(f.getvalue()); subprocess.Popen([exe,str(path)] if exe else ['open','-a',str(mac),str(path)]); st.info(f'Working copy at {path}; original unchanged.')
    revised=st.file_uploader('Reassess an edited JPEG',type=['jpg','jpeg'],key='revised')
    if revised:
        try:
            ra,_,rm,rc=process(revised.getvalue(),revised.name); cols=st.columns(2); cols[0].image(a,caption='Original'); cols[1].image(ra,caption='Your edit'); st.table([{'Metric':k,'Original':m[k],'Edited':rm[k]} for k in ['noise','dark','bright','range','saturation']]); st.caption('Compare similar crops and rendering sizes; these measurements are not an aesthetic score.')
        except Exception as e: st.error(str(e))

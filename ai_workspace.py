"""Streamlit integration. All AI calls require consent and an explicit button."""
import hmac, os, hashlib
import streamlit as st
from ai_coach import MODELS, Budget, AIError, jpeg_preview, evidence, build_prompt, cache_key, generate
from engine import load, analyze
from colorlab import diagnostics

@st.cache_resource
def shared_budget(): return Budget()

def setting(name,default=''):
    try: return st.secrets.get(name,os.environ.get(name,default))
    except Exception: return os.environ.get(name,default)

def number(name,default,upper):
    try: return max(1,min(upper,int(setting(name,default))))
    except (ValueError,TypeError): return default

def show_result(result,filename):
    st.caption('Model: '+result['model']+' · AI interpretation, not a verified measurement or exact editor preset.')
    st.markdown(result['text'],unsafe_allow_html=False)
    st.download_button('Save AI guidance (.md)',result['text'],file_name=filename,mime='text/markdown',key='ai-download-'+hashlib.sha256(filename.encode()).hexdigest()[:10])

def workspace(a,meta,m,c,ident,editor,style,level):
    st.subheader('AI photography coach')
    st.write('Get a scene-specific second opinion on light, composition, color and detail. PhotoLab combines a rendered image with measured evidence, then explains the edits to try in your editor. It cannot verify RAW highlight recovery, focus or fine grain from a resized preview.')
    api_key=str(setting('GEMINI_API_KEY')).strip(); access=str(setting('AI_ACCESS_CODE'))
    if not api_key or len(access)<12:
        st.info('AI is not configured. The site owner must add GEMINI_API_KEY and an AI_ACCESS_CODE of at least 12 characters in Streamlit Secrets. Guided recipe, Color studio and Diagnostics work without AI.'); return
    code=st.text_input('Private AI access code',type='password',key='ai_access_input',help='Only people with your site owner’s code can spend the shared free quota.')
    if not hmac.compare_digest(code.encode('utf-8'),access.encode('utf-8')):
        if code: st.warning('Incorrect access code.')
        return
    consent=st.checkbox('I agree to send the selected rendered JPEG preview(s), non-location technical measurements and my AI instructions to Google Gemini.',key='ai_consent')
    st.caption('Optional cloud service: Google may use free-tier inputs and outputs to improve its products. Do not submit sensitive or confidential photos. Original RAW bytes, EXIF GPS and filenames are not sent. Standard analysis does not contact Gemini. [Google terms](https://ai.google.dev/gemini-api/terms)')
    model=MODELS[st.radio('AI model',list(MODELS),horizontal=True,help='Detailed for nuanced critiques; Economy for routine questions or if its free quota fits your project better. No automatic model switching.')]
    daily=number('AI_DAILY_LIMIT',30,10000); rpm=number('AI_MINUTE_LIMIT',4,1000); budget=shared_budget(); count,minute=budget.status()
    st.caption(f'PhotoLab process counter: {count}/{daily} attempts today · {minute}/{rpm} in the last minute. Resets on server restart; Google enforces actual project limits separately. [Check actual quota](https://aistudio.google.com/rate-limit)')
    goal=st.text_area('What are you trying to achieve? (optional)',max_chars=600,placeholder='Example: natural autumn colors, cleaner sky, more visible trees without losing contrast.',key='ai_goal_'+ident)
    metric=evidence(m,c,meta); original=jpeg_preview(a)
    cache=st.session_state.setdefault('ai_cache',{})
    def run(task,prompt,images,label,filename):
        k=cache_key(model,prompt,images)
        result=cache.get(k)
        if result is None:
            if st.button(label,disabled=not consent,key='ai-run-'+task):
                try:
                    with st.spinner('Analyzing with Gemini…'):
                        result=generate(api_key,model,prompt,images,budget,daily,rpm)
                    cache[k]=result
                    while len(cache)>24: cache.pop(next(iter(cache)))
                except AIError as e: st.warning(str(e)); st.info('Switch to Guided recipe or Color studio to continue without AI.')
        else: st.caption('Reused this session’s matching analysis. No additional request.')
        if result is not None: show_result(result,filename)
        return result
    task=st.radio('Choose a task',['Photo critique','Ask a follow-up','Match a reference','Review an edit'],horizontal=True,key='ai_task')
    critique_prompt=build_prompt('critique',editor,style,level,metric,goal)
    critique_key=cache_key(model,critique_prompt,[original])
    if task=='Photo critique':
        st.caption('One request gives you prioritized general edits, optional grading, composition, local adjustments, and what to leave alone.')
        run('critique',critique_prompt,[original],'Analyze photograph','photolab-ai-critique.md')
    elif task=='Ask a follow-up':
        prior=cache.get(critique_key)
        if not prior: st.info('Run Photo critique with the current model, editor, look and goal first.'); return
        question=st.text_area('Your question',max_chars=1200,placeholder='How can I brighten only the trees in Darktable?',key='ai_question_'+ident)
        again=st.checkbox('Re-examine the photo for this question',help='Off saves image tokens by using the existing critique and measurements. On sends the image again.',key='ai_look_again')
        if question.strip():
            prompt=build_prompt('question',editor,style,level,metric,goal,prior['text'],question)
            run('question',prompt,[original] if again else [],'Ask PhotoLab','photolab-ai-answer.md')
    else:
        ref=task=='Match a reference'; taskid='reference' if ref else 'review'
        st.write('Upload a photograph whose look you want to approach.' if ref else 'Upload the JPEG you exported from your editing software. PhotoLab compares it with the original and identifies useful next steps.')
        other=st.file_uploader('Reference JPEG' if ref else 'Edited JPEG',type=['jpg','jpeg'],key='ai_other_'+taskid)
        if other is None: return
        try:
            data=other.getvalue(); digest=hashlib.sha256(data).hexdigest()
            cached=st.session_state.get('ai_second')
            if not cached or cached[0]!=digest:
                arr,mm=load(data,other.name); cached=(digest,arr,evidence(analyze(arr),diagnostics(arr),mm)); st.session_state['ai_second']=cached
            _,arr,metrics2=cached
        except Exception:
            st.error('Could not read the second JPEG. Try exporting it again.'); return
        l,r=st.columns(2);l.image(a,caption='Original');r.image(arr,caption='Reference' if ref else 'Your edit')
        prompt=build_prompt(taskid,editor,style,level,metric,goal,other_metrics=metrics2)
        run(taskid,prompt,[original,jpeg_preview(arr)],'Compare photographs','photolab-ai-'+taskid+'.md')

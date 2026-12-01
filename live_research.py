"""Public Streamlit BYOK UI. No shared results, keys, cache or archive writes."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
import time

# Shared capacity control only; no user data is stored in module globals.
SLOTS = threading.BoundedSemaphore(2)
ROOT = Path(__file__).resolve().parent

def execute(company, model, google, tavily):
    if not (re.fullmatch(r'[\w .,&()\-\'’]{2,100}',company) and re.fullmatch(r'gemini-[a-z0-9.\-]{2,60}',model)):
        raise ValueError('Enter a valid company name and Gemini model ID.')
    if not google or not tavily:
        raise ValueError('Both API keys must be entered.')
    if any(len(k)>200 or any(c.isspace() or not c.isprintable() for c in k) for k in (google,tavily)):
        raise ValueError('API keys contain invalid whitespace or characters.')
    # Explicit allowlist excludes provider credentials, tracing and proxy overrides.
    env = {k:v for k,v in os.environ.items() if k.upper() in {'PATH','SYSTEMROOT','WINDIR','TEMP','TMP','TMPDIR','LANG','LC_ALL','SYSTEMDRIVE','COMSPEC','PATHEXT','LD_LIBRARY_PATH'}}
    env.update({'PYTHONIOENCODING':'utf-8','PYTHONDONTWRITEBYTECODE':'1','LANGSMITH_TRACING':'false','LANGCHAIN_TRACING_V2':'false'})
    if not SLOTS.acquire(blocking=False):
        raise RuntimeError('Research capacity is busy. Try again later.')
    try:
        proc = subprocess.run([sys.executable, str(ROOT/'live_worker.py')], cwd=ROOT,
            input=json.dumps(dict(company=company,model=model,google=google,tavily=tavily)),
            text=True, encoding='utf-8', stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            env=env, timeout=180, check=False)
        if proc.returncode != 0:
            raise RuntimeError('Research worker failed. Check model access and try again.')
        try: response=json.loads(proc.stdout)
        except ValueError: raise RuntimeError('Research worker returned an invalid response.') from None
        if not response.get('ok'): raise RuntimeError('Research failed. Check credentials, model availability and quota.')
        return response['result']
    finally:
        SLOTS.release()

def render_live():
    import streamlit as st
    import pandas as pd
    from utils import export_excel
    st.header('AI research lab | Live BYOK')
    st.info('Explore the bundled data freely. Live research uses your own Gemini and Tavily accounts; provider charges may apply.')
    st.caption('Keys are sent to this hosted server and their respective API providers. They are cleared from the form on submission and are not deliberately stored in files or shared caches. Use restricted or disposable keys; local CLI is preferable for sensitive credentials.')
    st.markdown('[Gemini API keys](https://aistudio.google.com/apikey) · [Tavily API keys](https://app.tavily.com/)')
    with st.form('byok',clear_on_submit=True):
        company=st.text_input('Pharmaceutical company',value='Pfizer Inc.',max_chars=100)
        model=st.text_input('Gemini model ID',value='gemini-3.5-flash-lite',max_chars=70)
        google=st.text_input('Gemini API key',type='password',max_chars=200)
        tavily=st.text_input('Tavily API key',type='password',max_chars=200)
        consent=st.checkbox('I understand that this sends my keys to the hosted server and may consume my API credits.')
        submit=st.form_submit_button('Run live research',type='primary')
    if submit:
        if not consent: st.warning('Please acknowledge the credential and billing notice.')
        elif time.monotonic()-st.session_state.get('byok_last',-1000)<30: st.warning('Please allow 30 seconds between requests.')
        else:
            st.session_state['byok_last']=time.monotonic()
            st.session_state.pop('byok_result',None)
            with st.spinner('Running bounded research workflow...'):
                try:
                    st.session_state['byok_result']=execute(company.strip(),model.strip(),google.strip(),tavily.strip())
                except subprocess.TimeoutExpired: st.error('Research exceeded the 180-second limit and was stopped.')
                except ValueError: st.error('Check the company, model ID and both API keys.')
                except RuntimeError: st.error('Research did not complete. Check model access, credentials, quota or server capacity.')
                except Exception: st.error('Research could not complete. No raw error details are displayed.')
    del google,tavily
    if st.button('Clear session research result'):
        st.session_state.pop('byok_result',None)
    result=st.session_state.get('byok_result')
    if not result: return
    r=result['record']
    st.subheader(r['company'])
    st.metric('Fields populated',f"{r['coverage']}/9")
    st.caption('Review required · live results remain separate from the bundled benchmark.')
    for field, f in r['fields'].items():
        st.markdown('**'+field.replace('_',' ').title()+'**')
        st.text(f['value'])
        st.caption('Evidence: '+', '.join(f['source_ids']))
    st.subheader('Numerical observations')
    if result['observations']: st.dataframe(pd.DataFrame(result['observations']).drop(columns=['evidence'],errors='ignore'),hide_index=True)
    else: st.info('No supported numerical observations extracted by the conservative parser.')
    with st.expander('Evidence and review flags'):
        st.dataframe(pd.DataFrame(r['sources']),hide_index=True)
        for flag in r.get('warnings',[])+r.get('quality_flags',[]): st.text(flag)
        for flag in result['flags']: st.text(str(flag.get('issue','')))
    st.download_button('Download research JSON',json.dumps(result,ensure_ascii=False,indent=2),'live_research.json','application/json')
    st.download_button('Download Excel report',export_excel([r]),'live_research.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

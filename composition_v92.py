import json
from pathlib import Path
import pandas as pd
from composition_v91 import render_composition as original, donut

def evidence_rows():
    return json.loads(Path(__file__).with_name('composition_evidence_v92.json').read_text(encoding='utf-8'))

def revenue_options(obs):
    d=obs[(obs.metric=='revenue') & (obs.period=='FY2026') & (obs.unit=='INR crore') & (obs.value>0)]
    return {c:g.drop_duplicates(['value','basis','url']).reset_index(drop=True) for c,g in d.groupby('company')}

def render_composition(st,obs,flags,historical_flags):
    st.header('Expanded composition studio')
    st.caption('Offline evidence extension · selected companies only · all values remain review required')
    rows=[r for r in evidence_rows() if r['company'] in set(obs.company)]
    a,b=st.columns(2)
    for col,kind in [(a,'Emissions'),(b,'Renewables')]:
        with col:
            st.subheader(kind)
            options=[r for r in rows if r['kind']==kind]
            if options:
                i=st.selectbox('Company / boundary / period',range(len(options)),format_func=lambda i: ' · '.join(options[i][k] for k in ['company','scope','period']),key='v92_'+kind)
                r=options[i]
                st.plotly_chart(donut(r['labels'],r['values'],r['unit']),use_container_width=True,key='v92_chart_'+kind)
                st.caption(r['note']+'; independent verification pending.')
                st.markdown('[Source excerpt origin]('+r['url']+')')
                with st.expander('Saved evidence'): st.write(r['evidence'])
            else: st.info('No additional compatible saved evidence for selected companies.')
    st.subheader('Additional regulatory portfolio')
    for r in rows:
        if r['kind']=='Regulatory':
            st.markdown('**'+r['company']+' · '+r['period']+'**')
            st.plotly_chart(donut(r['labels'],r['values'],r['unit']),use_container_width=True,key='v92_reg_'+r['company'])
            st.caption(r['note']); st.markdown('[Evidence]('+r['url']+')')
            with st.expander('Saved regulatory evidence'): st.write(r['evidence'])
    st.subheader('FY2026 selected-peer revenue composition')
    st.caption('Share of included observed revenue, not industry market share. Accounting definitions may differ. No automatic resolution of competing values.')
    chosen=[]
    for c,g in revenue_options(obs).items():
        if g.value.nunique()>1:
            i=st.selectbox(c+' — competing values',[-1]+list(range(len(g))),format_func=lambda i: 'Exclude unresolved company' if i==-1 else f"₹{g.iloc[i].value:,.2f} Cr | {g.iloc[i].basis} | {g.iloc[i].url}",key='v92_rev_'+c)
            if i<0: continue
        else: i=0
        chosen.append(g.iloc[i])
    if chosen:
        d=pd.DataFrame(chosen)
        st.plotly_chart(donut(d.company.tolist(),d.value.tolist(),'INR crore'),use_container_width=True,key='v92_revenue')
        st.caption(f'{len(d)} of {obs.company.nunique()} selected companies included. Explicit choices are scenarios, not verified reconciliations.')
        st.dataframe(d[['company','value','basis','url']],hide_index=True,use_container_width=True)
    else: st.info('No eligible revenue observations selected.')
    with st.expander('Additional evidence coverage',expanded=True):
        d=pd.DataFrame([{'Company':c,**{k:sum(r['company']==c and r['kind']==k for r in rows) for k in ['Emissions','Renewables','Regulatory']}} for c in sorted(set(obs.company))])
        st.dataframe(d,hide_index=True,use_container_width=True)
        st.caption('Counts are available additional chart configurations, not metric values. Zero means no additional configuration; original charts appear below.')
    original(st,obs,flags,historical_flags)

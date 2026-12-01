from pathlib import Path
import io
import json
import pandas as pd
import streamlit as st
import plotly.express as px
import html
from analytics_v9 import conflicts, comparable, historical, trend_stats, pairs
import plotly.graph_objects as go
from composition_v92 import render_composition

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title='PharmaIntel AI | Research Command Centre', page_icon='💊', layout='wide')
st.markdown("""<style>
.block-container{padding-top:4.5rem !important;max-width:1500px} [data-testid="stMetric"]{background:white;border:1px solid #dce5ee;border-radius:14px;padding:11px;box-shadow:0 3px 12px #17364a08} [data-testid="stSidebar"]{border-right:1px solid #dce5ee} .hero{padding:12px 22px;border-radius:16px;background:linear-gradient(115deg,#102c43,#087f83);color:white;margin-bottom:8px} .hero h1{color:white;margin:0;font-size:1.7rem;letter-spacing:-1px} .hero p{margin:8px 0 0;color:#d5f5ef} .eyebrow{font-size:11px;letter-spacing:2px;color:#9ce2dd;font-weight:700} [data-testid="stExpander"]{background:white;border-radius:12px} h2{letter-spacing:-.6px}
</style>""",unsafe_allow_html=True)
st.markdown('<div class="hero"><div class="eyebrow">SECTOR INTELLIGENCE / RESEARCH TERMINAL</div><h1>PharmaIntel AI</h1><p>Financial analytics · ESG · Regulatory intelligence | V9.2</p></div>',unsafe_allow_html=True)

def load(path, default):
    try: return json.loads((ROOT/path).read_text(encoding='utf-8'))
    except (OSError, ValueError): return default

history=load('demo_data/research.json',[])
records={r['company']:r for r in history}
snapshot=load('demo_data/quantitative.json',{})
if not snapshot.get('observations'):
    st.error('Bundled demonstration dataset is missing or empty.')
    st.stop()
obs=pd.DataFrame(snapshot['observations'])
flags=pd.DataFrame(snapshot.get('flags',[]),columns=['company','issue'])
historical_flags=pd.DataFrame(snapshot.get('historical_flags',[]),columns=['company','issue'])
with st.sidebar:
    st.title('Intelligence workspace')
    st.caption('PHARMAINTEL / V9.2')
    page=st.radio('Navigation',['Decision analytics','Executive overview','AI research lab','Financial intelligence','ESG observatory','Regulatory intelligence','Competitive benchmarking','Evidence & audit','Company dossiers','Research history','Methodology'])
    selected=st.multiselect('Companies',sorted(set(records)|set(obs.company)),default=sorted(set(records)|set(obs.company)))
    st.caption('Public demonstration · no API calls or credentials required.')
    st.caption('V9.2 · Research prototype · Review required')
rs=[records[c] for c in selected if c in records]
if not obs.empty: obs=obs[obs.company.isin(selected)]
if not flags.empty: flags=flags[flags.company.isin(selected)]

def table(df):
    if df.empty: st.info('No observations available for this selection. Missing is not zero.')
    else:
        labels={c:c.replace('_',' ').title() for c in df.columns}
        config={c:st.column_config.Column(label) for c,label in labels.items()}
        if 'url' in df: config['url']=st.column_config.LinkColumn('Evidence',display_text='Open source')
        st.dataframe(df,hide_index=True,use_container_width=True,column_config=config)

def short(name):
    if name == 'Sun Pharmaceutical Industries Limited': return 'Sun Pharma'
    return name.replace(' Pharmaceuticals Limited','').replace(' Pharmaceutical Industries Limited','').replace(' Limited','')

def quantitative(metrics, comparison=False):
    if obs.empty: st.info('No consolidated observations found.'); return
    d=comparable(obs[obs.metric.isin(metrics)])
    if d.empty: st.info('No matching observations.'); return
    periods=sorted(d.period.unique())
    period=st.selectbox('Reporting period',['All periods']+periods,key='period_'+str(metrics))
    if period!='All periods': d=d[d.period==period]
    for (metric,period,unit,basis),g in d.groupby(['metric','period','unit','basis']):
        st.subheader(metric.replace('_',' ').title())
        st.caption(f'{period} · {unit} · {basis} · unverified source data')
        if g.groupby('company').value.nunique().gt(1).any():
            st.warning('Conflicting observations: chart suppressed. Inspect evidence.'); continue
        g=g.drop_duplicates('company').copy()
        if len(g)==1:
            if comparison: st.info('Only one company has comparable data. No competitive chart shown.')
            else: st.metric(short(g.iloc[0].company),f'{g.iloc[0].value:,.2f} {unit}')
            continue
        g['Company']=g.company.map(short)
        fig=px.bar(g.sort_values('value'),x='value',y='Company',orientation='h',text_auto=',.2f',hover_data=['period','basis','unit'],color_discrete_sequence=['#087f83'])
        fig.update_layout(height=max(230,65*len(g)+100),margin=dict(l=10,r=55,t=15,b=30),plot_bgcolor='white',paper_bgcolor='white',xaxis_title=unit,yaxis_title=None,font=dict(color='#142d42'))
        fig.update_traces(textposition='auto')
        st.plotly_chart(fig,use_container_width=True,key=f'chart_{metric}_{period}_{unit}_{basis}')
    with st.expander('Numerical evidence table'):
        table(d.drop(columns=['evidence'],errors='ignore'))

def show_fields(keys):
    for r in rs:
        with st.expander(r['company'],expanded=len(rs)==1):
            st.caption(f"{r.get('coverage',0)}/9 fields · {r.get('retrieved_at_utc','')} · review required")
            for k in keys:
                f=r.get('fields',{}).get(k,{})
                st.markdown('**'+k.replace('_',' ').title()+'**')
                st.write(f.get('value','Not found'))
                st.caption('Evidence IDs: '+', '.join(f.get('source_ids',[])))
                if f.get('review_flags'): st.caption('Review: '+ '; '.join(f['review_flags']))
                for source in r.get('sources',[]):
                    if source.get('id') in f.get('source_ids',[]) and str(source.get('url','')).startswith(('https://','http://')): st.markdown('['+source['id']+']('+source['url']+')')

if page=='Decision analytics':
    st.header('Decision analytics')
    st.caption('Offline V8.1 snapshot · No API calls · All figures require independent verification')
    c=conflicts(obs)
    a,b,d,e=st.columns(4)
    a.metric('Companies',obs.company.nunique()); b.metric('Observations',len(obs)); d.metric('Metrics',obs.metric.nunique()); e.metric('Competing-value groups',len(c[['company','metric','period','unit']].drop_duplicates()))
    st.warning('Different values may reflect different definitions or rounding. Missing data is not zero. No investment or ESG rankings are implied.')
    if obs.empty: st.stop()
    tabs=st.tabs(['Peer landscape','Historical trends','Statistical lab','ESG & regulatory','Evidence integrity','Composition charts'])
    with tabs[5]:
        render_composition(st,obs,flags,historical_flags[historical_flags.company.isin(selected)])
    with tabs[0]:
        metric=st.selectbox('Metric',sorted(obs.metric.unique()),index=sorted(obs.metric.unique()).index('revenue') if 'revenue' in obs.metric.values else 0,key='v9metric')
        d=obs[obs.metric==metric]; period=st.selectbox('Period',sorted(d.period.unique(),reverse=True),key='v9period'); d=d[d.period==period]
        unit=st.selectbox('Unit',sorted(d.unit.unique()),key='v9unit'); d=d[d.unit==unit]
        st.caption('All observed values shown as points, not a resolved ranking. Color indicates stated basis.')
        fig=px.scatter(d,x='value',y='company',color='basis',hover_data=['url','method'],labels={'value':unit,'company':''}); fig.update_layout(height=max(350,35*d.company.nunique()+150),legend_title_text='Basis'); st.plotly_chart(fig,use_container_width=True)
        st.subheader('Metric availability')
        mat=obs.assign(present=1).pivot_table(index='company',columns='metric',values='present',aggfunc='max').fillna(0)
        fig=go.Figure(go.Heatmap(z=mat.values,x=mat.columns,y=mat.index,colorscale=[[0,'#e8eef5'],[1,'#087f83']],showscale=False,zmin=0,zmax=1)); fig.update_layout(height=450); st.plotly_chart(fig,use_container_width=True)
        st.caption('Teal = available; grey = missing.')
    with tabs[1]:
        m=st.selectbox('Historical metric',sorted(obs.metric.unique()),key='v9hist')
        h=historical(obs,m); stats=trend_stats(h)
        if stats.empty: st.info('No coherent multi-year series available.')
        else:
            h=h.merge(stats[['company','url','basis','unit']],on=['company','url','basis','unit']); h['series']=h.company+' | '+h.url+' | '+h.basis
            indexed=st.checkbox('Index each series to its first observation = 100',key='v9index')
            h['plot_value']=h.value
            if indexed:
                base=h.groupby('series').value.transform('first'); h=h[base>0].copy(); h['plot_value']=100*h.value/base[base>0]
            for u,g in h.groupby('unit'):
                fig=px.line(g,x='year',y='plot_value',color='company',line_group='series',markers=True,hover_data=['url','basis','value'],labels={'plot_value':'Index' if indexed else u}); st.plotly_chart(fig,use_container_width=True)
            st.caption('Same-provider series only. Competing observations elsewhere remain unresolved. CAGR uses elapsed fiscal years, not row count.')
            table(stats.round(3))
    with tabs[2]:
        st.subheader('Paired metrics · same period and source')
        metrics=sorted(obs.metric.unique()); x=st.selectbox('X metric',metrics,index=metrics.index('revenue_growth') if 'revenue_growth' in metrics else 0); y=st.selectbox('Y metric',metrics,index=metrics.index('operating_margin_excl_oi') if 'operating_margin_excl_oi' in metrics else 0)
        ps=sorted(set(obs[obs.metric==x].period)&set(obs[obs.metric==y].period),reverse=True)
        if not ps: st.info('No shared period.')
        else:
            p=st.selectbox('Shared period',ps); xb=st.selectbox('X basis',sorted(obs[(obs.metric==x)&(obs.period==p)].basis.unique())); yb=st.selectbox('Y basis',sorted(obs[(obs.metric==y)&(obs.period==p)].basis.unique())); z=pairs(obs,x,y,p,xb,yb)
            if z.empty: st.info('No compatible pairs after conflict screening.')
            else:
                fig=px.scatter(z,x='value_x',y='value_y',color='company',hover_data=['url'],labels={'value_x':x,'value_y':y}); st.plotly_chart(fig,use_container_width=True)
                if len(z)>=3 and z.value_x.nunique()>1 and z.value_y.nunique()>1: st.metric('Pearson r',f'{z.value_x.corr(z.value_y):.3f}'); st.caption(f'n={len(z)} matched observations; descriptive only, not causal.')
                else: st.info('Insufficient variation or fewer than three pairs for correlation.')
    with tabs[3]:
        d=obs[obs.metric.str.startswith(('scope_','renewable_','anda_','nda_'))]
        for (m,u),g in d.groupby(['metric','unit']):
            fig=px.scatter(g,x='period',y='value',color='company',hover_data=['basis','url'],title=m.replace('_',' ').upper(),labels={'value':u}); st.plotly_chart(fig,use_container_width=True)
        st.caption('Emissions boundaries and energy denominators are unharmonized; regulatory counts are not approval probabilities.')
        table(d.drop(columns=['evidence'],errors='ignore'))
    with tabs[4]:
        st.subheader('Competing numerical observations'); table(c.drop(columns=['evidence'],errors='ignore'))
        st.subheader('Active stored flags'); table(flags)
        st.subheader('Historical flags'); table(historical_flags[historical_flags.company.isin(selected)])
        st.download_button('Export selected observations',obs.drop(columns=['evidence'],errors='ignore').to_csv(index=False),'v9_observations.csv','text/csv')
        st.download_button('Export conflict candidates',c.drop(columns=['evidence'],errors='ignore').to_csv(index=False),'v9_conflicts.csv','text/csv')
elif page=='Executive overview':
    st.header('Executive overview')
    st.caption('Sector monitoring / saved research')
    a,b,c,d=st.columns(4)
    a.metric('Companies',len(rs)); b.metric('Saved numeric observations',len(obs)); c.metric('Source records',sum(len(r.get('sources',[])) for r in rs)); d.metric('Active stored flags',len(flags))
    st.info('All findings require review. Coverage measures completeness, not factual accuracy. Saved quantitative data may predate live reports.')
    
    left,right=st.columns([3,2])
    with left:
        st.subheader('Revenue landscape')
        if not obs.empty:
            rev=obs[(obs.metric=='revenue') & (obs.period=='FY2026') & (obs.unit=='INR crore') & (obs.basis=='source-reported revenue')]
            conflicts=rev.groupby('company').value.nunique(); rev=rev[~rev.company.isin(conflicts[conflicts>1].index)].drop_duplicates('company').copy()
            if len(rev)>1:
                rev['Company']=rev.company.map(short)
                fig=px.bar(rev.sort_values('value'),x='value',y='Company',orientation='h',text_auto=',.0f',color_discrete_sequence=['#087f83'])
                fig.update_layout(height=270,margin=dict(l=0,r=35,t=10,b=10),xaxis_title='INR crore',yaxis_title=None)
                st.plotly_chart(fig,use_container_width=True)
                st.caption('FY2026 · preliminary figures; conflicting values excluded.')
            else: st.info('Insufficient comparable revenue observations.')
    with right:
        st.subheader('Research completeness')
        for r in rs:
            st.write(short(r['company'])+f" · {r.get('coverage',0)}/9")
            st.progress(float(min(1,max(0,r.get('coverage',0)/9))))
        st.caption('Completeness is not accuracy.')
        counts=pd.Series([s.get('tier','unclassified') for r in rs for s in r.get('sources',[])],dtype=str).value_counts()
        if not counts.empty:
            fig=px.pie(names=counts.index,values=counts.values,hole=.65,color_discrete_sequence=['#087f83','#93b8c8','#e3b66d'])
            fig.update_layout(height=210,margin=dict(l=0,r=0,t=0,b=0),legend=dict(orientation='h'))
            st.plotly_chart(fig,use_container_width=True)
            st.caption('Source records by heuristic tier, not verified claims.')
    st.subheader('Numerical availability')
    if not obs.empty:
        mat=obs.assign(available=1).pivot_table(index='company',columns='metric',values='available',aggfunc='max').reindex(selected).fillna(0)
        mat.index=[short(x) for x in mat.index]
        fig=px.imshow(mat,aspect='auto',color_continuous_scale=['#edf2f7','#087f83'],zmin=0,zmax=1)
        fig.update_layout(height=180+25*len(mat),coloraxis_showscale=False,margin=dict(l=0,r=0,t=0,b=0)); fig.update_xaxes(side='top',tickangle=-25)
        st.plotly_chart(fig,use_container_width=True)
        st.caption('Teal = observation exists; grey = missing, not zero.')
    st.subheader('Company intelligence briefs')
    show_fields(['executive_summary'])
elif page=='Financial intelligence':
    st.header('Financial intelligence'); quantitative(sorted(set(obs.metric)-{'scope_1_emissions','scope_2_emissions','scope_3_emissions','renewable_energy_share','anda_filings','anda_approvals','nda_filings','nda_approvals'}) if not obs.empty else []); show_fields(['revenue','operating_margin','pe_ratio'])
elif page=='ESG observatory':
    st.header('ESG observatory'); st.warning('Reporting boundaries and energy denominators are not independently harmonized. Do not infer ESG rankings.')
    if not obs.empty:
        for company in selected:
            d=obs[(obs.company==company)&obs.metric.isin(['scope_1_emissions','scope_2_emissions','scope_3_emissions','renewable_energy_share'])]
            if d.empty: continue
            st.subheader(short(company))
            for period,g in d.groupby('period'):
                st.caption(period+' · preliminary observations')
                cols=st.columns(4)
                for i,m in enumerate(['scope_1_emissions','scope_2_emissions','scope_3_emissions','renewable_energy_share']):
                    h=g[g.metric==m]; vals=h.value.unique()
                    cols[i].metric(m.replace('_',' ').title(),f'{vals[0]:,.2f} {h.iloc[0].unit}' if len(vals)==1 else ('Conflict' if len(vals)>1 else '—'))
            with st.expander('ESG evidence'): table(d.drop(columns=['evidence'],errors='ignore'))
    show_fields(['esg_highlights'])
elif page=='Regulatory intelligence':
    st.header('Regulatory & innovation intelligence'); quantitative(['anda_filings','anda_approvals','nda_filings','nda_approvals']); show_fields(['therapeutic_areas','rd_focus','regulatory_approvals'])
elif page=='Competitive benchmarking':
    st.header('Competitive benchmarking'); st.caption('Only matching metric, period, unit and stated basis are grouped. Accounting definitions still require verification.')
    if not obs.empty:
        choices=sorted(obs.metric.unique()); metric=st.selectbox('Metric',choices,index=choices.index('revenue') if 'revenue' in choices else 0,format_func=lambda x:x.replace('_',' ').title()); quantitative([metric],comparison=True)
        st.subheader('Data availability')
        table(obs.assign(Available=1).pivot_table(index='company',columns='metric',values='Available',aggfunc='max').reset_index().fillna('Missing').replace(1,'Available'))
    else: st.info('No saved benchmark data.')
elif page=='Evidence & audit':
    st.header('Evidence & audit'); st.subheader('Active review flags'); table(flags); st.subheader('Historical review flags'); table(historical_flags[historical_flags.company.isin(selected)])
    for r in rs:
        with st.expander(r['company']):
            st.write('Current report flags:',r.get('quality_flags',[])); st.write('Execution warnings:',r.get('warnings',[]))
            for s in r.get('sources',[]):
                st.markdown('**'+str(s['id'])+'**'); st.write(s.get('title','')); 
                if str(s.get('url','')).startswith(('https://','http://')): st.link_button('Open evidence',s['url'])
                st.caption(s.get('tier','Unclassified')); st.caption('Raw source excerpt omitted from public edition; use the source link.')
    if rs: st.download_button('Download selected research JSON',json.dumps(rs,ensure_ascii=False,indent=2),'research.json','application/json')
    if not obs.empty: st.download_button('Download saved numerical observations',obs.drop(columns=['evidence'],errors='ignore').to_csv(index=False).encode('utf-8'),'observations.csv','text/csv')
elif page=='Company dossiers':
    st.header('Company dossiers')
    if rs:
        company=st.selectbox('Company dossier',[r['company'] for r in rs])
        r=records[company]
        st.subheader(company); st.caption(r.get('retrieved_at_utc',''))
        a,b,c=st.columns(3); a.metric('Coverage',f"{r.get('coverage',0)}/9"); b.metric('Sources',len(r.get('sources',[]))); c.metric('Review flags',len(r.get('quality_flags',[])))
        for k,f in r.get('fields',{}).items():
            with st.expander(k.replace('_',' ').title(),expanded=k=='executive_summary'):
                st.write(f.get('value','Not found')); st.caption('Evidence: '+', '.join(f.get('source_ids',[])))
                for source in r.get('sources',[]):
                    if source.get('id') in f.get('source_ids',[]) and str(source.get('url','')).startswith(('https://','http://')): st.link_button(source.get('id','')+' · '+source.get('title','Source')[:70],source['url'])
elif page=='Research history':
    st.header('Research history'); st.caption('Curated saved report snapshot · not the full local SQLite archive')
    visible=[r for r in history if r['company'] in selected]
    table(pd.DataFrame([{'company':r['company'],'retrieved':r.get('retrieved_at_utc',''),'coverage':r.get('coverage',0),'status':r.get('status','')} for r in reversed(visible)]))
    st.download_button('Export history JSON',json.dumps(visible,ensure_ascii=False,indent=2),'research_history.json','application/json')
elif page=='Methodology':
    st.header('Research methodology')
    st.markdown('**Pipeline:** Gemini planning → Tavily search → structured extraction → quality screening → bounded recovery → offline quantitative extraction → dashboard.')
    st.latex(r'\mathrm{Operating\ margin}=100\times\frac{Operating\ income}{Revenue}')
    st.latex(r'\mathrm{EBITDA\ margin}=100\times\frac{EBITDA}{Revenue}')
    st.write('Ratios use compatible inputs from the same source and period. Operating income, EBIT and EBITDA are kept distinct. Source tiers are heuristics, not independent verification. Missing observations are not zero; competing values are not averaged. Local SQLite storage is not guaranteed durable on cloud hosting.')
    st.write('Quantitative extraction is pattern-based and incomplete. Review full primary filings before using financial, regulatory or sustainability claims.')
else:
    st.header('AI research lab')
    st.info('Live research is disabled in this public edition. The local CLI supports Gemini and Tavily with your own credentials.')
    st.markdown('**Research workflow:** Company request → LangGraph planning → Tavily retrieval → Gemini structured extraction → quality screening → report export.')
    st.write('Explore the bundled company dossiers and decision analytics without API keys.')

st.divider()
st.caption('PharmaIntel AI · Developed by Sayak Pranab Ghosh · Research prototype, not investment advice. All observations require independent verification.')

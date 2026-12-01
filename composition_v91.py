import pandas as pd
import plotly.graph_objects as go

COLORS=['#087f83','#337da4','#d3a759','#93b8c8','#65758b']

def matched_components(df, metrics, unit):
    """Require unique nonnegative values, matching period, basis and source URL."""
    d=df[(df.metric.isin(metrics)) & (df.unit==unit)].copy()
    out=[]
    for (company,period),g in d.groupby(['company','period']):
        if any(g[g.metric==m].value.nunique()!=1 for m in metrics): continue
        for (url,basis),h in g.groupby(['url','basis']):
            if not url or not basis or set(h.metric)!=set(metrics): continue
            vals=[float(h[h.metric==m].value.iloc[0]) for m in metrics]
            if all(0<=v<float('inf') for v in vals):
                out.append((company,period,url,basis,vals)); break
    return out

def donut(labels,values,total_label):
    total=sum(values)
    fig=go.Figure(go.Pie(labels=labels,values=values,hole=.66,sort=False,marker=dict(colors=COLORS,line=dict(color='white',width=2)),textinfo='percent',hovertemplate='%{label}<br>%{value:,.2f} (%{percent})<extra></extra>'))
    fig.update_layout(height=300,margin=dict(l=10,r=10,t=12,b=65),paper_bgcolor='white',font=dict(color='#142d42',size=13),legend=dict(orientation='h',x=.5,xanchor='center',y=-.08),annotations=[dict(text=f'<b>{total:,.0f}</b><br>{total_label}',x=.5,y=.5,showarrow=False,font=dict(size=17,color='#142d42'))])
    return fig

def render_composition(st,obs,flags,historical_flags):
    st.subheader('Composition intelligence')
    st.caption('All charts respect the sidebar company selection. Counts describe observations, not verified facts.')
    a,b=st.columns(2)
    with a:
        st.markdown('**Observation methodology**')
        counts=obs.method.fillna('Unknown').value_counts()
        if len(counts): st.plotly_chart(donut([str(x).title() for x in counts.index],counts.tolist(),'observations'),use_container_width=True,key='v91_method')
        else: st.info('No observations selected.')
    with b:
        st.markdown('**Stored review flags**')
        vals=[len(flags),len(historical_flags)]
        if sum(vals): st.plotly_chart(donut(['Active','Historical'],vals,'stored flags'),use_container_width=True,key='v91_flags')
        else: st.info('No stored flags for this selection.')
        st.caption('Stored flags are not a measure of verified accuracy.')
    a,b=st.columns(2)
    with a:
        st.markdown('**Scope 1 / Scope 2 composition**')
        rows=[r for r in matched_components(obs,['scope_1_emissions','scope_2_emissions'],'tCO2e') if sum(r[4])>0]
        if rows:
            i=st.selectbox('Emissions company and period',range(len(rows)),format_func=lambda i: rows[i][0]+' · '+rows[i][1],key='v91_esg_select')
            company,period,url,basis,vals=rows[i]
            st.plotly_chart(donut(['Scope 1','Scope 2'],vals,'tCO₂e'),use_container_width=True,key='v91_esg')
            st.caption('Illustrative composition; reporting boundaries and Scope 2 accounting method require confirmation. Excludes Scope 3.')
            st.caption(basis); st.markdown('[Evidence]('+url+')')
        else: st.info('No matching, conflict-free Scope 1 and Scope 2 observations.')
    with b:
        st.markdown('**ANDA portfolio composition**')
        rows=[r for r in matched_components(obs,['anda_filings','anda_approvals'],'count') if r[4][0]>0 and r[4][1]<=r[4][0] and all(v.is_integer() for v in r[4])]
        if rows:
            i=st.selectbox('Regulatory company and period',range(len(rows)),format_func=lambda i: rows[i][0]+' · '+rows[i][1],key='v91_anda_select')
            company,period,url,basis,vals=rows[i]
            filings,approvals=vals
            st.plotly_chart(donut(['Reported approvals','Filings minus approvals'],[approvals,filings-approvals],'filings'),use_container_width=True,key='v91_anda')
            st.caption('Arithmetic difference only; not a pending count or approval probability. Verify portfolio definitions.')
            st.caption(basis); st.markdown('[Evidence]('+url+')')
        else: st.info('No matching ANDA counts with approvals at or below filings.')

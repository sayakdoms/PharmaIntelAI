import pandas as pd
import numpy as np

KEY=['company','metric','period','unit']

def conflicts(df):
    if df.empty: return df.copy()
    return df[df.groupby(KEY,dropna=False).value.transform('nunique')>1].sort_values(KEY+['value'])

def comparable(df):
    # Suppress competing values even if they have different stated bases.
    if df.empty: return df.copy()
    return df[df.groupby(KEY,dropna=False).value.transform('nunique')==1].drop_duplicates(KEY+['basis'])

def historical(df, metric='revenue'):
    d=df[(df.metric==metric)&df.period.str.fullmatch(r'FY\d{4}',na=False)].copy()
    # A coherent series must use one URL, basis and unit; never splice providers.
    d=d[d.groupby(KEY+['url','basis']).value.transform('nunique')==1].drop_duplicates(KEY+['url','basis'])
    d['year']=d.period.str[2:].astype(int)
    return d.sort_values('year')

def trend_stats(d):
    out=[]
    for (company,url,basis,unit),g in d.groupby(['company','url','basis','unit']):
        g=g.sort_values('year'); y=g.value.to_numpy(); years=g.year.to_numpy()
        if len(y)<2: continue
        cagr=100*((y[-1]/y[0])**(1/(years[-1]-years[0]))-1) if y[0]>0 and y[-1]>0 else np.nan
        out.append(dict(company=company,url=url,basis=basis,unit=unit,start=int(years[0]),end=int(years[-1]),n=len(y),CAGR_pct=cagr,mean=y.mean(),sample_sd=y.std(ddof=1),CV_pct=100*y.std(ddof=1)/abs(y.mean()) if y.mean()!=0 else np.nan))
    return pd.DataFrame(out)

def pairs(df,x,y,period,xb,yb):
    d=comparable(df[df.period==period]); a=d[(d.metric==x)&(d.basis==xb)]; b=d[(d.metric==y)&(d.basis==yb)]
    return a.merge(b,on=['company','period','url'],suffixes=('_x','_y'))

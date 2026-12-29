"""Run from any directory. All reporting tables are regenerated locally."""
import os
from pathlib import Path
import duckdb
import pandas as pd
root=Path(__file__).resolve().parent
os.chdir(root)
db=duckdb.connect()
db.execute(Path('sql/pulse.sql').read_text())
def query(sql):
    return db.sql(sql).df()
assert query('select count(*) from readings').iat[0,0]==414270
assert not query('select id,stamp,device,metric from readings group by all having count(*)>1').shape[0]
assert not len(query('select * from benchmark where selected<>10 or hits>evaluated or hits>available_poor'))
assert query("select count(outcome) from review where ending='2026-12-19'").iat[0,0]==0
tables={
 'trends':"select ending,device,count(*) as pages,sum(passing)::int as passed,sum(poor)::int as severe,count(*) filter(lcp>2500) as loading,count(*) filter(inp>200) as response,count(*) filter(cls>0.1) as layout from panel group by all order by 1,2",
 'benchmark':'select * from benchmark order by 1,2,3',
 'queue':"select device,rule,position,site,driver,lcp,inp,cls,round(previous,3) as previous,round(severity,3) as severity,round(score,3) as score from review where ending='2026-12-19' and position<=10 order by 1,2,3",
 'diagnostics':'select * from diagnostics order by ending,device,id',
 'reach':"select device,rule,count(distinct id) as distinct_sites,sum(case when poor=0 and outcome=1 then 1 else 0 end) as new_hits,(select count(*) from review r where r.device=v.device and r.rule=v.rule and poor=0 and outcome=1) as new_total from review v where position<=10 and ending<'2026-12-19' group by all order by 1,2",
 'audit':'select scope,metric,count(*) as readings,count(distinct id) as sites,min(stamp) as first_stamp,max(stamp) as last_stamp from readings group by all order by 1,2',
 'history':'select * from panel order by ending,device,id',
 'decisions':'select ending,device,rule,position,id,score,poor,outcome from review order by 1,2,3,4'}
out={}
for name,sql in tables.items():
    df=query(sql)
    for col in df.select_dtypes(include='datetime'):
        df[col]=df[col].dt.strftime('%Y-%m-%d')
    df.to_csv('output/'+name+'.csv',index=False)
    out[name]=df
if __name__=='__main__':
    print(out['benchmark'].groupby(['device','rule'])[['evaluated','hits','available_poor','observed']].sum())
    print(out['diagnostics'].groupby(['ending','device','result']).size().unstack(fill_value=0))
    print(out['trends'].tail(2).to_string(index=False))
    import build
    build.publish(out)

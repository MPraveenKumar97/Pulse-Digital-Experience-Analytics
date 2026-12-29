"""Independent checks on the published tables, including ranks and labels."""
from pathlib import Path
import pandas as pd
import gzip,json,base64,re
root=Path(__file__).resolve().parent
def read(name):
    return pd.read_csv(root/'output'/(name+'.csv'))
history=read('history')
d=read('decisions')
r=read('reach')
assert len(history)==2672 and len(d)==11120
assert (history.poor==((history.lcp>4000)|(history.inp>500)|(history.cls>.25))).all()
assert (history.passing==((history.lcp<=2500)&(history.inp<=200)&(history.cls<=.1))).all()
assert d.groupby(['device','rule','ending']).position.apply(lambda s: sorted(s)==list(range(1,len(s)+1))).all()
labels=history.set_index(['device','ending','id']).poor.to_dict()
for x in d.itertuples():
    nxt=(pd.Timestamp(x.ending)+pd.Timedelta(days=28)).strftime('%Y-%m-%d')
    y=labels.get((x.device,nxt,x.id))
    assert (pd.isna(x.outcome) and y is None) or x.outcome==y
s=d[(d.device=='mobile')&(d.position<=10)&d.outcome.notna()]
assert s.groupby('rule').outcome.sum().to_dict()==dict(Severity=79,Persistent=74,Slowest=51,Deterioration=37,Mixed=62)
v=s[s.rule=='Severity']
assert len(v)==90 and v.id.nunique()==18 and v[v.poor==0].outcome.sum()==1
assert d[(d.device=='mobile')&(d.rule=='Severity')&(d.poor==0)].outcome.sum()==17
lab=read('diagnostics')
assert lab.runs.min()>=7
assert ((lab.ending=='2026-12-19')&(lab.device=='mobile')&(lab.result=='Lab only')).sum()==84
for t in json.loads((root/'powerbi/Pulse.SemanticModel/model.bim').read_text())['model']['tables']:
    chunks=re.findall('"([^"]+)"',t['partitions'][0]['source']['expression'][1])
    assert gzip.decompress(base64.b64decode(''.join(chunks)))==(root/'output'/(t['name']+'.csv')).read_bytes()
print('PASS | panel, ranks, future labels, mobile benchmarks, paired lab checks and Power BI input tables')

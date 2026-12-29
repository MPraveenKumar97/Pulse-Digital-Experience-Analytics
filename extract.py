"""Rebuild the measurement table from a pinned public archive. Run only for a fresh extraction."""
import json,io,zipfile,sys
from pathlib import Path
import pandas as pd
import requests
ROOT=Path(__file__).resolve().parent
REV='76cf3aaa61e65c774ed522f68d977ac92418f213'
URL='https://codeload.github.com/ibrouos/uni-website-rankings/zip/'+REV
def read():
    if len(sys.argv)>1:
        path=Path(sys.argv[1])
    else:
        response=requests.get(URL,timeout=180)
        response.raise_for_status()
        archive=zipfile.ZipFile(io.BytesIO(response.content))
        path=zipfile.Path(archive,'uni-website-rankings-'+REV+'/results/')
    names={i['slug']:i['name'] for i in json.loads((path/'index.json').read_bytes())}
    metrics=['first_contentful_paint','largest_contentful_paint','total_blocking_time','cumulative_layout_shift','speed_index','interactive']
    for file in sorted(path.iterdir(),key=lambda x:x.name):
        if not file.name.endswith('.jsonl'):continue
        key=file.name[:-6]
        for line in file.read_bytes().splitlines():
            row=json.loads(line)
            mode='corrected' if row.get('form_factor')==row['device'] else 'legacy'
            for m,col in zip(['FCP','LCP','TBT','CLS','SI','TTI'],metrics):
                yield key,names[key],row['timestamp'],row['device'],mode,m,row['metrics'][col]
    for file in sorted((path/'crux').iterdir(),key=lambda x:x.name):
        if not file.name.endswith('.json'):continue
        key=file.name[:-5]
        for device,series in json.loads(file.read_bytes()).items():
            for date,*values in series['rows']:
                for m,value in zip(['LCP','INP','CLS','FCP','TTFB'],values):
                    if value is not None:
                        yield key,names[key],date,device,series['scope'],m,value
if __name__=='__main__':
    df=pd.DataFrame(read(),columns='id site stamp device scope metric reading'.split())
    assert len(df)==414270
    (ROOT/'data').mkdir(parents=True, exist_ok=True)
    df.to_parquet(ROOT/'data/measurements.parquet',compression='zstd',index=False)

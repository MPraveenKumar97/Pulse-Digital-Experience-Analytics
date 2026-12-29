"""Create portable PBIP report and embedded import tables from output CSVs."""
import json,base64,gzip,textwrap,hashlib
from pathlib import Path
import pandas as pd
root=Path('powerbi')
report=root/'Pulse.Report'
model=root/'Pulse.SemanticModel'
def write(file,obj):
    file.parent.mkdir(parents=True,exist_ok=True)
    file.write_text(json.dumps(obj,indent=2),encoding='utf8')
def meta(file,kind,**kw):
    write(file,{'$schema':'https://developer.microsoft.com/json-schemas/fabric/'+kind+'/schema.json',**kw})
def definition(file,kind,**kw):
    meta(report/'definition'/file,'item/report/definition/'+kind,**kw)
def uid(v):return hashlib.sha1(v.encode()).hexdigest()[:20]
def lit(v):return {'expr':{'Literal':{'Value':v}}}
meta(root/'Pulse.pbip','pbip/pbipProperties/1.0.0',version='1.0',artifacts=[{'report':{'path':'Pulse.Report'}}],settings={'enableAutoRecovery':True})
meta(report/'definition.pbir','item/report/definitionProperties/2.0.0',version='4.0',datasetReference={'byPath':{'path':'../Pulse.SemanticModel'}})
meta(model/'definition.pbism','item/semanticModel/definitionProperties/1.0.0',version='1.0',settings={})
definition('version.json','versionMetadata/1.0.0',version='2.0.0')
definition('report.json','report/2.1.0',themeCollection={})
metrics={
'benchmark':{'Hit rate':'DIVIDE(SUM(benchmark[hits]), SUM(benchmark[evaluated]))','Coverage':'DIVIDE(SUM(benchmark[hits]), SUM(benchmark[available_poor]))','Correct picks':'SUM(benchmark[hits])'},
'trends':{'Pass rate':'DIVIDE(SUM(trends[passed]), SUM(trends[pages]))','Poor rate':'DIVIDE(SUM(trends[severe]), SUM(trends[pages]))','Loading misses':'SUM(trends[loading])','Response misses':'SUM(trends[response])','Layout misses':'SUM(trends[layout])'},
'queue':{},'diagnostics':{'Matched pairs':'COUNTROWS(diagnostics)'}}
tables=[]
for table,dax in metrics.items():
    file=Path('output')/(table+'.csv')
    df=pd.read_csv(file)
    cols=[];types=[]
    for col,d in df.dtypes.items():
        typ,m={'i':('int64','Int64.Type'),'f':('double','type number'),'O':('string','type text')}[d.kind]
        cols.append(dict(name=col,dataType=typ,sourceColumn=col,summarizeBy='none'))
        types.append('{"'+col+'", '+m+'}')
    raw=base64.b64encode(gzip.compress(file.read_bytes(),mtime=0)).decode()
    lines=['let','    Encoded = Text.Combine({'+','.join(json.dumps(x) for x in textwrap.wrap(raw,10000))+'}),',
        '    Bytes = Binary.Decompress(Binary.FromText(Encoded, BinaryEncoding.Base64), Compression.GZip),',
        '    Csv = Csv.Document(Bytes, [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
        '    Headers = Table.PromoteHeaders(Csv, [PromoteAllScalars=true]),',
        '    Typed = Table.TransformColumnTypes(Headers, {'+', '.join(types)+'}, "en-US")','in','    Typed']
    measures=[dict(name=k,expression=v,formatString='0.0%' if 'DIVIDE' in v else '#,0') for k,v in dax.items()]
    tables.append(dict(name=table,columns=cols,measures=measures,partitions=[dict(name=table,mode='import',source=dict(type='m',expression=lines))]))
write(model/'model.bim',dict(name='Pulse',compatibilityLevel=1600,model=dict(culture='en-US',defaultPowerBIDataSourceVersion='powerBI_V3',sourceQueryCulture='en-US',tables=tables)))
pages=[]
def page(t,title):
    global table,folder,ix
    table=t;ix=0
    name=uid(title);pages.append(name);folder=Path('pages')/name
    definition(folder/'page.json','page/2.0.0',name=name,displayName=title,width=1280,height=720,displayOption='FitToPage')
def projection(k):
    typ='Measure' if k in metrics[table] else 'Column'
    return dict(field={typ:dict(Expression={'SourceRef':{'Entity':table}},Property=k)},queryRef=table+'.'+k,nativeQueryRef=k)
def add(kind,title,x,y,w,h,**roles):
    global ix
    ix+=1
    name=uid(table+str(ix))
    state={role:{'projections':[projection(k) for k in keys]} for role,keys in roles.items()}
    query=dict(queryState=state)
    if 'Category' in roles:
        query['sortDefinition']={'sort':[dict(field=projection(roles['Category'][0])['field'],direction='Ascending')]}
    obj={'title':[dict(properties=dict(show=lit('true'),text=lit("'"+title+"'"),fontSize=lit('14D')))]}
    definition(folder/'visuals'/name/'visual.json','visualContainer/2.1.0',name=name,position=dict(x=x,y=y,z=ix*1000,width=w,height=h,tabOrder=ix*1000),visual=dict(visualType=kind,query=query,visualContainerObjects=obj))
def slicer(col,x,width):
    add('slicer',col.title(),x,15,width,135,Values=[col])
page('benchmark','01   Triage replay')
slicer('device',20,240);slicer('rule',280,400)
add('card','Hit rate across selected picks',700,15,545,130,Values=['Hit rate'])
add('clusteredColumnChart','Which rule finds poor outcomes?',20,170,600,510,Category=['rule'],Y=['Hit rate','Coverage'])
add('lineChart','Hit rate by review date',650,170,590,510,Category=['ending'],Y=['Hit rate'],Series=['rule'])
page('trends','02   Experience')
slicer('device',20,260)
add('lineChart','Share of pages by period',20,170,605,515,Category=['ending'],Y=['Pass rate','Poor rate'])
add('clusteredColumnChart','Pages outside good by metric',650,170,600,515,Category=['ending'],Y=['Loading misses','Response misses','Layout misses'])
page('queue','03   Review list')
slicer('device',20,285);slicer('rule',335,480)
add('tableEx','19 December 2026   /   Choose one rule and device, then sort by position',20,160,1230,530,Values='position device rule site driver lcp inp cls severity'.split())
page('diagnostics','04   Lab and field')
slicer('device',20,280);slicer('ending',310,330)
add('clusteredColumnChart','LCP over four seconds by test type',20,180,580,480,Category=['result'],Y=['Matched pairs'])
add('tableEx','Paired measurements in milliseconds',620,180,640,480,Values='site device ending runs lab_lcp lcp'.split())
definition('pages/pages.json','pagesMetadata/1.0.0',pageOrder=pages,activePageName=pages[0])

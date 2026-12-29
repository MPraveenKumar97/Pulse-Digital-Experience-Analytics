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
metrics={
'benchmark':{'Hit rate':'DIVIDE(SUM(benchmark[hits]), SUM(benchmark[evaluated]))','Coverage':'DIVIDE(SUM(benchmark[hits]), SUM(benchmark[available_poor]))','Correct picks':'SUM(benchmark[hits])'},
'trends':{'Pass rate':'DIVIDE(SUM(trends[passed]), SUM(trends[pages]))','Poor rate':'DIVIDE(SUM(trends[severe]), SUM(trends[pages]))','Loading misses':'SUM(trends[loading])','Response misses':'SUM(trends[response])','Layout misses':'SUM(trends[layout])'},
'queue':{},'diagnostics':{'Matched pairs':'COUNTROWS(diagnostics)'}}
# Accent palette is stored with the report, so it travels with the PBIP.
ink='#103638'
navy='#092F32'
teal='#00796F'
lime='#C7F47E'
muted='#466562'
white='#FFFFFF'
surface='#EFF5F2'
edge='#D3E4DE'
palette=[teal,'#4667AF','#C35638','#9064A4','#B47A13','#344F58']
theme=dict(name='Pulse',dataColors=palette,background=white,foreground=ink,tableAccent=teal,
           good=teal,neutral='#A16700',bad='#B33E29')
write(report/'StaticResources/RegisteredResources/Pulse.json',theme)
definition('report.json','report/2.1.0',
    themeCollection={'customTheme':dict(name='Pulse.json',reportVersionAtImport='5.55',type='RegisteredResources')},
    resourcePackages=[dict(name='RegisteredResources',type='RegisteredResources',
                           items=[dict(name='Pulse.json',path='Pulse.json',type='CustomTheme')])])
metrics['benchmark'].update({
 'Reviewed picks':'SUM(benchmark[evaluated])',
 'Missed outcomes':'SUM(benchmark[available_poor]) - SUM(benchmark[hits])'})
# The trend charts span the full year. Their cards always summarise the newest snapshot.
for name,col in [('Pages tested','pages'),('Meeting all targets','passed'),('Poor experience','severe'),('Slow responses','response')]:
    metrics['trends'][name]=f'VAR LastDateKey = MAXX(ALL(trends[ending]), trends[ending]) RETURN CALCULATE(SUM(trends[{col}]), trends[ending] = LastDateKey)'
metrics['queue'].update({'Review slots':'COUNTROWS(\'queue\')',
 'Distinct pages':"DISTINCTCOUNT('queue'[site])",
 'Poor selections':"COUNTROWS(FILTER('queue', 'queue'[lcp]>4000 || 'queue'[inp]>500 || 'queue'[cls]>0.25)) + 0",
 'Worse than prior':"COUNTROWS(FILTER('queue', 'queue'[severity] > 'queue'[previous])) + 0",
 'Highest severity':"MAX('queue'[severity])",
 'Severity colour':"""SWITCH(TRUE(), MAX('queue'[severity]) > 1, "#FAD9CD", MAX('queue'[severity]) >= 0.85, "#FFF0C8", "#D9F3E6")"""})
metrics['diagnostics'].update({'Lab above 4s':'COUNTROWS(FILTER(diagnostics, diagnostics[lab_lcp] > 4000)) + 0',
 'Field above 4s':'COUNTROWS(FILTER(diagnostics, diagnostics[lcp] > 4000)) + 0',
 'Lab alone':'COUNTROWS(FILTER(diagnostics, diagnostics[result] = "Lab only")) + 0',
 'Lab colour':'IF(MAX(diagnostics[lab_lcp]) > 4000, "#FAD9CD", "#D9F3E6")',
 'Field colour':'IF(MAX(diagnostics[lcp]) > 4000, "#FAD9CD", "#D9F3E6")'})
def fmt(key,expression):
    if key.endswith('colour'):return {}
    return dict(formatString='0.0%' if 'DIVIDE' in expression else '0.000' if key=='Highest severity' else '#,0')
tables=[]
for table,dax in metrics.items():
    file=Path('output')/(table+'.csv')
    df=pd.read_csv(file)
    cols=[];types=[]
    for col,d in df.dtypes.items():
        typ,m={'i':('int64','Int64.Type'),'f':('double','type number'),'O':('string','type text')}[d.kind]
        cols.append(dict(name=col,dataType=typ,sourceColumn=col,summarizeBy='none'))
        if col in ['lcp','lab_lcp','inp','runs','position']:cols[-1]['formatString']='#,0'
        if col in ['cls','severity','previous']:cols[-1]['formatString']='0.000'
        types.append('{"'+col+'", '+m+'}')
    raw=base64.b64encode(gzip.compress(file.read_bytes(),mtime=0)).decode()
    lines=['let','    Encoded = Text.Combine({'+','.join(json.dumps(x) for x in textwrap.wrap(raw,10000))+'}),',
        '    Bytes = Binary.Decompress(Binary.FromText(Encoded, BinaryEncoding.Base64), Compression.GZip),',
        '    Csv = Csv.Document(Bytes, [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
        '    Headers = Table.PromoteHeaders(Csv, [PromoteAllScalars=true]),',
        '    Typed = Table.TransformColumnTypes(Headers, {'+', '.join(types)+'}, "en-US")','in','    Typed']
    measures=[dict(name=k,expression=v,**fmt(k,v)) for k,v in dax.items()]
    tables.append(dict(name=table,columns=cols,measures=measures,partitions=[dict(name=table,mode='import',source=dict(type='m',expression=lines))]))
write(model/'model.bim',dict(name='Pulse',compatibilityLevel=1600,model=dict(culture='en-US',defaultPowerBIDataSourceVersion='powerBI_V3',sourceQueryCulture='en-US',tables=tables)))
pages=[]
# Native PBIR formatting primitives.
def val(v):
    if isinstance(v,bool):return lit(str(v).lower())
    if isinstance(v,(float,int)):return lit(str(v)+'D')
    return lit("'"+v.replace("'","''")+"'")
def color(c):return {'solid':{'color':val(c)}}
def props(**obj):
    return [{'properties':{k:(v if isinstance(v,dict) else val(v)) for k,v in obj.items()}}]
def container(bg=white,title='',flat=False):
    d=dict(background=props(show=True,color=color(bg),transparency=0),
           border=props(show=not flat,color=color(edge),radius=9,width=1),
           padding=props(left=11,right=11,top=6,bottom=6))
    if title:d['title']=props(show=True,text=title,fontColor=color(ink),fontSize=14,bold=True,fontFamily='Segoe UI')
    return d
def put(i,kind,box,obj,co,q=None):
    x,y,w,h=box
    name=uid(table+str(i))
    visual=dict(visualType=kind,objects=obj,visualContainerObjects=co)
    if q:visual['query']=q
    definition(folder/'visuals'/name/'visual.json','visualContainer/2.1.0',name=name,
     position=dict(x=x,y=y,z=i*100,width=w,height=h,tabOrder=i*100),visual=visual)
def textblock(i,box,lines,bg):
    paragraphs=[]
    for line in lines:
        runs=[dict(value=t,textStyle=dict(fontFamily='Segoe UI',fontSize=str(size)+'pt',color=c,fontWeight=weight)) for t,size,c,weight in line]
        paragraphs.append(dict(textRuns=runs))
    put(i,'textbox',box,dict(general=[dict(properties=dict(paragraphs=paragraphs))]),container(bg,flat=True))
def page(t,old,heading,subtitle,hint):
    global table,folder
    table=t
    name=uid(old);pages.append(name);folder=Path('pages')/name
    definition(folder/'page.json','page/2.0.0',name=name,displayName=old,width=1440,height=810,displayOption='FitToPage',
               objects={'background':props(color=color(surface),transparency=0)})
    textblock(30,(24,18,790,90),[[('PULSE   /   0'+str(len(pages))+'     ',18,lime,'bold'),(heading,18,white,'bold')],
        [(subtitle,11,'#DBEFE9','normal')]],navy)
    textblock(31,(24,749,1392,46),[[('READING THE DATA     ',10,teal,'bold'),(hint,11,ink,'normal')]],'#DEEEE7')
labels={'site':'University','position':'Rank','device':'Device','rule':'Review rule','ending':'Period end','driver':'Key metric',
        'lcp':'Field LCP (ms)','lab_lcp':'Lab LCP (ms)','inp':'INP (ms)','cls':'CLS','severity':'Severity','previous':'Prior score',
        'runs':'Runs','result':'Comparison','Loading misses':'Loading','Response misses':'Response','Layout misses':'Layout'}
def field(k):
    return {('Measure' if k in metrics[table] else 'Column'):dict(Expression={'SourceRef':{'Entity':table}},Property=k)}
def proj(k):
    return dict(field=field(k),queryRef=table+'.'+k,nativeQueryRef=k,displayName=labels.get(k,k))
def query(sort=None,desc=False,**roles):
    q=dict(queryState={r:{'projections':[proj(k) for k in keys]} for r,keys in roles.items()})
    if sort:q['sortDefinition']={'sort':[dict(field=field(sort),direction='Descending' if desc else 'Ascending')]}
    return q
def slicer(i,k,x,w,default=None,strict=False):
    ob=dict(data=props(mode='Dropdown'),items=props(fontColor=color(ink),textSize=12),
            header=props(show=True,text=labels[k],fontColor=color(teal),bold=True,textSize=11),
            selection=props(strictSingleSelect=strict,singleSelect=True,selectAllCheckboxEnabled=False))
    if default:
        col={'Column':{'Expression':{'SourceRef':{'Source':'s'}},'Property':k}}
        condition={'In':{'Expressions':[col],'Values':[[val(default)['expr']]]}}
        flt={'Version':2,'From':[{'Name':'s','Entity':table,'Type':0}],'Where':[{'Condition':condition}]}
        ob['general']=props(filter={'filter':flt})
    put(i,'slicer',(x,18,w,90),ob,container(),query(Values=[k]))
def filters(second=None,default=None):
    slicer(1,'device',830,260 if second else 586,'mobile',True)
    if second:slicer(2,second,1106,310,default,default is not None)
def cards(keys):
    for n,(key,label) in enumerate(keys):
        bg=navy if n==0 else white
        co=container(bg,flat=n==0)
        co['title']=props(show=True,text=label,fontColor=color('#E3F3E9' if not n else muted),fontSize=12,bold=True,alignment='center')
        ob=dict(categoryLabels=props(show=False),labels=props(fontSize=28,bold=True,labelDisplayUnits=1,color=color(lime if not n else ink)))
        put(3 if table=='benchmark' and n==0 else 10+n,'card',(24+n*352,124,336,119),ob,co,query(Values=[key]))
def chart(i,kind,title,x,w,cat,ys,series=None):
    style=dict(categoryAxis=props(labelColor=color(muted),fontSize=10,showAxisTitle=False),
               valueAxis=props(labelColor=color(muted),fontSize=10,gridlineColor=color(edge),showAxisTitle=False),
               legend=props(show=len(ys)>1 or bool(series),position='Top',showTitle=False,labelColor=color(ink),fontSize=11))
    if not series:
        style['dataPoint']=[dict(selector={'metadata':table+'.'+y},properties={'fill':color(palette[idx])}) for idx,y in enumerate(ys)]
    if kind=='clusteredColumnChart':
        style['labels']=props(show=True,fontSize=10,labelDisplayUnits=1,color=color(ink),position='OutsideEnd')
    if kind=='lineChart':style['lineStyles']=props(strokeWidth=3,showMarker=True,markerSize=5)
    q=query(cat,Category=[cat],Y=ys,**({'Series':[series]} if series else {}))
    put(i,kind,(x,259,w,474),style,container(title=title),q)
def grid(i,title,x,w,cols,widths,conditional,sort):
    ob=dict(columnHeaders=props(fontSize=11,bold=True,fontColor=color(white),backColor=color(navy),autoSizeColumnWidth=False,wordWrap=True),
        values=props(fontSize=11,fontColorPrimary=color(ink),fontColorSecondary=color(ink),backColorPrimary=color(white),backColorSecondary=color('#F0F6F4'),wordWrap=False),
        grid=props(gridHorizontal=True,gridVertical=False,gridHorizontalColor=color(edge),rowPadding=7),
        columnWidth=[dict(selector=dict(metadata=table+'.'+k),properties=dict(value=val(size))) for k,size in zip(cols,widths)])
    for k,m in conditional.items():
        ob['values'].append(dict(selector={'metadata':table+'.'+k,'data':[{'dataViewWildcard':{'matchingOption':1}}]},
            properties={'backColor':{'solid':{'color':{'expr':field(m)}}}}))
    put(i,'tableEx',(x,259,w,474),ob,container(title=title),query(sort,Values=cols))
page('benchmark','01   Triage replay','Review strategy','UK university homepages   /   Nine rounds of ten picks per rule   /   2026',
     'Hit rate counts successful picks. Coverage counts the share of poor outcomes found. Selecting all rules counts repeat picks.')
filters('rule')
cards([('Hit rate','Hit rate'),('Coverage','Coverage'),('Correct picks','Correct picks'),('Reviewed picks','Evaluated picks')])
chart(4,'clusteredColumnChart','Which review rule finds poor outcomes?',24,646,'rule',['Hit rate','Coverage'])
chart(5,'lineChart','Hit rate by selection date',686,730,'ending',['Hit rate'],'rule')
page('trends','02   Experience','Visitor experience','Cards show 19 December 2026   /   Charts cover twelve 28-day periods',
     'A page passes if all three metrics are good. Pages can miss several targets, so the three bars can overlap.')
filters()
cards([('Meeting all targets','Passing all three targets'),('Pages tested','Pages assessed'),('Poor experience','At least one poor metric'),('Slow responses','Response over 200 ms')])
chart(2,'lineChart','Share of pages passing or rated poor',24,633,'ending',['Pass rate','Poor rate'])
chart(3,'clusteredColumnChart','Pages outside the good range',673,743,'ending',['Loading misses','Response misses','Layout misses'])
page('queue','03   Review list','Review priorities','19 December 2026   /   Ten pages per device and rule   /   Rank 1 is first',
     'Severity above 1 signals a poor metric. LCP measures loading, INP measures response and CLS measures layout shift.')
filters('rule','Severity')
cards([('Highest severity','Highest severity'),('Review slots','Review slots'),('Poor selections','Above poor threshold'),('Worse than prior','Higher score than last period')])
grid(3,'Which pages should the team check first?',24,1392,'position site driver lcp inp cls previous severity'.split(),
 [70,435,135,153,128,100,135,135],{'severity':'Severity colour'},'position')
page('diagnostics','04   Lab and field','Lab vs real visits','Largest Contentful Paint   /   At least seven corrected lab runs per page',
     'Highlighted times exceed 4,000 ms. Lab values are medians. Field values are the 75th percentile of real visits.')
filters('ending','2026-12-19')
cards([('Matched pairs','Matched observations'),('Lab above 4s','Lab over 4 seconds'),('Field above 4s','Field over 4 seconds'),('Lab alone','Only the lab exceeded 4s')])
chart(3,'clusteredColumnChart','Where do the two tests agree?',24,510,'result',['Matched pairs'])
grid(4,'Loading times by university',550,866,['site','runs','lab_lcp','lcp'],[414,70,155,155],{'lab_lcp':'Lab colour','lcp':'Field colour'},'site')
definition('pages/pages.json','pagesMetadata/1.0.0',pageOrder=pages,activePageName=pages[0])

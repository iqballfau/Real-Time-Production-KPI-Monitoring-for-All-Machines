"""Generates the Power BI project (PBIP) in this folder. All data is simulated."""
import json, pathlib, uuid
R=pathlib.Path(__file__).resolve().parent
def w(p,s): p=R/p; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(s if isinstance(s,str) else json.dumps(s,indent=2),encoding='utf-8',newline='\n')
S='https://developer.microsoft.com/json-schemas/fabric/item/report/definition/'
w('MAC_Demo.pbip',{"version":"1.0","artifacts":[{"report":{"path":"MAC_Demo.Report"}}],"settings":{"enableAutoRecovery":True}})
w('MAC_Demo.SemanticModel/definition.pbism',{"version":"4.2","settings":{}})
D='MAC_Demo.SemanticModel/definition/'
w(D+'database.tmdl','database\n\tcompatibilityLevel: 1600\n')
tabs=['Machine','Product','ProductionHourly','DowntimeEvent','LatestStatus','Date']
w(D+'model.tmdl','model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: en-US\n\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\nannotation __PBI_TimeIntelligenceEnabled = 0\n\n'+''.join(f'ref table {t}\n' for t in tabs))
def table(name,cols,m,measures=()):
    o=f'table {name}\n\n'
    for n,e,f in measures: o+=f"\tmeasure '{n}' = {e}\n\t\tformatString: {f}\n\n"
    for c,t,*x in cols:
        o+=f'\tcolumn {c}\n\t\tdataType: {t}\n'+(f'\t\tformatString: {x[0]}\n' if x and x[0] else '')+f'\t\tsummarizeBy: none\n\t\tsourceColumn: {c}\n'+(f'\t\tsortByColumn: {x[1]}\n' if len(x)>1 else '')+'\n'
    o+=f'\tpartition {name} = m\n\t\tmode: import\n\t\tsource =\n'+''.join('\t\t\t\t'+l+'\n' for l in m.split('\n'))+'\n'
    w(D+f'tables/{name}.tmdl',o)
CONN='driver={ODBC Driver 18 for SQL Server};server=.\\SQLEXPRESS;database=MAC_Demo;encrypt=yes;trustservercertificate=yes'
src=lambda i:f'let\n    Source = Odbc.DataSource("{CONN}", [HierarchicalNavigation=true]),\n    Data = Source{{[Name="MAC_Demo",Kind="Database"]}}[Data]{{[Name="dbo",Kind="Schema"]}}[Data]{{[Name="{i}",Kind="{"View" if i[:2]=="vw" else "Table"}"]}}[Data]'
date=lambda c:src('ProductionHourly' if c=='HourStart' else 'DowntimeEvent')+f',\n    WithDate = Table.AddColumn(Data, "Date", each DateTime.Date([{c}]), type date)\nin\n    WithDate'
table('Machine',[('MachineId','int64'),('MachineCode','string'),('Area','string'),('Protocol','string'),('IdealRatePerHour','int64')],src('Machine')+'\nin\n    Data')
table('Product',[('ProductId','int64'),('ProductType','string')],src('Product')+'\nin\n    Data')
table('ProductionHourly',[('MachineId','int64'),('HourStart','dateTime'),('Date','dateTime','yyyy-mm-dd'),('ProductId','int64'),('PlannedMin','double'),('DowntimeMin','double'),('TotalCount','int64'),('GoodCount','int64')],date('HourStart'),[
 ('Availability','DIVIDE(SUM(ProductionHourly[PlannedMin]) - SUM(ProductionHourly[DowntimeMin]), SUM(ProductionHourly[PlannedMin]))','0.0%'),
 ('Ideal Output','SUMX(ProductionHourly, (ProductionHourly[PlannedMin] - ProductionHourly[DowntimeMin]) / 60 * RELATED(Machine[IdealRatePerHour]))','#,0'),
 ('Performance','DIVIDE(SUM(ProductionHourly[TotalCount]), [Ideal Output])','0.0%'),
 ('Quality','DIVIDE(SUM(ProductionHourly[GoodCount]), SUM(ProductionHourly[TotalCount]))','0.0%'),
 ('OEE','[Availability] * [Performance] * [Quality]','0.0%'),
 ('Output per Hour','DIVIDE(SUM(ProductionHourly[TotalCount]), COUNTROWS(ProductionHourly))','#,0'),
 ('Downtime Hours','SUM(ProductionHourly[DowntimeMin]) / 60','#,0')])
table('DowntimeEvent',[('EventId','int64'),('MachineId','int64'),('StartAt','dateTime'),('Date','dateTime','yyyy-mm-dd'),('DurationMin','double'),('Reason','string')],date('StartAt'),[
 ('Stops','COUNTROWS(DowntimeEvent)','#,0'),('Average Stop (min)','AVERAGE(DowntimeEvent[DurationMin])','0.0'),('Stop Hours','SUM(DowntimeEvent[DurationMin]) / 60','#,0')])
table('LatestStatus',[('Machine','string'),('Area','string'),('Status','string'),('ProductType','string'),('ShiftOEE','double','0.0%'),('TotalCount','int64','#,0'),('ReadAt','dateTime')],src('vw_LatestStatus')+'\nin\n    Data')
table('Date',[('Date','dateTime','d mmm'),('WeekStart','dateTime','d mmm'),('Week','string',None,'WeekStart')],'''let
    Days = List.Dates(#date(2026, 11, 23), 28, #duration(1, 0, 0, 0)),
    Base = Table.FromList(Days, Splitter.SplitByNothing(), type table [Date = date]),
    WeekStart = Table.AddColumn(Base, "WeekStart", each Date.StartOfWeek([Date], Day.Monday), type date),
    Week = Table.AddColumn(WeekStart, "Week", each "Week of " & Date.ToText([WeekStart], [Format="d MMM", Culture="en-US"]), type text)
in
    Week''')
rel=''
for a,b in [('ProductionHourly.MachineId','Machine.MachineId'),('ProductionHourly.ProductId','Product.ProductId'),('ProductionHourly.Date','Date.Date'),('DowntimeEvent.MachineId','Machine.MachineId'),('DowntimeEvent.Date','Date.Date')]:
    rel+=f'relationship {uuid.uuid5(uuid.NAMESPACE_DNS,a+b)}\n\tfromColumn: {a}\n\ttoColumn: {b}\n\n'
w(D+'relationships.tmdl',rel)
# ---- report
P='MAC_Demo.Report/'
w(P+'definition.pbir',{"version":"4.0","datasetReference":{"byPath":{"path":"../MAC_Demo.SemanticModel"}}})
w(P+'definition/version.json',{"$schema":S+"versionMetadata/1.0.0/schema.json","version":"2.0.0"})
w(P+'definition/report.json',{"$schema":S+"report/1.0.0/schema.json","themeCollection":{},"layoutOptimization":"None"})
L=lambda v:{"expr":{"Literal":{"Value":v}}}
s=lambda v:L("'"+v+"'"); col=lambda h:{"solid":{"color":s(h)}}
NAVY,TEAL,MUT,BLUE='#0f2f4a','#0b7a86','#46627a','#257de0'
def F(ref):
    t,p=ref.split('.',1); k='Measure' if t[0]=='*' else 'Column'; t=t.lstrip('*')
    return {"field":{k:{"Expression":{"SourceRef":{"Entity":t}},"Property":p}},"queryRef":f"{t}.{p}","nativeQueryRef":p}
def proj(ref):
    r,_,n=ref.partition('|'); f=F(r)
    if n: f["displayName"]=n
    return f
def page(name,title,vis,first=False):
    w(P+f'definition/pages/{name}/page.json',{"$schema":S+"page/1.0.0/schema.json","name":name,"displayName":title,"displayOption":"FitToPage","height":1080,"width":1440,"objects":{"background":[{"properties":{"color":col('#eef5f9'),"transparency":L('0D')}}]}})
    for i,v in enumerate(vis):
        n=f'{name}v{i:02}'; x,y,ww,h=v.pop('box')
        w(P+f'definition/pages/{name}/visuals/{n}/visual.json',{"$schema":S+"visualContainer/1.0.0/schema.json","name":n,"position":{"x":x,"y":y,"z":i,"width":ww,"height":h,"tabOrder":i},"visual":v})
def text(box,runs,bg=None):
    return dict(box=box,visualType='textbox',objects={"general":[{"properties":{"paragraphs":[{"textRuns":[{"value":t,"textStyle":{"fontFamily":"Segoe UI","fontSize":f"{z}pt","color":c,**({"fontWeight":"bold"} if b else {})}}]} for t,z,c,b in runs]}}]},visualContainerObjects={"background":[{"properties":{"show":L('true' if bg else 'false'),**({"color":col(bg),"transparency":L('0D')} if bg else {})}}],"padding":[{"properties":{"left":L('24D'),"top":L('12D')}}]})
def cont(t): return {"background":[{"properties":{"show":L('true'),"color":col('#ffffff'),"transparency":L('0D')}}],"border":[{"properties":{"show":L('true'),"color":col('#d5e3ec'),"radius":L('8D')}}],"title":[{"properties":{"show":L('true' if t else 'false'),**({"text":s(t),"fontColor":col(NAVY),"fontSize":L('14D'),"bold":L('true')} if t else {})}}]}
def card(box,ref): return dict(box=box,visualType='card',query={"queryState":{"Values":{"projections":[proj(ref)]}}},objects={"labels":[{"properties":{"color":col(NAVY),"fontSize":L('28D'),"labelDisplayUnits":L('1D')}}],"categoryLabels":[{"properties":{"show":L('true'),"color":col(MUT),"fontSize":L('12D')}}]},visualContainerObjects=cont(None))
def chart(kind,box,title,cat,y,series=None,sort=None,labels=False,colors=None,vmin=None,cont_axis=False):
    q={"Category":{"projections":[{**proj(cat),"active":True}]},"Y":{"projections":[proj(y)]}}
    if series: q["Series"]={"projections":[proj(series)]}
    qd={"queryState":q}
    if sort: qd["sortDefinition"]={"sort":[{"field":F(sort[0])["field"],"direction":sort[1]}],"isDefaultSort":False}
    ax=lambda **k:[{"properties":{"show":L('true'),"showAxisTitle":L('false'),"labelColor":col(MUT),"fontSize":L('11D'),**k}}]
    ob={"categoryAxis":ax(**({} if cont_axis else {"axisType":s('Categorical')})),"valueAxis":ax(gridlineColor=col('#e3ebf1'),**({"start":L(vmin)} if vmin else {})),"labels":[{"properties":{"show":L('true' if labels else 'false'),"fontSize":L('10D'),"color":col(NAVY),"labelDisplayUnits":L('1D')}}],"legend":[{"properties":{"show":L('true' if series else 'false'),"position":s('Top'),"fontSize":L('11D'),"labelColor":col(MUT),"showTitle":L('false')}}]}
    if colors and series:
        e,p=series.split('.'); ob["dataPoint"]=[{"properties":{"fill":col(c)},"selector":{"data":[{"scopeId":{"Comparison":{"ComparisonKind":0,"Left":F(series)["field"],"Right":{"Literal":{"Value":f"'{v}'"}}}}}]}} for v,c in colors]
    else: ob["dataPoint"]=[{"properties":{"defaultColor":col(colors or BLUE)}}]
    if kind=='lineChart': ob["lineStyles"]=[{"properties":{"strokeWidth":L('2D')}}]
    return dict(box=box,visualType=kind,query=qd,objects=ob,visualContainerObjects=cont(title))
area=[('Forging',BLUE),('Heat treatment','#f47230')]
def tbl(kind,box,title,state,extra=None):
    ob={"grid":[{"properties":{"textSize":L('12D'),"rowPadding":L('4D'),"gridHorizontalColor":col('#e3ebf1')}}],"columnHeaders":[{"properties":{"fontColor":col('#ffffff'),"backColor":col(NAVY),"bold":L('true'),"fontSize":L('12D')}}],"values":[{"properties":{"fontColorPrimary":col(NAVY),"fontColorSecondary":col(NAVY),"backColorPrimary":col('#ffffff'),"backColorSecondary":col('#f6fafc')}}]+(extra or [])}
    if kind=='tableEx': ob["total"]=[{"properties":{"totals":L('false')}}]
    else: ob["subTotals"]=[{"properties":{"rowSubtotals":L('false'),"columnSubtotals":L('false')}}]
    return dict(box=box,visualType=kind,query={"queryState":{k:{"projections":[proj(r) for r in v]} for k,v in state.items()}},objects=ob,visualContainerObjects=cont(title))
def head(t,sub): return [text((0,0,1440,104),[(t,24,'#ffffff',True),(sub,12,'#bfe3e8',False)],NAVY)]
C=lambda i,n=6:(24+i*(1392+16)/n,120,(1392+16)/n-16,112)
O='*ProductionHourly.OEE'
page('overview','Production overview',head('Production KPI overview','22 machines, 4 weeks. Demo report with simulated data.')+[card(C(i),r) for i,r in enumerate(['*ProductionHourly.OEE','*ProductionHourly.Availability','*ProductionHourly.Performance','*ProductionHourly.Quality','*ProductionHourly.Output per Hour|Output per machine hour','*ProductionHourly.Downtime Hours|Downtime (hours)'])]+[
 chart('lineChart',(24,248,900,380),'OEE per day','Date.Date',O,'Machine.Area',('Date.Date','Ascending'),colors=area,cont_axis=True),
 chart('clusteredColumnChart',(24,644,900,412),'OEE by machine','Machine.MachineCode',O,None,(O,'Descending'),colors=BLUE),
 tbl('tableEx',(940,248,476,808),'Machine status, latest reading',{"Values":['LatestStatus.Machine','LatestStatus.Status','LatestStatus.ProductType|Product','LatestStatus.ShiftOEE|OEE','LatestStatus.TotalCount|Count']})])
grad={"properties":{"backColor":{"solid":{"color":{"expr":{"FillRule":{"Input":F(O)["field"],"FillRule":{"linearGradient2":{"min":{"color":{"Literal":{"Value":"'#ffffff'"}}},"max":{"color":{"Literal":{"Value":"'#7db4f0'"}}},"nullColoringStrategy":{"strategy":{"Literal":{"Value":"'asZero'"}}}}}}}}}}},"selector":{"data":[{"dataViewWildcard":{"matchingOption":1}}],"metadata":"ProductionHourly.OEE"}}
page('downtime','Weekly evaluation',head('Weekly production evaluation','Downtime causes and OEE per machine and week. Demo report with simulated data.')+[card(C(i,3),r) for i,r in enumerate(['*DowntimeEvent.Stop Hours|Downtime (hours)','*DowntimeEvent.Stops|Number of stops','*DowntimeEvent.Average Stop (min)|Average stop (min)'])]+[
 chart('clusteredBarChart',(24,248,688,380),'Downtime hours by reason','DowntimeEvent.Reason','*DowntimeEvent.Stop Hours',None,('*DowntimeEvent.Stop Hours','Descending'),True,BLUE),
 chart('clusteredColumnChart',(24,644,688,412),'Downtime hours by week','Date.Week','*DowntimeEvent.Stop Hours','Machine.Area',('Date.Week','Ascending'),True,area),
 tbl('pivotTable',(728,248,688,808),'OEE by machine and week',{"Rows":['Machine.MachineCode|Machine'],"Columns":['Date.Week'],"Values":[O]},[grad])])
w(P+'definition/pages/pages.json',{"$schema":S+"pagesMetadata/1.0.0/schema.json","pageOrder":['overview','downtime'],"activePageName":'overview'})

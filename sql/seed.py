"""Creates simulated history (4 full weeks) as sql/seed.sql and simulator/machines.json."""
import random, json, pathlib, datetime as dt
HERE=pathlib.Path(__file__).resolve().parent
random.seed(22)
M=[]
for i in range(1,14): M.append(dict(id=i,code=f'FG-{i:02}',area='Forging',protocol='OPC UA' if i<=8 else 'Modbus TCP',rate=random.choice([2400,2700,3000,3300])))
for i in range(1,10): M.append(dict(id=13+i,code=f'HT-{i:02}',area='Heat treatment',protocol='OPC UA' if i<=5 else 'Modbus TCP',rate=random.choice([900,1050,1200])))
json.dump(M,open(HERE.parent/'simulator'/'machines.json','w',newline='\n'),indent=1)
o=['SET NOCOUNT ON;','USE MAC_Demo;','GO']
def ins(t,cols,rows):
    for k in range(0,len(rows),900): o.append(f"INSERT dbo.{t} ({cols}) VALUES\n"+',\n'.join(rows[k:k+900])+';\nGO')
ins('Machine','MachineId,MachineCode,Area,Protocol,IdealRatePerHour',[f"({m['id']},'{m['code']}','{m['area']}','{m['protocol']}',{m['rate']})" for m in M])
ins('Product','ProductId,ProductType',[f"({p},'Type {c}')" for p,c in enumerate('ABCDEF',1)])
end=dt.datetime(2026,12,21); start=end-dt.timedelta(days=28)
H=[];E=[]
R=[('Tool change',30,14),('Setup',24,28),('Material wait',18,11),('Mechanical',16,34),('Electrical',8,26),('Quality check',10,8)]
for m in M:
    base=random.uniform(.86,.97); q=random.uniform(.975,.995); f=random.uniform(.7,1.5); prod=random.randint(1,6)
    down={}
    t=start
    while True:
        t+=dt.timedelta(minutes=random.expovariate(1/(520/f)))
        r=random.choices(R,[x[1] for x in R])[0]; d=round(min(180,max(3,random.gauss(r[2],r[2]*.45))),1)
        if t+dt.timedelta(minutes=d)>=end: break
        E.append(f"({m['id']},'{t:%Y-%m-%dT%H:%M:%S}',{d},'{r[0]}')")
        a=t; left=d
        while left>0:
            h=a.replace(minute=0,second=0,microsecond=0); room=(h+dt.timedelta(hours=1)-a).total_seconds()/60; u=min(left,room)
            down[h]=down.get(h,0)+u; left-=u; a=h+dt.timedelta(hours=1)
        t+=dt.timedelta(minutes=d)
    h=start
    while h<end:
        if h.hour%8==0 and random.random()<.3: prod=random.randint(1,6)
        dn=min(60,down.get(h,0)); perf=min(1,max(.6,random.gauss(base-(.03 if h.hour<6 else 0),.03)))
        tot=round((60-dn)/60*m['rate']*perf); good=round(tot*min(1,random.gauss(q,.004)))
        H.append(f"({m['id']},'{h:%Y-%m-%dT%H:%M:%S}',{prod},60,{dn:.2f},{tot},{good})"); h+=dt.timedelta(hours=1)
ins('ProductionHourly','MachineId,HourStart,ProductId,PlannedMin,DowntimeMin,TotalCount,GoodCount',H)
ins('DowntimeEvent','MachineId,StartAt,DurationMin,Reason',E)
open(HERE/'seed.sql','w',newline='\n').write('\n'.join(o)); print(len(H),len(E))

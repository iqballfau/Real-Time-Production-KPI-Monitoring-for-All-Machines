import json, pathlib
T='tab1'; N=[]
def n(id,type,name,x,y,wires=None,**k): N.append(dict(id=id,type=type,z=T,name=name,x=x,y=y,wires=wires or [],**k))
def fn(id,name,x,y,wires,code,outs=1): n(id,'function',name,x,y,wires,func=code,outputs=outs,timeout=0,noerr=0,initialize='',finalize='',libs=[])
N.append(dict(id=T,type='tab',label='MAC demo flow',disabled=False,info='Demo flow. Reads simulated machines.'))
N.append(dict(id='ep',type='OpcUa-Endpoint',name='Demo OPC UA server',endpoint='opc.tcp://127.0.0.1:4855',secpol='None',secmode='None',none=True,login=False,usercert=False))
N.append(dict(id='mb',type='modbus-client',name='Demo Modbus TCP',clienttype='tcp',bufferCommands=True,stateLogEnabled=False,queueLogEnabled=False,failureLogEnabled=True,tcpHost='127.0.0.1',tcpPort='5055',tcpType='DEFAULT',serialPort='COM1',serialType='RTU-BUFFERD',serialBaudrate='9600',serialDatabits='8',serialStopbits='1',serialParity='none',serialConnectionDelay='100',unit_id='1',commandDelay='1',clientTimeout='1000',reconnectOnTimeout=True,reconnectTimeout='2000',parallelUnitIdsAllowed=True))
def g(id,name,nodes,x,y,w,h,c): 
    N.append(dict(id=id,type='group',z=T,name=name,style=dict(label=True,stroke=c,fill=c,**{'fill-opacity':'0.08'},color='#0f2f4a'),nodes=nodes,x=x,y=y,w=w,h=h))
    for q in N:
        if q['id'] in nodes: q['g']=id
inj=dict(props=[dict(p='payload')],repeat='5',crontab='',once=True,onceDelay='3',topic='',payload='',payloadType='date')
n('i1','inject','Every 5 s',130,100,[['f1']],**inj)
fn('f1','Build read list',330,100,[['o1']],'''// One node ID per tag. Read access only.
const tags = global.get('tags');
const list = global.get('machines').filter(m => m.protocol === 'OPC UA');
msg.topic = 'readmultiple';
msg.payload = list.flatMap(m => tags.map(t => `ns=1;s=${m.code}.${t}`));
return msg;''')
n('o1','OpcUa-Client','OPC UA read',530,100,[[],[],['f2']],endpoint='ep',action='readmultiple',deadbandtype='a',deadbandvalue=1,time=10,timeUnit='s',certificate='n',localfile='',localkeyfile='',securitymode='None',securitypolicy='None',useTransport=False,maxChunkCount=1,maxMessageSize=8192,receiveBufferSize=8192,sendBufferSize=8192,setstatusandtime=False,keepsessionalive=False,applicationName='',applicationUri='')
fn('f2','Map node IDs to KPI model',760,100,[['l1']],'''// Group flat OPC UA values into one record per machine.
const byCode = {};
msg.topic.forEach((item, i) => {
    const [code, tag] = item.nodeId.toString().split('s=').pop().split('.');
    (byCode[code] ??= {})[tag] = Number(msg.payload[i].value.value);
});
return [global.get('machines').filter(m => byCode[m.code])
    .map(m => ({ machine: m, payload: byCode[m.code] }))];''')
n('i2','inject','Every 5 s',130,240,[['f3']],**inj)
fn('f3','Build FC3 requests',330,240,[['m1']],'''// Function code 3: read holding registers. No write codes are used.
const list = global.get('machines').filter(m => m.protocol === 'Modbus TCP');
return [list.map(m => ({
    machine: m,
    payload: { fc: 3, unitid: m.id, address: 0, quantity: 8 }
}))];''')
n('m1','modbus-flex-getter','Modbus TCP read',530,240,[['f4'],[]],showStatusActivities=True,showErrors=True,showWarnings=True,logIOActivities=False,server='mb',useIOFile=False,ioFile='',useIOForPayload=False,emptyMsgOnFail=False,keepMsgProperties=True,delayOnStart=False,enableDeformedMessages=False,startDelayTime='10')
fn('f4','Decode registers',760,240,[['l2']],'''// Counters are 32-bit: high word first.
const r = msg.payload;
msg.payload = {
    Status: r[0], ProductId: r[1],
    TotalCount: r[2] * 65536 + r[3],
    GoodCount:  r[4] * 65536 + r[5],
    PlannedMin: r[6], DowntimeMin: r[7]
};
return msg;''')
fn('v1','Validate reading',240,400,[['c1'],['d2']],'''const p = msg.payload;
const ok = Object.values(p).every(Number.isFinite)
    && p.GoodCount <= p.TotalCount && p.DowntimeMin <= p.PlannedMin;
return ok ? [msg, null] : [null, msg];''',2)
fn('c1','Calculate OEE',440,400,[['s1']],'''// OEE = Availability x Performance x Quality
const p = msg.payload, m = msg.machine;
const run = p.PlannedMin - p.DowntimeMin;
const a = p.PlannedMin ? run / p.PlannedMin : 0;
const f = run ? p.TotalCount / (run / 60 * m.rate) : 0;
const q = p.TotalCount ? p.GoodCount / p.TotalCount : 0;
p.OEE = Math.min(1, a * f * q);
p.StatusText = ['Stopped', 'Running', 'Setup', 'Fault'][p.Status];
return msg;''')
fn('s1','Insert into MSSQL',640,400,[['d1']],'''const p = msg.payload;
const sql = `INSERT dbo.MachineReading
 (MachineId, ReadAt, Status, ProductId, TotalCount, GoodCount, PlannedMin, DowntimeMin, OEE)
 VALUES (?, SYSDATETIME(), ?, ?, ?, ?, ?, ?, ?)`;
const args = [msg.machine.id, p.StatusText, p.ProductId, p.TotalCount,
    p.GoodCount, p.PlannedMin, p.DowntimeMin, Math.round(p.OEE * 1e4) / 1e4];
global.get('sql').query(global.get('conn'), sql, args, err => {
    if (err) { node.error(err.message, msg); return node.done(); }
    const n = (context.get('n') || 0) + 1;
    context.set('n', n);
    node.status({ fill: 'green', shape: 'dot', text: `${n} rows written` });
    node.send(msg); node.done();
});''')
dbg=dict(active=True,tosidebar=True,console=False,tostatus=False,complete='payload',targetType='msg',statusVal='',statusType='auto')
n('d1','debug','KPI record',850,400,[],**dbg)
n('d2','debug','Rejected readings',450,480,[],**{**dbg,'tostatus':True})
n('e1','catch','Any node error',670,480,[['d3']],scope=None,uncaught=False)
n('d3','debug','Error log',860,480,[],**{**dbg,'complete':'error'})
n('l1','link out','to KPI',945,100,[],mode='link',links=['l3'])
n('l2','link out','to KPI',945,240,[],mode='link',links=['l3'])
n('l3','link in','from machines',95,400,[['v1']],links=['l1','l2'])
g('g1','1. OPC UA machines (read only)',['i1','f1','o1','f2','l1'],34,51,952,98,'#257de0')
g('g2','2. Modbus TCP machines (read only)',['i2','f3','m1','f4','l2'],34,191,952,98,'#00a888')
g('g3','3. Check, calculate and store',['l3','v1','c1','s1','d1','d2','e1','d3'],34,351,952,170,'#6a4ce2')
json.dump(N,open(pathlib.Path(__file__).resolve().parent/'flows.json','w',newline='\n'),indent=1)

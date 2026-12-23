// Simulated machines: OPC UA server (127.0.0.1:4855) and Modbus TCP server (127.0.0.1:5055).
const {OPCUAServer,Variant,DataType}=require('node-opcua');const {ServerTCP}=require('modbus-serial');
const M=require('./machines.json');const S={};
for(const m of M){const planned=300;const down=8+Math.random()*45;S[m.id]={status:1,planned,down,total:0,good:0,product:1+m.id%6,rate:m.rate,q:.975+Math.random()*.02,p:.85+Math.random()*.12};
 const s=S[m.id];s.total=(planned-down)/60*m.rate*s.p;s.good=s.total*s.q}
setInterval(()=>{for(const s of Object.values(S)){const r=Math.random();if(s.status===1&&r<.004)s.status=r<.002?3:2;else if(s.status!==1&&r<.03)s.status=1;
 s.planned+=1/60;if(s.status===1){const n=s.rate*s.p/3600;s.total+=n;s.good+=n*s.q}else s.down+=1/60}},1000);
const F={Status:s=>s.status,ProductId:s=>s.product,TotalCount:s=>Math.floor(s.total),GoodCount:s=>Math.floor(s.good),PlannedMin:s=>Math.round(s.planned),DowntimeMin:s=>Math.round(s.down)};
(async()=>{const srv=new OPCUAServer({port:4855,hostname:'127.0.0.1',allowAnonymous:true,buildInfo:{productName:'MAC demo simulator'}});await srv.initialize();
 const ns=srv.engine.addressSpace.getOwnNamespace();
 for(const m of M.filter(m=>m.protocol==='OPC UA')){const o=ns.addObject({organizedBy:srv.engine.addressSpace.rootFolder.objects,browseName:m.code});
  for(const k in F)ns.addVariable({componentOf:o,browseName:k,nodeId:`s=${m.code}.${k}`,dataType:'Int32',accessLevel:'CurrentRead',userAccessLevel:'CurrentRead',minimumSamplingInterval:500,value:{get:()=>new Variant({dataType:DataType.Int32,value:F[k](S[m.id])})}})}
 await srv.start();console.log('opcua ok ns',ns.index)})();
const regs=u=>{const s=S[u],t=F.TotalCount(s),g=F.GoodCount(s);return [s.status,s.product,t>>>16,t&65535,g>>>16,g&65535,F.PlannedMin(s),F.DowntimeMin(s)]};
new ServerTCP({getHoldingRegister:(a,u)=>regs(u)[a]??0},{host:'127.0.0.1',port:5055,debug:false,unitID:255});console.log('modbus ok');

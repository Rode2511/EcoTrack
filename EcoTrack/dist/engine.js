/* EcoTrack simulation. All coordinates below belong to an illustrative local plane, not GPS. */
(function (root) {
  'use strict';
  const trails = [
    {id:'mono',name:'Camino del Mono Tití',short:'Mono Tití',color:'#27856b',capacity:24,points:[[366,385],[350,330],[378,286],[345,235],[369,192],[332,143],[350,93],[398,69],[434,104],[463,132]]},
    {id:'cienaguita',name:'La Cienaguita',short:'La Cienaguita',color:'#64a479',capacity:18,points:[[366,385],[313,369],[276,330],[254,278],[268,230],[246,183],[284,149],[332,143]]},
    {id:'caobos',name:'Los Caobos',short:'Los Caobos',color:'#b49463',capacity:16,points:[[465,421],[492,382],[544,358],[573,315],[548,269],[505,246],[469,282],[475,330],[492,382]]},
    {id:'roble',name:'El Roble',short:'El Roble',color:'#6b8baf',capacity:20,points:[[410,476],[402,438],[366,385]]},
    {id:'guayacanes',name:'Los Guayacanes',short:'Los Guayacanes',color:'#a08bb7',capacity:12,points:[[402,438],[437,443],[465,421]]},
    {id:'dorothy',name:'Dorothy Wilson',short:'Dorothy Wilson',color:'#ab946e',capacity:12,points:[[410,476],[440,488],[468,472],[451,450],[427,457],[410,476]]},
    {id:'momotides',name:'Los Momótides',short:'Los Momótides',color:'#7f9a66',capacity:16,points:[[343,493],[304,472],[264,474],[234,449],[215,468],[241,502],[285,519],[324,515],[343,493]]}
  ];
  const scenarios = {
    normal:{name:'Recorrido normal',label:'Dentro del sendero',status:'safe',description:'Los visitantes avanzan por el recorrido elegido sin incidencias.'},
    offtrail:{name:'Salida del sendero',label:'Fuera del sendero',status:'warning',description:'Un visitante se desvía y se genera una alerta de ubicación.'},
    sos:{name:'Solicitud de auxilio',label:'Solicitud de auxilio',status:'danger',description:'Un visitante activa SOS. Asigna un guardaparque y resuelve el incidente.'},
    signal:{name:'Pérdida de señal',label:'Sin señal',status:'offline',description:'Un dispositivo deja de reportar; se conserva su última posición.'},
    restricted:{name:'Ingreso a zona restringida',label:'Acceso restringido',status:'restricted',description:'Un visitante cruza un perímetro delimitado y genera una alerta para seguridad.'},
    crowd:{name:'Alta afluencia',label:'Aforo elevado',status:'crowded',description:'Un grupo supera la capacidad de demostración del sendero.'}
  };
  const statusLabels={safe:'En sendero',warning:'Desvío',danger:'Auxilio',offline:'Sin señal',crowded:'Aforo elevado',finished:'Finalizado',approaching:'En aproximación',restricted:'Zona restringida'};
  function pointAt(route,progress){
    const p=typeof route==='string'?trails.find(t=>t.id===route).points:route;
    const lengths=p.slice(1).map((v,i)=>Math.hypot(v[0]-p[i][0],v[1]-p[i][1]));
    const total=lengths.reduce((a,b)=>a+b,0);let target=Math.max(0,Math.min(1,progress))*total;
    for(let i=0;i<lengths.length;i++){if(target<=lengths[i]||i===lengths.length-1){const t=target/lengths[i];return [p[i][0]+(p[i+1][0]-p[i][0])*t,p[i][1]+(p[i+1][1]-p[i][1])*t];}target-=lengths[i];}
  }
  function createState(count=38){
    const state={version:2,time:0,dayStart:'09:00',running:false,speed:1,nextId:1,nextAlert:1,visitors:[],alerts:[],events:[],history:[],selectedTrail:'all',settings:{capacity:118,warningDistance:15,signalTimeout:60},guards:[{id:'G-01',name:'Guardaparque 01'},{id:'G-02',name:'Guardaparque 02'},{id:'G-03',name:'Guardaparque 03'}]};
    for(let i=0;i<count;i++)addVisitor(state,trails[i%7].id,(i*0.137+0.06)%0.88);
    state.events=[];
    event(state,'Jornada de demostración preparada','system');
    if(state.visitors[6])trigger(state,'offtrail',state.visitors[6]);if(state.visitors[13])trigger(state,'signal',state.visitors[13]);
    snapshot(state);return state;
  }
  function event(s,message,type='info'){s.events.unshift({id:`E-${s.time}-${s.events.length}`,time:s.time,message,type});s.events=s.events.slice(0,150);}
  function addVisitor(s,trail='mono',progress=0){
    if(!trails.some(t=>t.id===trail))throw Error('Sendero no válido');
    const n=s.nextId++,v={id:`V-${String(n).padStart(3,'0')}`,name:`Visitante ${String(n).padStart(3,'0')}`,trail,progress,status:'safe',entered:s.time,lastSeen:s.time,battery:45+(n*17)%54,pace:0.00045+(n%5)*0.0001,offset:[0,0]};
    s.visitors.push(v);return v;
  }
  function trigger(s,scenario,visitor){
    const config=scenarios[scenario];if(!config)throw Error('Escenario no válido');
    if(scenario==='normal')return;
    const v=visitor||s.visitors.find(v=>v.status==='safe');if(!v)return null;
    if(s.alerts.some(a=>a.visitor===v.id&&a.state!=='resolved'))return null;
    v.status=config.status;
    if(scenario==='offtrail')v.offset=[28,-20];
    const a={id:`ALT-${String(s.nextAlert++).padStart(3,'0')}`,visitor:v.id,trail:v.trail,kind:scenario,title:config.label,severity:config.status==='danger'?'danger':'warning',state:'open',time:s.time,assigned:null,resolvedAt:null};
    s.alerts.unshift(a);event(s,`${a.title} · ${v.id}`,'alert');return a;
  }
  function launch(s,{scenario='normal',trail='mono',count=8}){
    if(!scenarios[scenario]||!trails.some(t=>t.id===trail))throw Error('Configuración no válida');
    const size=Math.max(1,Math.min(80,Number(count)||1));const added=[];
    for(let i=0;i<size;i++)added.push(addVisitor(s,trail,i*0.009));
    if(scenario!=='normal'&&scenario!=='crowd')trigger(s,scenario,added[Math.floor(size/2)]);
    if(scenario==='crowd'){
      const t=trails.find(t=>t.id===trail),number=s.visitors.filter(v=>v.trail===trail&&v.status!=='finished').length;
      for(let i=number;i<=t.capacity;i++)added.push(addVisitor(s,trail,(i%18)*0.04));
      trigger(s,'crowd',added[0]);
    }
    s.running=true;event(s,`${scenarios[scenario].name}: ${added.length} visitantes en ${trails.find(t=>t.id===trail).name}`,'simulation');snapshot(s);return added;
  }
  function assign(s,id,guard){const a=s.alerts.find(a=>a.id===id);if(!a||a.state==='resolved'||!s.guards.some(g=>g.id===guard))return false;a.assigned=guard;a.state='assigned';event(s,`${guard} asignado a ${id}`);return true;}
  function resolve(s,id){const a=s.alerts.find(a=>a.id===id);if(!a||a.state==='resolved')return false;a.state='resolved';a.resolvedAt=s.time;if(a.kind==='crowd'){const route=trails.find(t=>t.id===a.trail),active=s.visitors.filter(v=>v.trail===a.trail&&v.status!=='finished');const excess=Math.max(0,active.length-route.capacity);active.filter(v=>v.id!==a.visitor).slice(-excess||active.length).forEach(v=>{v.status='finished';v.finishedAt=s.time;});if(excess)event(s,`${excess} visitantes finalizaron: aforo normalizado`,'success');}const v=s.visitors.find(v=>v.id===a.visitor);if(v&&v.status!=='finished'){v.status='safe';v.offset=[0,0];v.lastSeen=s.time;}event(s,`${id} resuelta · ${a.title}`,'success');snapshot(s);return true;}
  function tick(s,seconds=1){
    if(!s.running)return;
    const dt=Math.max(0,Math.min(120,seconds))*s.speed;s.time+=dt;
    for(const v of s.visitors){
      if(v.status==='finished'||v.status==='offline'||v.status==='danger'||v.status==='warning')continue;
      v.progress=Math.min(1,v.progress+v.pace*dt);v.lastSeen=s.time;
      if(v.progress===1){v.status='finished';v.finishedAt=s.time;event(s,`${v.id} finalizó su recorrido`,'success');}
    }
    if(!s.history.length||s.time-s.history[s.history.length-1].time>=30)snapshot(s);
  }
  function stats(s){const active=s.visitors.filter(v=>v.status!=='finished'),safe=active.filter(v=>v.status==='safe').length;return {active:active.length,total:s.visitors.length,finished:s.visitors.length-active.length,safe,alerts:s.alerts.filter(a=>a.state!=='resolved').length,resolved:s.alerts.filter(a=>a.state==='resolved').length,safety:active.length?Math.round(safe/active.length*100):100,occupancy:Math.round(active.length/s.settings.capacity*100),trails:trails.map(t=>({...t,count:active.filter(v=>v.trail===t.id).length}))};}
  function snapshot(s){const k=stats(s),p={time:s.time,active:k.active,safe:k.safe,alerts:k.alerts};if(s.history.length&&s.history[s.history.length-1].time===s.time)s.history[s.history.length-1]=p;else s.history.push(p);s.history=s.history.slice(-180);}
  function position(v){if(Array.isArray(v.mapPosition))return v.mapPosition;const p=pointAt(v.trail,v.progress);return [p[0]+v.offset[0],p[1]+v.offset[1]];}
  function clock(s,time=s.time){const mins=9*60+Math.floor(time/60);return `${String(Math.floor(mins/60)%24).padStart(2,'0')}:${String(mins%60).padStart(2,'0')}:${String(Math.floor(time%60)).padStart(2,'0')}`;}
  function restore(raw){
    try {
      const s=JSON.parse(raw),finite=(n,min=0,max=1e10)=>typeof n==='number'&&Number.isFinite(n)&&n>=min&&n<=max;
      if(!s||s.version!==2||!finite(s.time)||!Number.isInteger(s.nextId)||!Number.isInteger(s.nextAlert)||s.nextId<1||s.nextAlert<1)return null;
      if(!Array.isArray(s.visitors)||s.visitors.length>10000||!Array.isArray(s.alerts)||s.alerts.length>10000||!Array.isArray(s.history)||!s.history.length||s.history.length>180||!Array.isArray(s.events)||s.events.length>150)return null;
      if(!s.settings||!finite(s.settings.capacity,10,5000)||!Array.isArray(s.guards)||s.guards.length!==3)return null;
      if(!s.guards.every((g,i)=>g.id===`G-0${i+1}`&&typeof g.name==='string'&&g.name.length<=60))return null;
      s.guards=[{id:'G-01',name:'Guardaparque 01'},{id:'G-02',name:'Guardaparque 02'},{id:'G-03',name:'Guardaparque 03'}];
      const ids=new Set();
      for(const v of s.visitors){
        if(!/^V-\d{3,8}$/.test(v.id)||ids.has(v.id)||!trails.some(t=>t.id===v.trail)||typeof v.name!=='string'||v.name.length>60||!Object.hasOwn(statusLabels,v.status)||!finite(v.progress,0,1)||!finite(v.entered,0,s.time)||!finite(v.lastSeen,0,s.time)||!finite(v.battery,0,100)||!finite(v.pace,0,0.01)||!Array.isArray(v.offset)||v.offset.length!==2||!v.offset.every(n=>finite(n,-1000,1000))||Number(v.id.slice(2))>=s.nextId)return null;
        if(v.status==='finished'&&!finite(v.finishedAt,0,s.time))return null;
        ids.add(v.id);
      }
      const alerts=new Set();
      for(const a of s.alerts){
        if(!/^ALT-\d{3,8}$/.test(a.id)||alerts.has(a.id)||!ids.has(a.visitor)||!trails.some(t=>t.id===a.trail)||!Object.hasOwn(scenarios,a.kind)||typeof a.title!=='string'||a.title.length>100||!['danger','warning'].includes(a.severity)||!['open','assigned','resolved'].includes(a.state)||!finite(a.time,0,s.time)||!(a.assigned===null||s.guards.some(g=>g.id===a.assigned))||!(a.resolvedAt===null||finite(a.resolvedAt,0,s.time))||Number(a.id.slice(4))>=s.nextAlert)return null;
        alerts.add(a.id);
      }
      if(!s.history.every(p=>finite(p.time,0,s.time)&&finite(p.active)&&finite(p.safe)&&finite(p.alerts)))return null;
      if(!s.events.every(e=>finite(e.time,0,s.time)&&typeof e.message==='string'&&e.message.length<=300&&['info','system','alert','success','simulation'].includes(e.type)))return null;
      s.running=false;s.speed=[1,5,20].includes(s.speed)?s.speed:1;s.selectedTrail=trails.some(t=>t.id===s.selectedTrail)?s.selectedTrail:'all';return s;
    }catch{return null;}
  }
  const api={trails,scenarios,statusLabels,createState,pointAt,addVisitor,trigger,launch,assign,resolve,tick,stats,position,clock,restore,snapshot,event};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;root.EcoEngine=api;
})(typeof globalThis!=='undefined'?globalThis:this);

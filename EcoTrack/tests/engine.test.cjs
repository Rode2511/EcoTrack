const test = require('node:test');
const assert = require('node:assert/strict');
const E=require('../dist/engine.js');

test('initial statistics and trail counts are derived from the same visitors',()=>{
 const s=E.createState(),k=E.stats(s);
 assert.equal(k.active,38);assert.equal(k.alerts,2);assert.equal(k.safe,36);assert.equal(k.safety,95);
 assert.equal(k.trails.reduce((n,t)=>n+t.count,0),k.active);
});
test('pause stops movement and speed accelerates simulation time',()=>{
 const s=E.createState(),v=s.visitors[0],p=v.progress;
 E.tick(s,20);assert.equal(v.progress,p);assert.equal(s.time,0);
 s.running=true;s.speed=5;E.tick(s,10);assert.equal(s.time,50);assert.ok(v.progress>p);
 s.running=false;const after=v.progress;E.tick(s,10);assert.equal(v.progress,after);
});
for(const scenario of Object.keys(E.scenarios))test(`scenario ${scenario} updates counts, positions and incidents`,()=>{
 const s=E.createState(),before=s.visitors.length,alerts=s.alerts.length;
 const added=E.launch(s,{scenario,trail:'caobos',count:5});
 assert.equal(s.visitors.length,before+added.length);assert.ok(s.running);
 assert.equal(s.alerts.length,alerts+(scenario==='normal'?0:1));
 for(const v of added)assert.ok(E.position(v).every(Number.isFinite));
 if(scenario==='crowd')assert.ok(E.stats(s).trails.find(t=>t.id==='caobos').count>16);
});
test('assignment, resolution and event history remain consistent',()=>{
 const s=E.createState(),v=s.visitors[0],a=E.trigger(s,'sos',v);
 assert.equal(v.status,'danger');assert.equal(E.assign(s,a.id,'G-01'),true);
 assert.equal(a.state,'assigned');assert.equal(a.assigned,'G-01');
 assert.equal(E.resolve(s,a.id),true);assert.equal(v.status,'safe');assert.equal(a.state,'resolved');
 assert.equal(E.resolve(s,a.id),false);assert.equal(E.stats(s).resolved,1);
});
test('lost signal preserves last position; finishing decrements active count',()=>{
 const s=E.createState();s.running=true;const offline=s.visitors[13],p=offline.progress,last=offline.lastSeen;
 s.visitors[0].progress=.999;E.tick(s,20);
 assert.equal(offline.progress,p);assert.equal(offline.lastSeen,last);
 assert.equal(s.visitors[0].status,'finished');assert.equal(E.stats(s).active,37);
});
test('resolving crowd scenario simulates departure of excess visitors',()=>{
 const s=E.createState();E.launch(s,{scenario:'crowd',trail:'caobos',count:5});
 const a=s.alerts[0];assert.equal(a.kind,'crowd');E.resolve(s,a.id);
 assert.equal(E.stats(s).trails.find(t=>t.id==='caobos').count,16);
 assert.equal(s.visitors.find(v=>v.id===a.visitor).status,'safe');
});
test('saved session restores paused and rejects malformed or injected input',()=>{
 const s=E.createState();E.launch(s,{scenario:'sos',count:3});E.tick(s,10);
 const restored=E.restore(JSON.stringify(s));assert.ok(restored);assert.equal(restored.running,false);assert.equal(restored.visitors.length,41);
 assert.equal(E.restore('{bad'),null);assert.equal(E.restore('{}'),null);
 s.visitors[0].id='\" onclick=\"alert(1)';assert.equal(E.restore(JSON.stringify(s)),null);
});
test('path interpolation clamps both ends and gives finite points on every trail',()=>{
 for(const t of E.trails){assert.deepEqual(E.pointAt(t.id,-1),t.points[0]);
 const end=E.pointAt(t.id,2);assert.ok(Math.hypot(end[0]-t.points.at(-1)[0],end[1]-t.points.at(-1)[1])<1e-8);
 assert.ok(E.pointAt(t.id,.5).every(Number.isFinite));}
});

import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {loadImplementationStatus,implementationStatusPage,validateImplementationStatus,regionalImplementationNote} from '../src/assets/implementation-status.js';

const file=JSON.parse(await readFile(new URL('../public/data/implementation-status.json',import.meta.url),'utf8'));

test('the route loader fetches only its static asset and produces three bars per regional card',async()=>{
  const data=await loadImplementationStatus(async url=>{
    assert.equal(url,'/data/implementation-status.json');
    return {ok:true,json:async()=>file};
  });
  const view=implementationStatusPage(data);
  assert.match(view,/<h1>Status de implementação<\/h1>/);
  assert.deepEqual([...view.matchAll(/class="impl-card" id="status-([^"]+)"/g)].map(m=>m[1]),
    ['decades','kanto','johto','hoenn','sinnoh','unova','kalos','alola','galar','paldea','hisui']);
  assert.equal((view.match(/class="impl-metric impl-metric--/g)||[]).length,data.regions.length*3);
  assert.match(view,/<progress id="implementation-kanto-tested" value="1" max="16"[^>]+>1 de 16 — 6,25\s?%<\/progress>/);
  assert.match(view,/<progress id="implementation-kalos-programmed" value="4" max="30"[^>]+>4 de 30 — 13,33\s?%<\/progress>/);
  assert.match(view,/<progress id="implementation-johto-programmed" value="3" max="22"[^>]+>3 de 22 — 13,64\s?%<\/progress>/);
  assert.match(view,/<progress id="implementation-johto-tested" value="0" max="13"[^>]+>0 de 13 — 0\s?%<\/progress>/);
  assert.match(view,/<h3 id="implementation-decades-tested-title">Testado<\/h3><strong>N\/D<\/strong>/);
  assert.doesNotMatch(view,/<progress id="implementation-decades-tested"/);
  assert.doesNotMatch(view,/>Planejado</);
});

test('map and programming tabs are independent and a map count need not have a denominator',()=>{
  const example=structuredClone(file);
  example.regions[0].maps={done:42,total:null,minimum:true,scope:'Percurso funcional',description:'Só a contagem mínima foi confirmada'};
  const maps=implementationStatusPage(example,'mapas');
  assert.match(maps,/visao=mapas" aria-current="page"/);
  assert.match(maps,/Pelo menos 42 mapas jogáveis · total sem medição/);
  assert.match(maps,/<strong>≥ 42 mapas<\/strong>/);
  assert.doesNotMatch(maps,/impl-metric--programmed|impl-metric--tested|implementation-decades-maps" value/);
  const code=implementationStatusPage(example,'programacao');
  assert.match(code,/impl-metric--programmed/);
  assert.doesNotMatch(code,/impl-metric--maps/);
  assert.equal(implementationStatusPage(example,'invalid'),implementationStatusPage(example));
});

test('published playable evidence does not count every installed map as playable',()=>{
  const maps=Object.fromEntries(file.regions.map(r=>[r.id,r.maps]));
  assert.deepEqual([maps.hoenn.done,maps.hoenn.total,maps.hoenn.minimum],[106,null,true]);
  assert.deepEqual([maps.kanto.done,maps.kanto.total,maps.kanto.minimum],[85,207,true]);
  assert.equal(maps.johto.done,14);
  assert.equal(maps.kalos.done,3);
  assert.equal(maps.unova.done,7);
  assert.equal(maps.hisui.done,null);
  const view=implementationStatusPage(file,'mapas');
  assert.match(view,/>≥ 106 mapas</);
  assert.doesNotMatch(view,/implementation-hoenn-maps" value/);
});

test('invalid measurements, wrong dates, repeated keys and foreign source links are rejected',()=>{
  for(const mutate of [
    data=>{data.regions[0].tested.done=0;},
    data=>{data.regions[1].programmed.done=17;},
    data=>{data.regions[0].maps.done=null;data.regions[0].maps.total=15;},
    data=>{data.regions[0].planned={};},
    data=>{data.asOf='2026-02-31';},
    data=>{data.regions.push(data.regions[0]);},
    data=>{data.regions[0].sources[0].url='javascript:alert(1)';}
  ]){
    const data=structuredClone(file); mutate(data);
    assert.throws(()=>validateImplementationStatus(data),/implementation-status-invalid/);
  }
});

test('renderer escapes evidence descriptions; failed load is surfaced rather than drawn as zero',async()=>{
  const data=structuredClone(file);
  data.regions[0].detail='<svg onload=alert(1)>';
  assert.match(implementationStatusPage(data),/&lt;svg onload=alert\(1\)&gt;/);
  await assert.rejects(loadImplementationStatus(async()=>({ok:false})),/implementation-status-unavailable/);
});

test('02/01 reports specific programming coverage without inflating map readiness',()=>{
  const g=file.regions.find(r=>r.id==='galar'),p=file.regions.find(r=>r.id==='paldea');
  assert.deepEqual([g.programmed.done,g.programmed.total,g.maps.done,g.maps.total],[1180,1182,null,null]);
  assert.deepEqual([p.programmed.done,p.programmed.total,p.maps.done,p.maps.total],[2271,2914,55,null]);
  const html=regionalImplementationNote(file,'GALAR');
  assert.match(html,/1.180 de 1.182/);
  assert.match(html,/99,83/);
  assert.match(html,/duas tabelas de pesca/);
  assert.match(html,/N\/D/);
  assert.doesNotMatch(html,/progress id="implementation-galar-maps"/);
});

test('recent regional updates preserve scoped coverage and do not count loaded maps as playable',()=>{
  const a=file.regions.find(r=>r.id==='alola'),u=file.regions.find(r=>r.id==='unova');
  assert.deepEqual([a.programmed.done,a.programmed.total,a.maps.done],[46,74,9]);
  assert.deepEqual([u.programmed.done,u.programmed.total,u.maps.done],[46,46,7]);
  const trainers=regionalImplementationNote(file,'PALDEA','trainer');
  assert.match(trainers,/273\/273 treinadores/);assert.match(trainers,/56\/273/);
  assert.match(regionalImplementationNote(file,'GALAR','map'),/98\/99 tocas/);
  assert.match(regionalImplementationNote(file,'UNOVA','boss'),/Oito ginásios/);
  assert.match(regionalImplementationNote(file,'ALOLA','league'),/Liga/);
});

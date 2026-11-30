import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {loadImplementationStatus,implementationStatusPage,validateImplementationStatus} from '../src/assets/implementation-status.js';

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
  assert.match(view,/<progress id="implementation-kalos-programmed" value="2" max="30"[^>]+>2 de 30 — 6,67\s?%<\/progress>/);
  assert.match(view,/<progress id="implementation-johto-tested" value="0" max="13"[^>]+>0 de 13 — 0\s?%<\/progress>/);
  assert.match(view,/<h3 id="implementation-decades-tested-title">Testado<\/h3><strong>N\/D<\/strong>/);
  assert.doesNotMatch(view,/<progress id="implementation-decades-tested"/);
});

test('invalid measurements, wrong dates, repeated keys and foreign source links are rejected',()=>{
  for(const mutate of [
    data=>{data.regions[0].tested.done=0;},
    data=>{data.regions[1].programmed.done=17;},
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

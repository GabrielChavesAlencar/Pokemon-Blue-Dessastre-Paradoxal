import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {test} from 'node:test';
import {makeRegionalLocations} from '../scripts/regional-location-catalog.mjs';
import {regionalLocationPage} from '../src/assets/regional-locations.js';

const read=async path=>JSON.parse(await readFile(new URL('../public/data/'+path+'.json',import.meta.url),'utf8'));
const [alola,events]=await Promise.all([read('alola-atlas'),read('regional-event-locations')]);
const input={alola,events,kanto:{locations:[]},johto:{locations:[]},johtoPreview:{locations:[]},
  hoenn:{locations:[]},sinnoh:{areas:[]},unova:{areas:[]},unovaGift:{},kalos:{areas:[]}};
const data=makeRegionalLocations(input);
const areas=data.regions.alola.areas;
const model={byId:new Map()};
const find=id=>areas.find(a=>a.id===id);
const render=params=>regionalLocationPage(data,'alola',model,new URLSearchParams(params));

test('Alola tracks all 104 project cards and the expanded original-game geography',()=>{
  assert.equal(alola.projectCount,104);
  assert.equal(areas.length,153);
  assert.equal(areas.filter(a=>/^(?:rota-\d+|(?:interiors|exteriors)-\d+)$/.test(a.id)).length,104);
  assert.equal(new Set(areas.map(a=>a.id)).size,areas.length);
  for(let i=1;i<=17;i++)assert.ok(find('rota-'+i));
  for(const id of ['sandy-cave','resolution-cave','battle-tree','ultra-deep-sea','ultra-space-wilds','team-rocket-castle','festival-plaza','poke-pelago'])
    assert.ok(find(id),id);
  assert.equal(find('hauoli-outskirts').parent,'rota-1');
});

test('installed preview, QA, code and roadmap remain separate; starter gift is preserved',()=>{
  for(const [id,status] of Object.entries({'rota-1':'device-preview','interiors-01':'device-preview',
      'rota-2':'qa','rota-4':'source','aether-docks':'source','resolution-cave':'planned'}))
    assert.equal(find(id).status,status);
  assert.deepEqual(find('rota-1').gifts,['ROWLET','LITTEN','POPPLIO']);
  assert.equal(areas.filter(a=>a.gifts?.length).length,1);
  assert.ok(areas.every(a=>!a.methods.length));
  assert.equal(data.regions.galar.areas.length,events.regions.galar.length);
  assert.equal(data.regions.paldea.areas.length,events.regions.paldea.length);
  assert.match(render({area:'rota-1'}),/Iniciais da prévia/);
  assert.doesNotMatch(render({area:'rota-1'}),/Iniciais planejados/);
  assert.match(render({area:'aether-docks'}),/acesso comprovado/);
  assert.match(render({area:'resolution-cave'}),/Roadmap/);
});

test('Alola filters and every paginated card expose working detail and back links',()=>{
  const all=[];
  for(let pagina=1;pagina<=9;pagina++){
    const html=render({pagina});
    for(const m of html.matchAll(/class="location-card atlas-card" href="([^"]+)"/g)){
      const url=new URL(m[1].replaceAll('&amp;','&'),'https://example.org');
      const id=url.searchParams.get('area');
      assert.ok(find(id));
      assert.match(render(url.searchParams),/<a class="back-link" href="\/localizacoes\?regiao=alola/);
      all.push(id);
    }
  }
  assert.equal(all.length,153);
  assert.equal(new Set(all).size,153);
  const filtered=render({ilha:'Poni',estado:'planned',busca:'Resolution'});
  assert.match(filtered,/area=resolution-cave/);
  assert.doesNotMatch(filtered,/area=rota-1[&"]/);
  const device=render({estado:'device-preview'});
  assert.equal([...device.matchAll(/class="location-card atlas-card"/g)].length,2);
  assert.match(device,/ilha/);
});

test('reject duplicate ids, unpinned evidence, and dangling parent references',()=>{
  for(const mutate of [
    data=>data.areas.push(data.areas[0]),
    data=>data.areas[0].evidence=[{label:'Sem prova',url:'https://example.org'}],
    data=>data.areas[0].parent='missing'
  ]){
    const copy=structuredClone(alola);mutate(copy);
    assert.throws(()=>makeRegionalLocations({...input,alola:copy}),/Invalid Alola atlas/);
  }
});

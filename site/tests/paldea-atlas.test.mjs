import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {test} from 'node:test';
import {makeRegionalLocations} from '../scripts/regional-location-catalog.mjs';
import {regionalLocationPage} from '../src/assets/regional-locations.js';
const read=async f=>JSON.parse(await readFile(new URL('../public/data/'+f+'.json',import.meta.url),'utf8'));
const [paldea,alola,galar,events]=await Promise.all([read('paldea-atlas'),read('alola-atlas'),read('galar-atlas'),read('regional-event-locations')]);
const blank={locations:[]};
const input={paldea,alola,galar,events,kanto:blank,johto:blank,johtoPreview:blank,hoenn:blank,sinnoh:{areas:[]},unova:{areas:[]},unovaGift:{},kalos:{areas:[]}};
const data=makeRegionalLocations(input);
const rows=data.regions.paldea.areas;
const find=id=>rows.find(a=>a.id===id);
const render=q=>regionalLocationPage(data,'paldea',{byId:new Map()},new URLSearchParams(q));

test('Paldea preserves 164 approved records and includes 35 original-game areas or sectors',()=>{
  assert.equal(rows.length,199);
  assert.equal(new Set(rows.map(a=>a.id)).size,199);
  assert.deepEqual(data.regions.paldea.islands,['Paldea base','Área Zero','Kitakami','Academia Blueberry e Terário']);
  assert.equal(rows.filter(a=>a.evidence.some(e=>e.label==='Arte e referências aprovadas')).length,164);
  for(const [group,count] of Object.entries({'Paldea base':89,'Área Zero':18,Kitakami:32,'Academia Blueberry e Terário':25}))
    assert.equal(rows.filter(a=>a.island===group&&a.evidence.some(e=>e.label==='Arte e referências aprovadas')).length,count);
  assert.equal(data.regions.alola.areas.length,153);
  assert.equal(data.regions.galar.areas.length,165);
  assert.ok(data.regions.paldea.references.some(r=>r.url.includes('scarletviolet.pokemon.com')));
});

test('Paldea keeps Android opening, tested terrain, partial source and roadmap distinct',()=>{
  for(const [id,state] of Object.entries({'cabo-poco':'device-preview','inlet-grotto':'installed-preview',
      'caverna-suspensa-da-cascata':'qa','centro-comunitario-de-mossui':'qa','chargestone-cavern-canion-polar':'source',
      'provincia-norte-2':'source','santuario-icerend':'planned'}))
    assert.equal(find(id)?.status,state,id);
  assert.deepEqual(find('cabo-poco').gifts,['SPRIGATITO','FUECOCO','QUAXLY']);
  assert.ok(rows.every(r=>!r.methods.length));
  assert.equal(rows.filter(a=>a.status==='device-preview').length,1);
  assert.match(render({area:'caverna-suspensa-da-cascata'}),/não abriu portais/);
});

test('all Paldea cards paginate, and expansion and status filters work together',()=>{
  const hits=[];
  for(let pagina=1;pagina<=12;pagina++){
    for(const m of render({pagina}).matchAll(/class="location-card atlas-card" href="([^"]+)"/g)){
      const u=new URL(m[1].replaceAll('&amp;','&'),'https://example.org');
      assert.ok(find(u.searchParams.get('area')));assert.equal(u.searchParams.get('regiao'),'paldea');
      assert.match(render(u.searchParams),/<a class="back-link"/);hits.push(u.searchParams.get('area'));
    }
  }
  assert.equal(hits.length,199);assert.equal(new Set(hits).size,199);
  const q=render({ilha:'Academia Blueberry e Terário',estado:'planned',busca:'Coastal Plaza'});
  assert.match(q,/area=coastal-plaza/);assert.doesNotMatch(q,/area=cabo-poco/);
  assert.match(render({area:'santuario-icerend'}),/area=provincia-oeste-1/);
});

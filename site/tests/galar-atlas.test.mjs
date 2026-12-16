import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {test} from 'node:test';
import {makeRegionalLocations} from '../scripts/regional-location-catalog.mjs';
import {regionalLocationPage} from '../src/assets/regional-locations.js';
const read=async f=>JSON.parse(await readFile(new URL('../public/data/'+f+'.json',import.meta.url),'utf8'));
const [galar,alola,events]=await Promise.all([read('galar-atlas'),read('alola-atlas'),read('regional-event-locations')]);
const blank={locations:[]};
const input={alola,galar,events,kanto:blank,johto:blank,johtoPreview:blank,hoenn:blank,sinnoh:{areas:[]},unova:{areas:[]},unovaGift:{},kalos:{areas:[]}};
const data=makeRegionalLocations(input);
const rows=data.regions.galar.areas;
const find=id=>rows.find(a=>a.id===id);
const render=q=>regionalLocationPage(data,'galar',{byId:new Map()},new URLSearchParams(q));

test('Galar preserves all ten routes, four sections, 28 approved interiors and both DLCs',()=>{
  assert.equal(rows.length,165);
  assert.equal(new Set(rows.map(a=>a.id)).size,165);
  assert.deepEqual(data.regions.galar.islands,['Campanha base','Wild Area','Isle of Armor','Crown Tundra']);
  for(let n=1;n<=10;n++)assert.ok(find('rota-'+n));
  for(const id of ['max-lair','crown-shrine','tower-of-waters','master-dojo','lake-of-outrage','energy-plant','wyndon-stadium-setor-3'])
    assert.ok(find(id),id);
  assert.equal(rows.filter(a=>a.evidence.some(e=>e.url.endsWith('/interiores-v1/manifesto.json'))).length,28);
  assert.equal(rows.filter(a=>a.evidence.some(e=>e.label==='Geometria aprovada')).length,33);
  assert.equal(data.regions.alola.areas.length,153);
  assert.equal(data.regions.paldea.areas.length,events.regions.paldea.length);
  assert.ok(data.regions.galar.references.some(r=>r.url.includes('swordshield.pokemon.com')));
});
test('Galar separates device confirmation, installation, QA, art and roadmap',()=>{
  for(const [id,status] of Object.entries({'postwick':'device-preview','rota-1':'installed-preview',wedgehurst:'installed-preview',
      'galar-mine':'qa','rota-9':'source','player-home':'design','max-lair':'planned'}))
    assert.equal(find(id).status,status);
  assert.deepEqual(find('postwick').gifts,['GROOKEY','SCORBUNNY','SOBBLE']);
  assert.match(render({area:'postwick'}),/Iniciais planejados/);
  assert.doesNotMatch(render({area:'postwick'}),/Iniciais da prévia/);
  assert.deepEqual(find('energy-plant').events.map(e=>e.species),['ETERNATUS']);
  assert.ok(rows.every(a=>!a.methods.length));
});
test('all Galar pages, filters, details and parent links resolve',()=>{
  const all=[];
  for(let p=1;p<=10;p++){
    for(const match of render({pagina:p}).matchAll(/class="location-card atlas-card" href="([^"]+)"/g)){
      const url=new URL(match[1].replaceAll('&amp;','&'),'https://example.org');
      const id=url.searchParams.get('area');assert.equal(url.searchParams.get('regiao'),'galar');
      assert.ok(find(id));assert.match(render(url.searchParams),/<a class="back-link"/);all.push(id);
    }
  }
  assert.equal(all.length,165);assert.equal(new Set(all).size,165);
  const tundra=render({ilha:'Crown Tundra',estado:'planned',busca:'Max Lair'});
  assert.match(tundra,/area=max-lair/);assert.doesNotMatch(tundra,/area=postwick/);
  assert.match(render({area:'dynamax-adventures'}),/area=max-lair/);
  assert.equal([...render({estado:'installed-preview'}).matchAll(/class="location-card atlas-card"/g)].length,2);
});

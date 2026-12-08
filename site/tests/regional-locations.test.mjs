import {readFile} from 'node:fs/promises';
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {makeRegionalLocations} from '../scripts/regional-location-catalog.mjs';
import {atlasMap,atlasPosition} from '../src/assets/regional-atlas-maps.js';
import {atlasPositions} from '../src/assets/regional-atlas-positions.js';
import {filterRegionalLocations,regionalLocationPage,regionalLocationIds} from '../src/assets/regional-locations.js';
const areas = fixture => ({areas:fixture});
const pilot = (name,encounters={})=>({name,encounters});
const model={byId:new Map([['PIKACHU',{id:'PIKACHU',name:'Pikachu',number:25}],['SNIVY',{id:'SNIVY',name:'Snivy',number:495}]])};
const data = makeRegionalLocations({
  kanto:{locations:[{id:'kanto-route-1',name:'Route 1',status:'experimental',methods:[{id:'Land',slots:[{species:'PIKACHU',min:2,max:3,chance:100}]}]}]},
  johto:{locations:[pilot('Rota 29',{'Grama':[['PIKACHU',2,4,100]]})]},
  johtoPreview:{locations:[{key:'JOHTO_ROUTE_29',name:'Route 29'},{key:'JOHTO_EXTRA',name:'Planned room'}]},
  hoenn:{locations:[pilot('Littleroot Town')]},
  sinnoh:areas([{id:'area-201',name:'Route 201',speciesCandidates:['PIKACHU']}]),
  unova:areas([{key:'UNOVA_NUVEMA_TOWN',name:'Nuvema Town'}]),
  unovaGift:{events:[{key:'UNOVA_U07_STARTER_GIFT',area_key:'UNOVA_NUVEMA_TOWN',starter_options:['SNIVY']}]},
  kalos:{revision:'a'.repeat(40),areas:[{id:'c01',name:'Vaniville Town',methods:[],diagram:['.G','HD']}]}
});
test('sources preserve catalog, pilot, planned, references and gifts without inventing wild slots',()=>{
  assert.deepEqual(Object.keys(data.regions),regionalLocationIds);
  assert.equal(data.regions.johto.areas.length,2);
  assert.equal(data.regions.johto.areas[1].status,'planned');
  assert.equal(data.regions.kanto.areas[0].legacyId,'kanto-route-1');
  assert.deepEqual(data.regions.sinnoh.areas[0].methods,[]);
  assert.deepEqual(data.regions.sinnoh.areas[0].references,['PIKACHU']);
  assert.deepEqual(data.regions.unova.areas[0].methods,[]);
  assert.deepEqual(data.regions.unova.areas[0].gifts,['SNIVY']);
  assert.equal(data.regions.kalos.areas[0].status,'source');
});
test('region pages render card layouts, actual selectors and search by area or species',()=>{
  for(const r of regionalLocationIds) {
    const html=regionalLocationPage(data,r,model,new URLSearchParams());
    assert.match(html,/class="location-card atlas-card"/);
    assert.match(html,new RegExp('/assets/regional-atlas/'+r+'\\.png'));
    assert.match(html,/class="atlas-zoom"/);
    assert.match(html,/regiao=unova/);assert.match(html,/regiao=kalos/);
  }
  assert.equal(filterRegionalLocations(data.regions.kanto.areas,model,{q:'pikachu',kind:'tabelas'}).length,1);
  assert.equal(filterRegionalLocations(data.regions.sinnoh.areas,model,{q:'Pikachu',kind:'tabelas'}).length,0);
  assert.equal(filterRegionalLocations(data.regions.sinnoh.areas,model,{q:'Pikachu',kind:'referencias'}).length,1);
});
test('details separate wild data, reference, gift, and outline and preserve legacy route',()=>{
  const htmlFor=r=>regionalLocationPage(data,r,model,new URLSearchParams({area:data.regions[r].areas[0].id}));
  assert.match(htmlFor('kanto'),/href="\/localizacoes\/kanto-route-1"/);
  assert.match(htmlFor('kanto'),/100%/);assert.match(htmlFor('kanto'),/\/pokedex\/PIKACHU/);
  assert.match(htmlFor('sinnoh'),/Não confirmadas no Blue/);assert.doesNotMatch(htmlFor('sinnoh'),/100%/);
  assert.match(htmlFor('unova'),/Presente da história, não encontro selvagem/);
  assert.match(htmlFor('kalos'),/Mapa regional · zoom aproximado/);
  assert.match(htmlFor('kalos'),/Abrir mapa regional completo/);
});
test('Kalos preview export has pinned provenance and does not include raw tile or map IDs',async()=>{
  const d=JSON.parse(await readFile(new URL('../public/data/kalos-locations-preview.json',import.meta.url),'utf8'));
  assert.match(d.revision,/^[a-f0-9]{40}$/);
  assert.ok(d.areas.filter(a=>a.methods.length).length>=20);
  assert.equal(d.areas.filter(a=>a.diagram).length,3);
  assert.ok(d.areas.every(a=>!a.local_tile_slots&&!a.map_id));
});


test('regional image dimensions, real pixel crops and cautious fallback',async()=>{
  assert.deepEqual(new Set(Object.keys(atlasPositions)),new Set(regionalLocationIds));
  for(const [region,map] of Object.entries(atlasPositions)){
    const png=await readFile(new URL(`../public/assets/regional-atlas/${region}.png`,import.meta.url));
    assert.equal(png.subarray(1,4).toString(),'PNG');
    assert.deepEqual([png.readUInt32BE(16),png.readUInt32BE(20)],map.size);
    const [w,h]=map.size;
    for(const [name,point] of Object.entries(map.places)){
      assert.deepEqual(atlasPosition(region,{name}),point);
      assert.ok(point[0]>=0&&point[1]>=0&&point[0]<w&&point[1]<h,name);
      const {html}=atlasMap(region,{name});
      const [,left,top,cw,ch]=html.match(/viewBox="(\d+) (\d+) (\d+) (\d+)"/).map(Number);
      assert.ok(left>=0&&top>=0&&left+cw<=w&&top+ch<=h,name);
      assert.ok(point[0]>=left&&point[0]<=left+cw&&point[1]>=top&&point[1]<=top+ch,name);
    }
    const unknown=atlasMap(region,{name:'Interior ainda sem referência',id:'unknown'});
    assert.match(unknown.html,/class="atlas-overview"/);
    assert.doesNotMatch(unknown.html,/<circle/);
  }
  assert.deepEqual(atlasPosition('kanto',{name:'Rota 23 — oito postos de insígnias'}),[56,145]);
  assert.deepEqual(atlasPosition('hoenn',{name:'Route 124'}),[180,47]);
  assert.notDeepEqual(atlasPosition('kalos',{name:'Rota 12 · oeste'}),atlasPosition('kalos',{name:'Rota 12 · leste'}));
  assert.equal(atlasPosition('johto',{name:'HGSS Suicune, Kanto Route 25; unavailable'}),null);
});

test('novas regiões exibem documentação sem fingir mapa ou encontro selvagem',async()=>{
  const src=JSON.parse(await readFile(new URL('../public/data/regional-event-locations.json',import.meta.url),'utf8'));
  for(const region of ['alola','galar','paldea']){
    assert.ok(src.regions[region].some(x=>x.gifts?.length===3));
    assert.ok(src.regions[region].every(x=>x.methods===undefined));
    assert.equal(atlasMap(region,src.regions[region][0]).file,null);
  }
  assert.match(regionalLocationPage(data,'kanto',model,new URLSearchParams()),/regiao=paldea/);
  assert.ok(src.regions.unova.some(a=>a.events?.some(e=>e.species==='COBALION')));
  assert.ok(src.regions.unova.every(a=>!a.events?.some(e=>e.species==='TORNADUS')));
});

import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {test} from 'node:test';
import {makeRegionalLocations} from '../scripts/regional-location-catalog.mjs';
import {regionalLocationPage,loadRegionalLocations} from '../src/assets/regional-locations.js';
import {hisuiDexPage,hisuiGuide,hisuiNotice,hisuiTabs,decodeHisuiDex} from '../src/assets/hisui.js';
import {decodeBattlePlanning,plannedRowsFor} from '../src/assets/battle-planning.js';
import {homeRegionCatalog} from '../src/assets/home-regions.js';
import {regionsPage} from '../src/assets/regions.js';
const read=async file=>JSON.parse(await readFile(new URL('../public/data/'+file+'.json',import.meta.url),'utf8'));
const [hisui,alola,galar,paldea,events,dex,battles,registry]=await Promise.all(['hisui-atlas','alola-atlas','galar-atlas','paldea-atlas','regional-event-locations','hisui-dex','planned-battles-hisui','regions'].map(read));
const blank={locations:[]};
const atlas=makeRegionalLocations({hisui,alola,galar,paldea,events,kanto:blank,johto:blank,johtoPreview:blank,hoenn:blank,sinnoh:{areas:[]},unova:{areas:[]},unovaGift:{},kalos:{areas:[]}});
const model={byId:new Map(),catalog:{species:[{number:722,id:'ROWLET',name:'Rowlet'}]}};
const page=q=>regionalLocationPage(atlas,'hisui',model,new URLSearchParams(q));
test('Hisui has 149 planning-only atlas entries and every detail renders',async()=>{
  const decoded=await loadRegionalLocations(async()=>({ok:true,json:async()=>atlas}));
  const areas=decoded.regions.hisui.areas;
  assert.equal(areas.length,149);
  assert.equal(new Set(areas.map(a=>a.id)).size,areas.length);
  assert.equal(new Set(areas.map(a=>a.island)).size,7);
  assert.equal(areas.filter(a=>a.methods.length).length,0);
  for(const a of areas){
    assert.ok(['planned','reference'].includes(a.status));
    const html=page({area:a.id});
    assert.match(html,/<h1>.+<\/h1>/);
    assert.match(html,/Em planejamento/);
  }
  assert.match(page({ilha:'Alabaster Icelands',busca:'Snowpoint Temple'}),/area=snowpoint-temple/);
  assert.match(page({area:'jubilife-village'}),/ROWLET/);
  assert.match(page({area:'magma-arena'}),/area=molten-arena/);
  assert.equal(atlas.regions.paldea.areas.length,199);
});
test('the original 242-species dex is paginated and searchable without marking encounters',()=>{
  assert.equal(decodeHisuiDex(dex).nationalNumbers.length,242);
  const one=hisuiDexPage(dex,model,new URLSearchParams({busca:'Rowlet'}));
  assert.match(one,/\/pokedex\/ROWLET/);assert.match(one,/1 espécies na busca/);
  const last=hisuiDexPage(dex,model,new URLSearchParams({pagina:'7'}));
  assert.match(last,/Página 7 de 7/);
  assert.match(last,/#242 · HISUI/);assert.match(last,/#491 na Pokédex Nacional/);
  assert.doesNotMatch(last,/Próxima/);
});
test('51 earlier and 14 additional battle records remain reference-only; Hisui has no synthetic League',()=>{
  const plan=decodeBattlePlanning(battles,'HISUI');
  assert.equal(battles.rows.length,51);
  assert.equal(plan.records.length,65);
  assert.ok(plan.records.every(r=>r.planning));
  for(const npc of ['Bren','Wenton','Zisu','Ress','Volo'])
    assert.ok(plannedRowsFor([],plan,'trainer','HISUI').some(r=>r.name===npc),npc);
  for(const boss of ['Kleavor','Lilligant','Arcanine','Electrode','Avalugg','Volo','Giratina','Arceus'])
    assert.ok(plannedRowsFor([],plan,'boss','HISUI').some(r=>r.name===boss),boss);
  assert.equal(plannedRowsFor([],plan,'league','HISUI').length,0);
  assert.match(hisuiNotice('liga',{selected:true}),/não tem Liga/);
});
test('navigation exposes the planning tag and connected sections without offering a build',()=>{
  for(const field of ['pokedex','localizacoes','guias','historia','chefes','treinadores','liga','status-implementacao','atualizacoes','downloads','apresentacao','o-que-mudou','regioes','pendencias'])
    assert.match(hisuiNotice(field,{selected:true}),/Em planejamento/,field);
  assert.match(hisuiNotice('downloads',{selected:true}),/não tem instalador/);
  assert.match(homeRegionCatalog(),/Hisui · Expedição especial/);
  assert.match(regionsPage(registry),/href="\/hisui"/);
  assert.equal(registry.regions.HISUI.status,'planned');
  assert.match(hisuiGuide('historia'),/Seeking the Remaining Plates/);
  for(const m of hisuiGuide('guias').matchAll(/area=([a-z0-9-]+)"/g))
    assert.ok(atlas.regions.hisui.areas.some(a=>a.id===m[1]),m[1]);
  assert.ok(hisuiTabs.every(([name,href])=>name&&href.startsWith('/')));
});

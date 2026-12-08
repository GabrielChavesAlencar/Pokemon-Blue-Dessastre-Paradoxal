import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {decodeBattlePlanning,plannedRowsFor} from '../src/assets/battle-planning.js';
import {battleCatalogPage} from '../src/assets/battle-catalog.js';
const read=async region=>decodeBattlePlanning(JSON.parse(await readFile(
  new URL('../public/data/planned-battles-'+region.toLowerCase()+'.json',import.meta.url),'utf8')),region);
test('referências novas de treino, chefes e Liga conservam escopo e links de QA',async()=>{
  const paldea=await read('PALDEA');
  const guards=plannedRowsFor([],paldea,'trainer','PALDEA');
  assert.ok(guards.some(r=>r.name==='Carmen'&&r.qa?.endsWith('/48141415152')));
  const bosses=plannedRowsFor([],paldea,'boss','PALDEA');
  const atticus=bosses.find(r=>r.name==='Atticus');
  assert.ok(atticus?.variants.some(v=>v.qa?.endsWith('/48135448007')&&v.team.at(-1).formLabel.includes('Starmobile Navi')));
  assert.ok(bosses.every(r=>r.planning&&r.variants.every(v=>v.levelPolicy==='historical-reference')));
  const league=plannedRowsFor([],paldea,'league','PALDEA');
  const nemona=league.find(r=>r.name==='Nemona');
  assert.equal(nemona.variants.length,3);
  assert.ok(nemona.variants.every(v=>v.qa?.endsWith('/48062462921')));
  const galar=await read('GALAR');
  const villains=plannedRowsFor([],galar,'boss','GALAR').filter(r=>['Sordward','Shielbert'].includes(r.name));
  assert.equal(villains.length,2);
  assert.ok(villains.every(r=>r.planning&&r.variants.length===0&&r.qa));
  const champ=plannedRowsFor([],galar,'league','GALAR').find(r=>r.name==='Leon');
  assert.equal(champ.variants.filter(x=>x.qa).length,2);
  assert.ok(champ.variants.some(x=>x.label.includes('Sobble')&&!x.qa));
  const html=battleCatalogPage({rows:[],regions:[],notices:[{id:'GALAR',name:'Galar'}]},
    {url:new URL('https://test/chefes?regiao=galar'),kind:'boss',planning:galar,model:{byId:new Map()}});
  assert.match(html,/Evidência de QA do projeto/);
  assert.match(html,/Não implementado/);
  assert.match(html,/não comprova disponibilidade/);
});
test('não aceita URL de evidência fora do GitHub Actions deste projeto',()=>{
  const row=['Guarda','Área','trainer',0,[],'','','','',null,'https://example.com/falso'];
  const data=decodeBattlePlanning({schema:1,region:'PALDEA',sources:[['Violet','https://example.com/']],rows:[row]},'PALDEA');
  assert.equal(data.records[0].qa,null);
});

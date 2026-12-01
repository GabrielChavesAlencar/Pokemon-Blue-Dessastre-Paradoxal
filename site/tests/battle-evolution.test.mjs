import assert from 'node:assert/strict';
import test from 'node:test';
import {battleTeamTabs,evolutionBranches,evolutionThreshold,isDynamicTrainer,projectSpecies} from '../src/assets/battle-evolution.js';
const s=(evolutions=[],flags=[])=>({evolutions,flags});
const species={CATERPIE:s([['METAPOD','Level','7']]),METAPOD:s([['BUTTERFREE','Level',10]]),BUTTERFREE:s(),
  EEVEE:s([['JOLTEON','Item','THUNDERSTONE'],['VAPOREON','Item','WATERSTONE'],['UMBREON','HappinessNight']]),
  JOLTEON:s(),VAPOREON:s(),UMBREON:s(),RATTATA:s([['RATICATE','LevelNight',20],['RATICATE,1','Level',20]]),
  RATICATE:s(),'RATICATE,1':{...s(),form:1},PIKACHU:s([['RAICHU','Item','THUNDERSTONE']]),RAICHU:s(),
  MARKED:s([['RAICHU','Level',4]],['Paradox']),MISSING:s([['NOTHERE','Level',4]])};
const details={species};
const model={byId:new Map()};

test('Caterpie changes at final enemy levels 12 and 15, from the authored slot at each battle',()=>{
  const outcome=lv=>projectSpecies('CATERPIE',lv,model,details);
  assert.deepEqual([1,11,12,14,15,90].map(n=>outcome(n).species),['CATERPIE','CATERPIE','METAPOD','METAPOD','BUTTERFREE','BUTTERFREE']);
  assert.deepEqual(evolutionBranches('CATERPIE',model,details).map(x=>x.threshold),[12,15]);
});
test('stone, trade and friendship use fallback enemy thresholds; complex methods are not predicted',()=>{
  assert.deepEqual([['Level',20],['Item','FIRESTONE'],['TradeItem','METALCOAT'],['HappinessNight'],['LevelMove','MIMIC']].map(x=>evolutionThreshold(...x)),[25,30,40,45,null]);
  assert.equal(projectSpecies('PIKACHU',30,model,details).species,'RAICHU');
});
test('competing targets/conditions are not guessed; excluded and missing forms stay intact',()=>{
  assert.deepEqual(projectSpecies('EEVEE',45,model,details),{species:'EEVEE',uncertain:true});
  assert.deepEqual(projectSpecies('RATTATA',25,model,details),{species:'RATTATA',uncertain:true});
  assert.deepEqual(projectSpecies('MARKED',99,model,details),{species:'MARKED',uncertain:false});
  assert.deepEqual(projectSpecies('MISSING',99,model,details),{species:'MISSING',uncertain:false});
  assert.equal(evolutionBranches('EEVEE',model,details).length,3);
});
test('boss names, special types and historical or planned teams do not get a dynamic projection',()=>{
  assert.equal(isDynamicTrainer({role:'trainer',name:'Anthony',trainerType:'BUGCATCHER'}),true);
  for(const row of [{role:'gym'},{role:'trainer',name:'Luis (Rematch)'},{role:'trainer',trainerType:'ROCKETADMIN'},{role:'trainer',planning:true}])
    assert.equal(isDynamicTrainer(row),false);
});
test('two additional accessible tabs belong to each individual roster',()=>{
  const html=battleTeamTabs('existing',{team:[]});
  const other=battleTeamTabs('alternate',{team:[]});
  assert.match(html,/aria-selected="true"[^>]*>Equipe-base/);
  assert.match(html,/aria-selected="false"[^>]*>Time por nível/);
  assert.match(html,/aria-selected="false"[^>]*>Evoluções/);
  assert.equal((html.match(/role="tabpanel"/g)||[]).length,3);
  assert.notEqual(html.match(/data-team-tabs="([^"]+)"/)[1],other.match(/data-team-tabs="([^"]+)"/)[1]);
});

test('battle catalogue output is deterministic and tab references unique within each render',async()=>{
  const {battleCatalogPage}=await import('../src/assets/battle-catalog.js');
  const set={label:'Primeiro time',team:[{species:'CATERPIE',level:7}],levelPolicy:'campaign'};
  const row={name:'Anthony',region:'KANTO',origin:'kanto-pbs',role:'trainer',variants:[set,{...set,label:'Revanche'}]};
  const catalog={notices:[],regions:[{id:'KANTO',name:'Kanto'}],rows:[row,{...row,name:'Doug'}]};
  const first=battleCatalogPage(catalog,{url:'/treinadores?regiao=kanto',model});
  const second=battleCatalogPage(catalog,{url:'/treinadores?regiao=kanto&difficulty=master&team=rematch',model});
  assert.equal(first,second);
  const ids=[...first.matchAll(/data-team-tabs="([^"]+)"/g)].map(m=>m[1]);
  assert.equal(ids.length,4);
  assert.equal(new Set(ids).size,4);
});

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

test('Wurmple branches and Shedinja as a bonus appear in Time por nível without changing the simulated lineup',async()=>{
  const {evolutionChoices,selectBattleTeamTab}=await import('../src/assets/battle-evolution.js');
  const dex={species:{WURMPLE:s([['SILCOON','Silcoon','7'],['CASCOON','Cascoon','7']]),
    SILCOON:s([['BEAUTIFLY','Level','10']]),CASCOON:s([['DUSTOX','Level','10']]),BEAUTIFLY:s(),DUSTOX:s(),
    NINCADA:s([['NINJASK','Ninjask','20'],['SHEDINJA','Shedinja','20']]),NINJASK:s(),SHEDINJA:s()}};
  assert.deepEqual(evolutionChoices('WURMPLE',model,dex).map(x=>[x.species,x.bonus]),[['SILCOON',false],['CASCOON',false]]);
  assert.deepEqual(evolutionChoices('NINCADA',model,dex).map(x=>[x.species,x.bonus]),[['NINJASK',false],['SHEDINJA',true]]);
  assert.equal(projectSpecies('WURMPLE',35,model,dex).species,'WURMPLE');
  const html=battleTeamTabs('',{team:[{species:'WURMPLE',level:8},{species:'NINCADA',level:8}]},{
    dynamic:true,playerLevel:50,modes:[{label:'Inicial',percent:70},{label:'Master',percent:90}],details:dex
  });
  const id=html.match(/data-team-tabs="([^"]+)"/)[1];
  const out=new Map(['base','nivel','evolucoes'].map(key=>[id+'-panel-'+key,{}]));
  const tabs=['base','nivel','evolucoes'].map(key=>({dataset:{teamTab:key},active:false,
    getAttribute(name){return name==='aria-controls'?id+'-panel-'+key:this.active;},
    setAttribute(_,v){this.active=v==='true';},closest(){return root;}}));
  const root={dataset:{teamTabs:id},isConnected:true,closest(){return null;},
    querySelectorAll(){return tabs;},querySelector(q){return q.startsWith('#')?out.get(q.slice(1)):tabs.find(x=>x.active);}};
  await selectBattleTeamTab(tabs[1],model,async()=>dex);
  const view=out.get(id+'-panel-nivel').innerHTML;
  for(const phrase of ['SILCOON','CASCOON','BEAUTIFLY','DUSTOX','NINJASK','SHEDINJA','Nível natural 7','Nível natural 20','com espaço no time e uma Poké Bola','Nv. 35','Nv. 45','não muda automaticamente'])
    assert.ok(view.includes(phrase),phrase);
  await selectBattleTeamTab(tabs[2],model,async()=>dex);
  assert.ok(out.get(id+'-panel-evolucoes').innerHTML.includes('SHEDINJA · bônus'));
  assert.equal(out.get(id+'-panel-nivel').hidden,true);
});

test('Mali’s historical Time por nível loads the Pokédex and keeps original levels with sprite and natural evolution',async()=>{
  const {selectBattleTeamTab}=await import('../src/assets/battle-evolution.js');
  const byId=new Map([['PURRLOIN',{id:'PURRLOIN',name:'Purrloin',number:509}],['LIEPARD',{id:'LIEPARD',name:'Liepard',number:510}]]);
  const dex={species:{PURRLOIN:s([['LIEPARD','Level','20']]),LIEPARD:s()}};
  const fixture={team:[{species:'Purrloin',level:7,dex:509,reference:true},{species:'Purrloin',formLabel:'Forma não confirmada',level:9,dex:509,reference:true},{species:'Espécie não catalogada',dex:999,level:10,reference:true}]};
  const html=battleTeamTabs('',fixture,{reference:true,playerLevel:100});
  const id=html.match(/data-team-tabs="([^"]+)"/)[1];
  const out=new Map(['base','nivel','evolucoes'].map(key=>[id+'-panel-'+key,{}]));
  const tabs=['base','nivel','evolucoes'].map(key=>({dataset:{teamTab:key},active:false,
    getAttribute(name){return name==='aria-controls'?id+'-panel-'+key:this.active;},
    setAttribute(_,v){this.active=v==='true';},closest(){return root;}}));
  const root={dataset:{teamTabs:id},isConnected:true,closest(){return null;},
    querySelectorAll(){return tabs;},querySelector(q){return q.startsWith('#')?out.get(q.slice(1)):tabs.find(x=>x.active);}};
  let calls=0;
  const load=async()=>{if(++calls===1)throw Error('rede');return dex;};
  await selectBattleTeamTab(tabs[1],{byId},load);
  const panel=out.get(id+'-panel-nivel');
  assert.match(panel.innerHTML,/509\.png.*Purrloin.*Nv\. 7 na referência/);
  assert.match(panel.innerHTML,/Não foi possível carregar as evoluções/);
  await selectBattleTeamTab(tabs[1],{byId},load);
  assert.equal(calls,2);
  assert.match(panel.innerHTML,/510\.png.*Liepard.*Nível natural 20/);
  assert.match(panel.innerHTML,/title="Imagem da espécie-base".*Forma não confirmada/);
  assert.match(panel.innerHTML,/999\.png/);
  assert.match(panel.innerHTML,/Sem dados de evolução para esta espécie ou forma/);
  assert.doesNotMatch(panel.innerHTML,/Inimigo nv\.|Master:|Nv\. 90/);
  assert.equal((panel.innerHTML.match(/Nível natural 20/g)||[]).length,1);
});

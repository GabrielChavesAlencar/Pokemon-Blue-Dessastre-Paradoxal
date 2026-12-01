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
test('ordinary bosses evolve; only gym and league roster classes are fixed',()=>{
  for(const row of [
    {role:'trainer',name:'Anthony',trainerType:'BUGCATCHER'},
    {role:'trainer',name:'Luis (Rematch)',trainerType:'BUGCATCHER'},
    {role:'story',name:'Grunt (Cerulean)',trainerType:'BLUE_KANTO_ROCKET'},
    {role:'story',trainerType:'ROCKETADMIN'},{role:'story',trainerType:'TEAM_ROCKET_LEADER'},
    {role:'rival',trainerType:'RIVAL'},
    {role:'master-trainer',trainerType:'TYPE_MASTER'}
  ]) assert.equal(isDynamicTrainer(row),true);
  for(const row of [{role:'gym'},{role:'elite'},{role:'champion'},{role:'trainer',planning:true},
    {role:'trainer',trainerType:'BLUE_KANTO_LEADER_BROCK'},
    {role:'story',trainerType:'BLUE_KANTO_ELITEFOUR_AGATHA'},
    {role:'rival',trainerType:'BLUE_KANTO_CHAMPION'}])
    assert.equal(isDynamicTrainer(row),false);
});
test('Cerulean Rocket uses the actual Machop and Drowzee families after scaling',()=>{
  const dex={species:{MACHOP:s([['MACHOKE','Level','28']]),
    MACHOKE:s([['MACHAMP','Trade',''],['MACHAMP','Item','LINKINGCORD']]),MACHAMP:s(),
    DROWZEE:s([['HYPNO','Level','26']]),HYPNO:s()}};
  assert.deepEqual([30,31,32,33,35,45].map(level=>[
    projectSpecies('MACHOP',level,model,dex).species,projectSpecies('DROWZEE',level,model,dex).species
  ]),[['MACHOP','DROWZEE'],['MACHOP','HYPNO'],['MACHOP','HYPNO'],['MACHAMP','HYPNO'],
      ['MACHAMP','HYPNO'],['MACHAMP','HYPNO']]);
});
test('Chefes renders Machamp and Hypno for the actual Kanto Rocket card at level 35 and 45',async()=>{
  const {normalizeBattleCatalog}=await import('../scripts/battle-catalog.mjs');
  const {battleCatalogPage}=await import('../src/assets/battle-catalog.js');
  const {selectBattleTeamTab}=await import('../src/assets/battle-evolution.js');
  const dex={species:{MACHOP:s([['MACHOKE','Level','28']]),
    MACHOKE:s([['MACHAMP','Trade',''],['MACHAMP','Item','LINKINGCORD']]),MACHAMP:s(),
    DROWZEE:s([['HYPNO','Level','26']]),HYPNO:s()}};
  const viewModel={byId:new Map([['MACHOP',{id:'MACHOP',name:'Machop',number:66}],
    ['DROWZEE',{id:'DROWZEE',name:'Drowzee',number:96}],['MACHAMP',{id:'MACHAMP',name:'Machamp',number:68}],
    ['HYPNO',{id:'HYPNO',name:'Hypno',number:97}]])};
  const catalog=normalizeBattleCatalog({
    regular:{trainers:[]},story:{masters:[],bosses:[]},hoenn:{trainers:[]},johto:{trainers:[]},
    kantoPower:{region:'KANTO',full_power_offset:100,teams:[]},
    kanto:{locations:[{id:'kanto-cerulean-city',name:'Cerulean City'}],trainers:[{
      id:'kanto-rocket-cerulean-house',name:'Grunt (Cerulean)',location:'kanto-cerulean-city',
      role:'Equipe Rocket',leader:false,variants:[{starter:null,team:[{species:'MACHOP',level:17},{species:'DROWZEE',level:17}]}]
    }]}
  });
  const html=battleCatalogPage(catalog,{url:'/chefes?regiao=kanto',kind:'boss',model:viewModel});
  assert.match(html,/Grunt \(Cerulean\)/);
  assert.match(html,/Machop[\s\S]*Drowzee/);
  const id=html.match(/data-team-tabs="([^"]+)"/)[1];
  const out=new Map(['base','nivel','evolucoes'].map(key=>[id+'-panel-'+key,{}]));
  const tabs=['base','nivel','evolucoes'].map(key=>({dataset:{teamTab:key},active:false,
    getAttribute(name){return name==='aria-controls'?id+'-panel-'+key:this.active;},
    setAttribute(_,v){this.active=v==='true';},closest(){return root;}}));
  const root={dataset:{teamTabs:id},isConnected:true,closest(){return null;},
    querySelectorAll(){return tabs;},querySelector(q){return q.startsWith('#')?out.get(q.slice(1)):tabs.find(x=>x.active);}};
  await selectBattleTeamTab(tabs[1],viewModel,async()=>dex);
  const view=out.get(id+'-panel-nivel').innerHTML;
  for (const level of [35,45]) {
    assert.match(view,new RegExp('68\\.png[^>]*><strong>Machamp[\\s\\S]*?Nv\\. '+level));
    assert.match(view,new RegExp('97\\.png[^>]*><strong>Hypno[\\s\\S]*?Nv\\. '+level));
  }
  assert.doesNotMatch(view,/time autoral deste confronto não evolui/);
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

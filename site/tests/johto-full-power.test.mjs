import {readFile} from 'node:fs/promises';
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {battleCatalogPage,applicableDifficulties} from '../src/assets/battle-catalog.js';
import {decodeBattlePlanning,plannedRowsFor,johtoFullPowerLabel} from '../src/assets/battle-planning.js';

const read=async name=>JSON.parse(await readFile(new URL('../public/data/'+name+'.json',import.meta.url)));
const original=await read('planned-battles-johto');
const planning=decodeBattlePlanning(original,'JOHTO');
const expected=[
  ['Falkner','gym',712,48,56,'PIDGEOT',56],
  ['Bugsy','gym',713,48,56,'VESPIQUEN',52],
  ['Whitney','gym',714,50,58,'MILTANK',58],
  ['Morty','gym',715,52,57,'GENGAR',57],
  ['Chuck','gym',718,52,60,'POLIWRATH',60],
  ['Jasmine','gym',717,50,62,'STEELIX',62],
  ['Pryce','gym',716,52,60,'MAMOSWINE',60],
  ['Clair','gym',719,52,60,'DRAGONITE',60],
  ['Will','elite',702,58,62,'XATU',62],
  ['Koga','elite',703,60,64,'SWALOT',62],
  ['Bruno','elite',704,61,64,'LUCARIO',64],
  ['Karen','elite',705,62,64,'UMBREON',64],
  ['Lance','champion',701,68,75,'DRAGONITE',75]
];
const pilot=await read('johto-pilot');
const falkner={
  id:'johto:7-falkner',region:'JOHTO',name:'Falkner',area:'Ginásio de Violet',role:'gym',origin:'johto-pilot',
  variants:pilot.trainers.find(t=>t.name==='Falkner').teams.map(t=>({
    label:t.label,kind:'first',levelPolicy:'campaign',
    difficulty:t.label==='Master'?['master']:['beginner','intermediate','advanced'],
    team:t.pokemon.map(([species,level])=>({species,level}))
  }))
};
const data={rows:[falkner],regions:[{id:'JOHTO',name:'Johto'},{id:'KANTO',name:'Kanto'}],notices:[]};

test('identifies the 13 exact HGSS postgame records (not Kanto roles, first battles or story doubles)',()=>{
  const full=planning.records.flatMap(r=>r.variants.filter(v=>v.kind==='rematch').map(v=>[r,v]));
  assert.equal(full.length,13);
  for(const [name,role,id,min,max,species,level] of expected){
    const [[row,v],...other]=full.filter(([r])=>r.name===name&&r.role===role);
    assert.equal(other.length,0);
    assert.equal(v.label,johtoFullPowerLabel);
    assert.equal(v.referenceTrainerId,id);
    assert.equal(v.levelPolicy,'historical-reference');
    assert.equal(v.team.length,6);
    assert.equal(Math.min(...v.team.map(s=>s.level)),min);
    assert.equal(Math.max(...v.team.map(s=>s.level)),max);
    assert.deepEqual([v.team.at(-1).species,v.team.at(-1).level],[species,level]);
    assert.deepEqual(applicableDifficulties(v),[]);
    assert.ok(v.team.every(p=>p.reference));
    assert.match(v.source,/github\.com\/pret\/pokeheartgold\/blob\/[0-9a-f]{40}\//);
    assert.equal(row.region,'JOHTO');
  }
  const incorrect=structuredClone(original);
  const lance=incorrect.rows.find(r=>r[8]==='Registro hgss-701');
  lance[8]='Registro hgss-733';
  assert.equal(decodeBattlePlanning(incorrect,'JOHTO').records.flatMap(r=>r.variants).filter(v=>v.kind==='rematch').length,12);
  const foreign=decodeBattlePlanning({...original,region:'KANTO'},'KANTO');
  assert.ok(foreign.records.every(r=>r.variants.every(v=>v.kind!=='rematch')));
});

test('Chefs joins Falkner’s historical Full Power to the Blue card without overwriting Normal or Master',()=>{
  const html=battleCatalogPage(data,{url:'/chefes?regiao=johto',kind:'boss',planning});
  assert.equal((html.match(/2º time · Full Power/g)||[]).length,8);
  assert.equal((html.match(/>Falkner<\/h[23]>/g)||[]).length,1);
  assert.match(html,/Falkner<\/h2>.*?>Normal<span>.*?>Master<span>.*?2º time · Full Power<span>Nível na referência 48–56/);
  assert.equal((html.match(/Não confirmado no Blue/g)||[]).length,8);
  assert.match(html,/Nível na referência 50–62/);
  assert.match(html,/Dojo de Saffron/);
  assert.equal(falkner.variants.length,2);
  const bugsy=plannedRowsFor(data.rows,planning,'boss','JOHTO').find(r=>r.name==='Bugsy');
  assert.equal(bugsy.area,'Ginásio de Azalea');
  assert.equal(bugsy.variants.filter(v=>v.kind==='rematch').length,1);
  const postponed=battleCatalogPage(data,{url:'/chefes?regiao=johto',kind:'boss',planning:{error:true,records:[]}});
  assert.match(postponed,/>Falkner<\/h2>/);
  assert.doesNotMatch(postponed,/Full Power/);
});

test('Liga shows four Elite Four rematches and Lance, no Blue simulator and no Kanto leakage',()=>{
  const html=battleCatalogPage(data,{url:'/liga?regiao=johto',kind:'league',planning});
  assert.equal((html.match(/2º time · Full Power/g)||[]).length,5);
  assert.equal((html.match(/Não confirmado no Blue/g)||[]).length,5);
  for(const name of ['Will','Koga','Bruno','Karen','Lance'])assert.match(html,new RegExp('>'+name+'</h3>'));
  assert.match(html,/Primeiro desafio da Liga/);
  assert.match(html,/Nível na referência 68–75/);
  assert.doesNotMatch(html,/data-battle-percent|Calcular níveis desta ficha/);
  assert.doesNotMatch(battleCatalogPage(data,{url:'/liga?regiao=kanto',kind:'league',planning}),/Full Power|>Lance<\/h3>/);
});

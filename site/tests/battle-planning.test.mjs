import {readFile} from 'node:fs/promises';
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {battleCatalogPage,battleCatalogRegion} from '../src/assets/battle-catalog.js';
import {decodeBattlePlanning,loadBattlePlanning,plannedRowsFor} from '../src/assets/battle-planning.js';

const files=('KANTO JOHTO HOENN SINNOH UNOVA KALOS ALOLA GALAR HISUI PALDEA').split(' ');
const by=new Map();
for(const region of files){
  const d=JSON.parse(await readFile(new URL('../public/data/planned-battles-'+region.toLowerCase()+'.json',import.meta.url)));
  by.set(region,decodeBattlePlanning(d,region));
}
const native={id:'native',region:'KANTO',name:'Brock',area:'Pewter',role:'gym',origin:'kanto-pbs',variants:[
  {label:'Equipe-base',levelPolicy:'campaign',team:[{species:'GEODUDE',level:12},{species:'ONIX',level:14}]}]};
const data={rows:[native],regions:[{id:'KANTO',name:'Kanto'}],notices:files.filter(r=>r!=='KANTO').map(r=>({id:r,name:r,href:'/status-implementacao'}))};
const input={schema:1,region:'KANTO',sources:[['FRLG','https://example.org/primary']],rows:[
  ['Brock','Pewter','gym',0,[['Geodude',12],['Onix',14]],'Equipe de referência'],
  ['Brock','Pewter','gym',0,[['Onix',45]],'Revanche de referência'],
  ['Brock','Pewter','gym',0,[['Onix',50]],'Outra edição'],
  ['Ana','Rota 1','trainer',0,[['Onix',9]]]
]};
test('pinned factual files reach Paldea and preserve editions, role and fixed reference levels',()=>{
  assert.ok([...by.values()].reduce((n,b)=>n+b.records.length,0)>3000);
  for(const [region,b] of by){
    assert.ok(b.records.length>0,region);
    assert.ok(b.records.every(x=>x.region===region&&x.planning&&x.variants.every(v=>v.levelPolicy==='historical-reference')));
  }
  assert.ok(by.get('PALDEA').records.some(x=>x.name==='Geeta'&&x.variants.length));
  assert.ok(by.get('GALAR').records.some(x=>x.roleLabel.includes('Copa')));
});
test('exact native team is not relabeled; future alternatives group by identified opponent',()=>{
  const bundle=decodeBattlePlanning(input,'KANTO');
  const [g]=plannedRowsFor(data.rows,bundle,'boss','KANTO');
  assert.deepEqual(g.variants.map(v=>v.team[0].level),[45,50]);
  assert.equal(plannedRowsFor(data.rows,bundle,'trainer','KANTO').length,1);
  const page=battleCatalogPage(data,{url:'/chefes',kind:'boss',planning:bundle});
  assert.equal((page.match(/class="battle-not-implemented"/g)??[]).length,1);
  assert.match(page,/Nível na referência 45/);
  assert.match(page,/Nível-base 12–14/);
  assert.match(page,/Calcular níveis desta ficha/);  // native only
  assert.match(page,/Pesquisa e plano de implementação/);
  assert.doesNotMatch(page,/data-battle-filters/);
});
test('Sinnoh and Paldea references are deliberate, no Blue forecast and no manufactured Ligues',()=>{
  for(const region of ['SINNOH','PALDEA']){
    const url='/liga?regiao='+region.toLowerCase();
    assert.equal(battleCatalogRegion(data,url,'league'),region);
    const page=battleCatalogPage(data,{url,kind:'league',planning:by.get(region)});
    assert.match(page,/Não implementado/);
    assert.match(page,/Nível na referência/);
    assert.doesNotMatch(page,/data-battle-percent|Calcular níveis desta ficha/);
  }
  assert.throws(()=>decodeBattlePlanning({...input,sources:[['x','javascript:1']]},'KANTO'));
  assert.throws(()=>decodeBattlePlanning(input,'JOHTO'));
});
test('load only selected regional data; network failure is recoverable without hiding native rows',async()=>{
  const urls=[];
  const f=async path=>{
    urls.push(path);
    return urls.length===1?{ok:false}:{ok:true,json:async()=>input};
  };
  const failure=await loadBattlePlanning('KANTO',f);
  assert.equal(failure.error,true);
  assert.match(battleCatalogPage(data,{url:'/chefes',kind:'boss',planning:failure}),/O catálogo Blue continua disponível/);
  const ok=await loadBattlePlanning('KANTO',f);
  assert.equal(ok.records.length,4);
  await loadBattlePlanning('KANTO',f);
  await loadBattlePlanning('DECADES',f);
  assert.deepEqual(urls,['/data/planned-battles-kanto.json','/data/planned-battles-kanto.json']);
});

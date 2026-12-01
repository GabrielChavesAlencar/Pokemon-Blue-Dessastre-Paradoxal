import assert from 'node:assert/strict';
import {test} from 'node:test';
import {fileURLToPath} from 'node:url';
import {generateBattleCatalog} from '../scripts/battle-catalog.mjs';
import {applicableDifficulties,battleCatalogPage,battleCatalogRows,projectedBattleLevel,loadBattleCatalog,updateBattleLevel} from '../src/assets/battle-catalog.js';

const catalog=await generateBattleCatalog(fileURLToPath(new URL('../',import.meta.url)));
const row=(name,region)=>catalog.rows.find(x=>x.name===name&&x.region===region);
const model={byId:new Map([
  ['BOLTUND',{name:'Boltund',id:'BOLTUND',number:836}],
  ['NIDORANFE',{name:'Nidoran♀',id:'NIDORANFE',number:29}],
  ['RAICHU',{name:'Raichu',id:'RAICHU',number:26}],
  ['RAICHU,1',{name:'Raichu de Alola',base:'RAICHU',id:'RAICHU,1',form:1,sprite:'/assets/form-raichu.png'}]
])};

test('source catalogs are all represented, with unique IDs and explicit gaps',()=>{
  assert.equal(catalog.rows.length,catalog.regions.reduce((n,r)=>n+r.count,0));
  assert.deepEqual(catalog.regions.map(r=>r.id),['DECADES','KANTO','JOHTO','HOENN']);
  assert.equal(new Set(catalog.rows.map(x=>x.id)).size,catalog.rows.length);
  assert.ok(catalog.notices.some(r=>r.id==='SINNOH'));
  assert.equal(battleCatalogRows(catalog,'trainer','SINNOH').length,0);
});
test('Kanto 2nd teams are contract-backed and independent from difficulty',()=>{
  const pick=kind=>battleCatalogRows(catalog,kind,'KANTO').map(r=>[r,r.variants.filter(v=>v.kind==='rematch')]).filter(([,v])=>v.length);
  const bosses=pick('boss'),league=pick('league');
  assert.equal(bosses.length,8);assert.equal(league.length,5);
  assert.equal(league.find(([r])=>r.role==='champion')[1].length,3);
  assert.equal(league.flatMap(([,v])=>v).length,7);
  assert.ok([...bosses,...league].every(([,v])=>v.every(x=>x.sourceGame)));
  assert.ok(battleCatalogRows(catalog,'league','HOENN').every(r=>!r.variants.some(v=>v.kind==='rematch')));
});
test('Johto Master is a difficulty, not a 2nd team or rematch',()=>{
  const falkner=row('Falkner','JOHTO');
  const normal=falkner.variants.find(v=>v.label==='Normal'),master=falkner.variants.find(v=>v.label==='Master');
  assert.equal(normal.team.length,2);assert.equal(master.team.length,4);
  assert.deepEqual(applicableDifficulties(normal).map(m=>m.id),['beginner','intermediate','advanced']);
  assert.deepEqual(applicableDifficulties(master).map(m=>m.id),['master']);
  assert.ok(falkner.variants.every(v=>v.kind!=='rematch'));
  assert.deepEqual(applicableDifficulties({levelPolicy:'not-proven'}),[]);
  assert.equal(projectedBattleLevel(70,50),35);
  assert.equal(projectedBattleLevel(90,81),72);
  assert.equal(projectedBattleLevel(70,1),1);
  assert.equal(projectedBattleLevel(90,101),null);
  assert.equal(projectedBattleLevel(90,''),null);
});
test('all three routes remove the shared filter; old filter parameters never hide variants',()=>{
  for(const [kind,path] of [['trainer','/treinadores'],['boss','/chefes'],['league','/liga']]){
    const normal=battleCatalogPage(catalog,{url:path+'?regiao=kanto',kind,model});
    const stale=battleCatalogPage(catalog,{url:path+'?regiao=kanto&team=rematch&min=88&difficulty=master&role=champion&q=not-here',kind,model});
    assert.equal(stale,normal);
    assert.doesNotMatch(normal,/<form|Aplicar filtros|data-battle-filters/);
    assert.match(normal,/battle-pokemon-image/);
    assert.match(normal,/data-battle-percent="70"/);
    assert.match(normal,/2º time · Full Power/);
  }
  const league=battleCatalogPage(catalog,{url:'/liga?region=KANTO&player=80',kind:'league',model});
  assert.match(league,/Nv\. 56 · 70%/);assert.match(league,/Nv\. 72 · 90%/);
  assert.match(league,/Inicial escolhido/);
});
test('renders a sprite for each slot, explicit form art and case-insensitive species aliases',()=>{
  const basis=row('Brock','KANTO');
  const data={...catalog,rows:[{...basis,variants:[{...basis.variants[0],team:[
    {species:'BOLTUND',level:12},{species:'NIDORANfE',level:14},{species:'RAICHU',form:1,level:11},
    {species:'RAICHU',form:99,level:30}
  ]}]}]};
  const html=battleCatalogPage(data,{url:'/chefes',kind:'boss',model});
  assert.equal((html.match(/class="battle-pokemon-image"/g)||[]).length,4);
  assert.match(html,/\/836\.png/);assert.match(html,/\/29\.png/);assert.match(html,/\/assets\/form-raichu\.png/);
  assert.match(html,/Forma 99 · imagem-base/);
  assert.match(html,/Nível-base 11–30/);
});
test('changing one card recalculates both level tiers without changing variants',()=>{
  const ticks=[{dataset:{battlePercent:'70'}},{dataset:{battlePercent:'90'}}];
  const link={dataset:{battlePreview:'master',battlePath:'/treinadores/ben'}};
  const box={querySelectorAll:s=>s==='[data-battle-percent]'?ticks:[link]};
  const input={value:'83',closest:s=>s==='.battle-catalog-card'?box:null};
  updateBattleLevel(input);
  assert.deepEqual(ticks.map(t=>t.textContent),['Nv. 58 · 70%','Nv. 74 · 90%']);
  assert.equal(link.href,'/treinadores/ben?modo=master&nivel=83');
  input.value='';updateBattleLevel(input);
  assert.equal(ticks[0].textContent,'70% do seu maior nível');
});
test('catalog fetch recovers from failures and escapes data',async()=>{
  const data={...catalog,rows:[{...catalog.rows[0],name:'<script>'}]};
  const html=battleCatalogPage(data,{url:'/treinadores?regiao=decades',model});
  assert.doesNotMatch(html,/<script>/);
  assert.match(html,/&lt;script&gt;/);
  let calls=0;
  const fetcher=async()=>++calls===1?{ok:false}:{ok:true,json:async()=>catalog};
  await assert.rejects(loadBattleCatalog(fetcher));
  assert.equal((await loadBattleCatalog(fetcher)).rows.length,catalog.rows.length);
  await loadBattleCatalog(fetcher);
  assert.equal(calls,2);
});

test('each battle route separates regions, selects one and preserves regional paging',()=>{
  for(const [kind,path] of [['trainer','/treinadores'],['boss','/chefes'],['league','/liga']]){
    const kanto=battleCatalogPage(catalog,{url:path,kind,model});
    assert.match(kanto,/aria-current="page">Kanto<\/a>/);
    assert.match(kanto,/id="battle-region-heading">Kanto<\/h2>/);
    for(const region of ['johto','hoenn','sinnoh','unova','kalos','decades'])
      assert.ok(kanto.includes('href="'+path+'?regiao='+region+'"'));
    assert.doesNotMatch(kanto,/<form|class="battle-filters"/);
    const hoenn=battleCatalogPage(catalog,{url:path+'?regiao=hoenn',kind,model});
    assert.match(hoenn,/aria-current="page">Hoenn<\/a>/);
    assert.match(hoenn,/id="battle-region-heading">Hoenn<\/h2>/);
    assert.doesNotMatch(hoenn,/>Brock<|>Lorelei</);
    const sinnoh=battleCatalogPage(catalog,{url:path+'?regiao=sinnoh',kind,model});
    const tab={trainer:'treinadores',boss:'ginasios',league:'liga'}[kind];
    assert.ok(sinnoh.includes('href="/sinnoh?aba='+tab+'"'));
    assert.match(sinnoh,/id="battle-region-heading">Sinnoh<\/h2>/);
    assert.doesNotMatch(sinnoh,/class="panel battle-catalog-card"/);
  }
  const page=battleCatalogPage(catalog,{url:'/treinadores?region=DECADES&page=2',model});
  assert.match(page,/href="\/treinadores\?regiao=decades&amp;page=3"/);
  assert.match(page,/aria-current="page">Decades<\/a>/);
});

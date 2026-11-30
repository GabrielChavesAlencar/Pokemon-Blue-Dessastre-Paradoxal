import assert from 'node:assert/strict';
import {test} from 'node:test';
import {fileURLToPath} from 'node:url';
import {generateBattleCatalog} from '../scripts/battle-catalog.mjs';
import {battleCatalogPage,filterBattleCatalog,readBattleFilters,loadBattleCatalog} from '../src/assets/battle-catalog.js';

const catalog=await generateBattleCatalog(fileURLToPath(new URL('../',import.meta.url)));
const filtered=(params,kind='trainer')=>filterBattleCatalog(catalog,readBattleFilters(new URLSearchParams(params)),kind);

test('source catalogs are all represented, with unique IDs and explicit gaps',()=>{
  assert.equal(catalog.rows.length,catalog.regions.reduce((n,r)=>n+r.count,0));
  assert.deepEqual(catalog.regions.map(r=>r.id),['DECADES','KANTO','JOHTO','HOENN']);
  assert.ok(catalog.regions.every(r=>r.count>0));
  assert.equal(new Set(catalog.rows.map(x=>x.id)).size,catalog.rows.length);
  assert.ok(catalog.notices.some(r=>r.id==='SINNOH'));
  assert.equal(filtered('region=SINNOH').length,0);
});
test('Kanto 2nd teams are contract-backed and independent from difficulty',()=>{
  const bosses=filtered('regiao=kanto&team=rematch','boss');
  assert.equal(bosses.length,8);
  const league=filtered('region=KANTO&team=rematch','league');
  assert.equal(league.length,5);
  assert.equal(league.find(r=>r.role==='champion').variants.length,3);
  assert.equal(league.flatMap(r=>r.variants).length,7);
  assert.ok([...bosses,...league].every(r=>r.variants.every(v=>v.sourceGame&&v.kind==='rematch')));
  assert.equal(filtered('region=HOENN&team=rematch','league').length,0);
});
test('Johto Master is a difficulty, not a 2nd team or revenge',()=>{
  const [master]=filtered('region=JOHTO&q=falkner&difficulty=master&player=50&min=45&max=45');
  assert.equal(master.variants[0].team.length,4);
  assert.equal(master.variants[0].label,'Master');
  assert.equal(master.hasRematch,false);
  const [normal]=filtered('region=JOHTO&q=falkner&difficulty=beginner&player=50&min=35&max=35');
  assert.equal(normal.variants[0].team.length,2);
  assert.equal(normal.variants[0].label,'Normal');
  assert.equal(filtered('region=JOHTO&q=falkner&difficulty=master&player=50&min=44&max=44').length,0);
});
test('region, roles, team label, accents, sort-free level range and no invented data',()=>{
  assert.ok(filtered('role=champion','league').some(x=>x.name.includes('Wallace')));
  assert.equal(filtered('q=campeao&region=HOENN','league').length,1);
  const [brock]=filtered('q=brock&region=KANTO&role=gym&min=14&max=12');
  assert.equal(brock.variants.length,1);
  assert.equal(brock.variants[0].kind,'first');
  assert.equal(filtered('q=danny&difficulty=master&player=77').length,0);
});
test('renders meaningful, escaped GET and range results, with recoverable fetch failures',async()=>{
  const html=battleCatalogPage(catalog,{url:'/liga?region=KANTO&team=rematch&player=80&difficulty=master',kind:'league'});
  assert.match(html,/data-battle-filters/);
  assert.match(html,/method="get" action="\/liga"/);
  assert.match(html,/Nível calculado 72/);
  assert.match(html,/2º time · Full Power/);
  const untrusted=battleCatalogPage(catalog,{url:'/treinadores?q=%22%3E%3Cscript%3E',kind:'trainer'});
  assert.doesNotMatch(untrusted,/<script>/);
  assert.match(untrusted,/&lt;script&gt;/);
  let calls=0;
  const fetcher=async()=>++calls===1?{ok:false}:{ok:true,json:async()=>catalog};
  await assert.rejects(loadBattleCatalog(fetcher));
  assert.equal((await loadBattleCatalog(fetcher)).rows.length,catalog.rows.length);
  await loadBattleCatalog(fetcher);
  assert.equal(calls,2);
});

import {readFile} from 'node:fs/promises';
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {battleCatalogPage,applicableDifficulties} from '../src/assets/battle-catalog.js';
import {decodeBattlePlanning,plannedRowsFor,regionalPhaseList} from '../src/assets/battle-planning.js';
const regions=['HOENN','SINNOH','UNOVA','KALOS','ALOLA','GALAR','PALDEA','HISUI'];
const raw=async file=>JSON.parse(await readFile(new URL('../public/data/'+file+'.json',import.meta.url)));
const data={rows:[],regions:regions.map(id=>({id,name:id})),notices:[]};
const by=new Map(await Promise.all(regions.map(async r=>[r,decodeBattlePlanning(await raw('planned-battles-'+r.toLowerCase()),r)])));
const all=region=>by.get(region).records.filter(r=>regionalPhaseList(r).length);
const counts=region=>all(region).reduce((map,r)=>{for(const v of regionalPhaseList(r))map[v.kind]=(map[v.kind]??0)+1;return map;},{});
const groups=(region,kind,native=[])=>plannedRowsFor(native,by.get(region),kind,region);
const row=(region,kind,name,role)=>groups(region,kind).find(r=>r.name===name&&(!role||r.role===role));
const site=(region,kind,query='',catalog=data)=>battleCatalogPage(catalog,{
  kind,url:(kind==='boss'?'/chefes':'/liga')+'?regiao='+region.toLowerCase()+query,planning:by.get(region)});

test('all eight regions expose sourced, non-Blue endgame variants with edition and fixed reference policy',()=>{
  const expected={
    HOENN:{rematch:13},SINNOH:{rematch:13},UNOVA:{challenge:1,rematch:9,tournament:13},
    KALOS:{rematch:21},ALOLA:{rematch:10,'title-defense':32},GALAR:{rematch:24,tournament:69},
    PALDEA:{rematch:13,tournament:5,challenge:12},HISUI:{challenge:29,rematch:8}
  };
  for(const region of regions){
    assert.deepEqual(counts(region),expected[region],region);
    for(const row of all(region))for(const v of regionalPhaseList(row)){
      assert.equal(v.levelPolicy,'historical-reference');
      assert.ok(v.source?.startsWith('https://')&&v.sourceGame);
      assert.ok(v.team.length&&v.team.every(p=>p.reference));
      assert.deepEqual(applicableDifficulties(v),[]);
    }
    for(const kind of ['boss','league']){
      if(region==='HISUI'&&kind==='league')continue;
      const page=site(region,kind,'&fase=pos-jogo');
      assert.match(page,/Full Power e pós-jogo/);
      assert.match(page,/Não confirmado no Blue/);
      assert.doesNotMatch(page,/Calcular níveis desta ficha|data-battle-percent/);
    }
  }
});
test('Hoenn co-locates original alternatives with existing Blue leader without changing it, and never invents Wallace II',()=>{
  const n={region:'HOENN',id:'hoenn:pilot-roxanne',name:'Roxanne',area:'Ginásio de Rustboro',role:'gym',origin:'hoenn-pilot',variants:[
    {label:'Equipe original Blue',kind:'first',levelPolicy:'campaign',team:[{species:'GEODUDE',level:15}]}]};
  const local={...data,rows:[n]};
  const page=site('HOENN','boss','&fase=pos-jogo',local);
  assert.equal((page.match(/>Roxanne<\/h[23]>/g)||[]).length,1);
  assert.match(page,/>Roxanne<\/h2>.*?Equipe original Blue.*?Última revanche em Emerald/);
  assert.match(page,/Nível na referência 47–52/);
  assert.equal(n.variants.length,1);
  assert.match(site('HOENN','league','&fase=pos-jogo'),/Steven Stone.*?Liga após o Episódio Delta/);
  assert.ok(!all('HOENN').some(r=>r.name.includes('Wallace')));
});
test('Sinnoh, Unova and Kalos preserve the real distinction between same boss, pool, venue and generation',()=>{
  assert.match(site('SINNOH','boss','&fase=pos-jogo'),/Battleground/);
  assert.match(site('SINNOH','league','&fase=pos-jogo'),/Cynthia.*?74–78/);
  const chili=regionalPhaseList(row('UNOVA','boss','Chili'))[0];
  assert.equal(chili.pool,true);
  assert.equal(chili.sourceGame,'Pokémon Black 2 / White 2');
  assert.equal(chili.team.length,6);
  assert.ok(chili.team.every(p=>p.level===50));
  assert.ok(!regionalPhaseList(row('UNOVA','boss','Iris')).length);
  assert.equal(regionalPhaseList(row('UNOVA','league','Iris'))[0].team.at(-1).level,78);
  assert.ok(regionalPhaseList(row('UNOVA','league','Alder')).every(v=>v.kind==='challenge'));
  assert.deepEqual(regionalPhaseList(row('KALOS','boss','Viola')).map(v=>v.team[0].level),[40,50]);
  assert.ok(regionalPhaseList(row('KALOS','league','Diantha'))[0].label.includes('Château'));
});
test('Alola shows only real E4 as such, with title defenders and first challengers labeled independently',()=>{
  const leagues=groups('ALOLA','league');
  assert.deepEqual(leagues.filter(r=>r.role==='elite').map(r=>r.name).sort(),['Acerola','Hala','Kahili','Molayne','Olivia']);
  assert.equal(row('ALOLA','league','Hau','title-finalist').variants.length,3);
  assert.equal(row('ALOLA','league','Hau','title-defense').variants.length,6);
  assert.ok(!leagues.some(r=>r.role==='champion'));
  assert.deepEqual(groups('ALOLA','boss').filter(r=>r.role==='kahuna').map(r=>r.name).sort(),['Hala','Hapu','Nanu','Olivia']);
  assert.equal(regionalPhaseList(row('ALOLA','boss','Nanu')).length,1);
  assert.match(site('ALOLA','boss','&fase=pos-jogo'),/Nanu/);
});
test('Galar keeps regional versions, major tournament categories and both panels discoverable',()=>{
  assert.ok(groups('GALAR','league').every(r=>r.role!=='elite'));
  assert.equal(regionalPhaseList(row('GALAR','league','Milo','cup')).length,4);
  assert.ok(regionalPhaseList(row('GALAR','league','Milo','cup')).some(v=>v.team.at(-1).species==='APPLETUN'&&v.team.at(-1).level===74));
  assert.ok(regionalPhaseList(row('GALAR','boss','Opal')).every(v=>v.kind==='tournament'&&v.team.length===3));
  assert.ok(regionalPhaseList(row('GALAR','league','Hop','cup')).every(v=>!v.label.includes('reforçada')));
  assert.ok(regionalPhaseList(row('GALAR','league','Cher','cup')).every(v=>v.kind==='tournament'&&!v.label.startsWith('2º time')));
  assert.match(site('GALAR','league','&fase=pos-jogo'),/page=2&amp;fase=pos-jogo/);
  assert.match(site('GALAR','league','&fase=pos-jogo&page=2'),/Torneio das Estrelas \(duplas\)/);
  assert.match(site('GALAR','league','&fase=pos-jogo&page=2'),/Página 2 de 2/);
});
test('Paldea keeps Larry and the Indigo Disk roles separate; Hisui has no synthetic League',()=>{
  const gym=regionalPhaseList(row('PALDEA','boss','Larry'));
  const league=regionalPhaseList(row('PALDEA','league','Larry'));
  assert.equal(gym.length,1);assert.equal(league.length,1);
  assert.equal(gym[0].kind,'rematch');assert.equal(league[0].kind,'challenge');
  assert.equal(league[0].team.at(-1).level,83);
  assert.equal(regionalPhaseList(row('PALDEA','league','Lacey'))[0].team.at(-1).level,85);
  assert.equal(regionalPhaseList(row('PALDEA','league','Kieran'))[0].team.at(-1).level,87);
  assert.equal(groups('HISUI','league').length,0);
  assert.doesNotMatch(site('HISUI','league','&fase=pos-jogo'),/Full Power|Elite Four de Hisui/);
  assert.equal(regionalPhaseList(row('HISUI','boss','Kleavor'))[0].team[0].level,70);
  assert.equal(regionalPhaseList(row('HISUI','boss','Dialga'))[0].team[0].level,85);
  assert.ok(regionalPhaseList(row('HISUI','boss','Volo')).every(v=>v.kind==='challenge'));
});

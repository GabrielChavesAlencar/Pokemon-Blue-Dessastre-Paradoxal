import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {makeRegionalLocations} from '../scripts/regional-location-catalog.mjs';
import {regionalLocationPage,filterRegionalLocations} from '../src/assets/regional-locations.js';
import {regionalPokemonLocations,regionalPokemonPanel} from '../src/assets/pokedex-regional.js';

const area=(id,name,status='planned')=>({id,name,island:'Melemele',status,note:'Claro.',evidence:[]});
const areas=[area('rota-1','Rota 1'),area('lab','Laboratório'),area('stony-shore','Pedras')];
const alola={schema:1,areas,islands:['Melemele'],references:[],projectCount:areas.length,edition:'Sun'};
const inputs={alola,
  kanto:{locations:[]},johto:{locations:[]},johtoPreview:{locations:[]},hoenn:{locations:[]},
  sinnoh:{areas:[]},unova:{areas:[]},unovaGift:{events:[]},kalos:{areas:[]}};
const base={id:'RATTATA',name:'Rattata',number:19};
const model={byId:new Map([['RATTATA',base],['RATTATA_1',{...base,encounterForm:1}]]),
  catalog:{species:[base],encounterForms:{RATTATA_1:{base:'RATTATA',form:1,name:'Alolan'}}}};
const p={number:19,name:'Alolan Rattata',variant:true};
const original={sources:[{label:'Arquivo original',url:'https://github.com/cristobalmitchell/pokedex/blob/main/data/encounters.csv'}],
  groups:[{label:'Grama e solo',editions:['Ultra Moon'],species:[p]}]};
const withData=(records={'rota-1':original,lab:null})=>makeRegionalLocations({...inputs,
  originals:{schema:1,regions:{alola:records}}});

test('original references are searchable but never promoted to the Blue encounter table',()=>{
  const atlas=withData(),rows=atlas.regions.alola.areas;
  assert.deepEqual(rows[0].methods,[]);
  assert.deepEqual(rows[0].references,[]);
  assert.deepEqual(rows.map(a=>a.originalEncounterState),['reference','not-applicable','unverified']);
  assert.deepEqual(filterRegionalLocations(rows,model,{q:'Rattata',kind:'originais'}).map(a=>a.id),['rota-1']);
  assert.equal(filterRegionalLocations(rows,model,{kind:'tabelas'}).length,0);
  assert.equal(filterRegionalLocations(rows,model,{kind:'referencias'}).length,1);
});

test('a location keeps source notes, edition and exact form without showing a fake spawn rate',()=>{
  const atlas=withData();
  const detail=id=>regionalLocationPage(atlas,'alola',model,new URLSearchParams({area:id}));
  assert.match(detail('rota-1'),/nos jogos originais/);
  assert.match(detail('rota-1'),/não confirmada no Blue/);
  assert.match(detail('rota-1'),/Ultra Moon/);
  assert.match(detail('rota-1'),/Alolan Rattata/);
  assert.match(detail('rota-1'),/\/pokedex\/RATTATA\?forma=1/);
  assert.doesNotMatch(detail('rota-1'),/Chance dentro da tabela/);
  assert.match(detail('lab'),/Não se aplica a encontros selvagens/);
  assert.match(detail('stony-shore'),/não há referência de encontros selvagens verificada/);
});

test('the Pokédex distinguishes regional form and ordinary species',()=>{
  const atlas=withData();
  assert.equal(regionalPokemonLocations(atlas,model,'RATTATA',0).length,0);
  assert.equal(regionalPokemonLocations(atlas,model,'RATTATA',1).length,1);
  assert.match(regionalPokemonPanel(atlas,model,'RATTATA',1),/No jogo original · não confirmado no Blue/);
});

test('the compiler rejects cross-area typos and unapproved original reference links',()=>{
  assert.throws(()=>withData({stealing:original}),/Unknown original encounter/);
  assert.throws(()=>withData({'rota-1':{...original,sources:[{label:'X',url:'javascript:alert(1)'}]}}),/Invalid original encounters/);
});

const read=rel=>readFile(new URL(rel,import.meta.url),'utf8').then(JSON.parse);
test('audited atlas data only attaches to exact known cards, without modifying their statuses',async()=>{
  for(const region of ['alola','galar','paldea','hisui']){
    const [source,records]=await Promise.all([
      read('../public/data/'+region+'-atlas.json'),read('../data/original-encounters/'+region+'.json')
    ]);
    const a=makeRegionalLocations({...inputs,[region]:source,originals:{schema:1,regions:{[region]:records}}}).regions[region];
    assert.equal(a.areas.length,source.areas.length);
    for(let i=0;i<a.areas.length;i++){
      const card=a.areas[i];
      assert.equal(card.status,source.areas[i].status);
      assert.equal(card.methods.length,0);
      assert.equal(card.originalEncounterState,records[source.areas[i].id]===null?'not-applicable':
        records[source.areas[i].id]?'reference':'unverified');
    }
    assert.ok(a.areas.filter(row=>row.originalEncounters).length>15,region);
    assert.ok(a.areas.some(row=>row.originalEncounterState==='not-applicable'),region);
    if(region==='alola'||region==='galar'){
      for(let i=1;i<=(region==='alola'?17:10);i++)
        assert.ok(a.areas.find(row=>row.id==='rota-'+i)?.originalEncounters,region+' Rota '+i);
    }
    if(region==='hisui')assert.equal(a.planLabel,'Em planejamento');
  }
});

test('two explicit Blue preview tables are independently validated and labeled',async()=>{
  const bluePreviews=await read('../data/blue-atlas-preview-encounters.json');
  const galar={schema:1,areas:[{...areas[0]}],islands:['Melemele'],references:[],projectCount:1};
  const atlas=makeRegionalLocations({...inputs,galar,bluePreviews,
    originals:{schema:1,regions:{alola:{'rota-1':original}}}});
  const a=atlas.regions.alola.areas[0],g=atlas.regions.galar.areas[0];
  assert.equal(a.methods.length,3);
  assert.deepEqual(a.methods[1].slots[2],['RATTATA_1',2,3,35]);
  assert.deepEqual(g.methods[0].slots[0],['SKWOVET',2,5,40]);
  assert.match(regionalLocationPage(atlas,'alola',model,new URLSearchParams({area:'rota-1'})),
    /Encontros da prévia do Blue[\s\S]*Pokémon selvagens nos jogos originais/);
  assert.match(a.blueEncounterNote,/captura em jogo em todos os setores não foi testada/);
});

import test from 'node:test';
import assert from 'node:assert/strict';
import {regionalPokemonLocations,regionalPokemonPanel} from '../src/assets/pokedex-regional.js';
const model={byId:new Map([['WOOPER',{id:'WOOPER'}],['WOOPER_1',{id:'WOOPER',encounterForm:1}]])};
const atlas={regions:{
  johto:{name:'Johto',areas:[{id:'rota-32',name:'Rota 32',status:'pilot',methods:[{label:'Grama',slots:[['WOOPER',4,8,10],['WOOPER',6,7,5]]}]}]},
  paldea:{name:'Paldea',areas:[
    {id:'sul',name:'Área Sul',status:'source',methods:[{label:'Grama',slots:[['WOOPER_1',4,8,10]]}]},
    {id:'doc',name:'Referência',status:'planned',references:['WOOPER']},
    {id:'gift',name:'Presente',status:'planned',gifts:['WOOPER']},
    {id:'event',name:'Evento',status:'planned',events:[{species:'WOOPER',label:'Cena em revisão'}]}
  ]}
}};
test('separa encontros regionais, eventos e presentes sem misturar formas',()=>{
  const rows=regionalPokemonLocations(atlas,model,'WOOPER');
  assert.deepEqual(rows.map(r=>r.area),['Rota 32','Referência','Presente','Evento']);
  assert.deepEqual(rows[0].methods,[{label:'Grama',min:4,max:8}]);
  assert.equal(rows[0].href,'/localizacoes?regiao=johto&area=rota-32');
  assert.ok(rows[1].reference&&!rows[1].methods.length);
  assert.ok(rows[2].gift&&!rows[2].methods.length);
  assert.equal(rows[3].event,'Cena em revisão');
  assert.deepEqual(regionalPokemonLocations(atlas,model,'WOOPER',1).map(r=>r.area),['Área Sul']);
});
test('aviso de disponibilidade não apresenta QA como captura no jogo',()=>{
  const html=regionalPokemonPanel(atlas,model,'WOOPER');
  assert.match(html,/Não confirmam captura/);
  assert.match(html,/não é encontro selvagem/);
  assert.doesNotMatch(html,/Chance de/);
  assert.equal(regionalPokemonPanel(null,model,'WOOPER'),'');
  assert.match(regionalPokemonPanel(null,model,'WOOPER',0,true),/Não foi possível/);
});

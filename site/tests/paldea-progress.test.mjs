import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {paldeaSpotlight,paldeaProgressPage} from '../src/assets/paldea-progress.js';
import {androidDownload,downloadsPage} from '../src/assets/downloads.js';
import {regionsPage} from '../src/assets/regions.js';
import {validateImplementationStatus,implementationStatusPage} from '../src/assets/implementation-status.js';

const read=path=>readFileSync(new URL('../'+path,import.meta.url),'utf8');
const data=file=>JSON.parse(read('public/data/'+file+'.json'));

test('Paldea separa observações no Android, coletas V15 e cobertura histórica',()=>{
  const status=validateImplementationStatus(data('implementation-status'));
  const {programmed:p,maps:m,tested:t}=status.regions.find(r=>r.id==='paldea');
  assert.deepEqual([p.done,p.total,m.done,m.total,m.minimum,t.done,t.total],[2271,2914,55,null,true,null,null]);
  assert.match(p.scope,/Coletas/);
  const html=paldeaProgressPage(status);
  assert.ok(html.includes('value="'+p.done+'" max="'+p.total+'"'));
  for(const word of ['55+','6,45%','77,93%','2.271','600','43','317 referências','2.597','25 mapas','32','243 unidades','Jordi','Stefan','83','13 Centros','273 treinadores'])assert.ok(html.includes(word),word);
  assert.ok(html.includes('href="'+androidDownload+'"'));
  assert.ok(html.includes('href="/downloads#android"'));
  assert.ok(downloadsPage().includes('id="android"'));
});
test('Paldea está ligada às páginas do portal e saiu da lista de expansões futuras',()=>{
  const registry=data('regions');
  // A prévia do Android não habilita viagens entre regiões no registro compartilhado.
  assert.equal(registry.regions.PALDEA.status,'planned');
  assert.ok(regionsPage(registry).includes('Em teste no MapID · Android</span><h2>Paldea</h2>'));
  for(const html of [paldeaSpotlight(),regionsPage(registry),downloadsPage(),implementationStatusPage(data('implementation-status'))]){
    assert.ok(html.includes('href="/paldea"'));
  }
  assert.ok(read('src/assets/app.js').includes("route==='paldea'"));
  assert.ok(read('src/assets/views.js').includes('${paldeaSpotlight()}'));
  assert.doesNotMatch(read('src/assets/presentation.js'),/const futureRegions=.*Paldea/);
});

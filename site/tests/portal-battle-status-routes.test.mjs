import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {test} from 'node:test';
import {fileURLToPath} from 'node:url';
import {generateBattleCatalog} from '../scripts/battle-catalog.mjs';

const path=name=>new URL('../public/data/'+name+'.json',import.meta.url);
const html=await readFile(new URL('../src/index.html',import.meta.url),'utf8');
const catalog=await generateBattleCatalog(fileURLToPath(new URL('../',import.meta.url)));
const dummy=()=>({innerHTML:'',dataset:{},listeners:{},append(){},setAttribute(){},removeAttribute(){},focus(){},
  insertAdjacentHTML(_position,html){this.innerHTML+=html;},
  addEventListener(name,cb){this.listeners[name]=cb;},classList:{remove(){},toggle(){}}});
let version=0;
async function show(uri){
  const main=dummy(),node=dummy(),doc=dummy(),win=dummy();
  doc.getElementById=id=>id==='main'?main:node;
  doc.querySelectorAll=()=>[];
  win.scrollTo=()=>{};
  const prev={};
  const set=(key,value)=>{prev[key]=Object.getOwnPropertyDescriptor(globalThis,key);Object.defineProperty(globalThis,key,{value,configurable:true,writable:true});};
  const navigate=next=>{globalThis.location=new URL(next,globalThis.location.href);};
  set('document',doc);set('window',win);
  set('location',new URL(uri,'https://portal.invalid'));
  set('history',{pushState(_a,_b,url){navigate(url);},replaceState(_a,_b,url){navigate(url);}});
  set('FormData',class {constructor(form){return form.entries;}});
  set('localStorage',{getItem:()=>null});
  set('fetch',async(url)=>{try{
    assert.match(url,/^\/data\/[a-z0-9-]+\.json$/);
    const name=url.split('/').pop().replace(/\.json$/,'');
    return {ok:true,json:async()=>name==='battle-catalog'?catalog:JSON.parse(await readFile(path(name),'utf8'))};
  }catch{return {ok:false};}});
  try{
    await import('../src/assets/app.js?route-smoke='+(++version));
    const initial=main.innerHTML;
    assert.doesNotMatch(initial,/Não foi possível|caminho ainda não/,'actual app must render without errors');
    const submit=main.listeners.submit;
    let submitted=null;
    if(uri==='/treinadores'){
      const form={getAttribute:()=>'/treinadores',entries:[['region','KANTO'],['team','rematch'],['q','Brock']]};
      let intercepted=false;
      submit({target:{closest:selector=>selector==='form[data-battle-filters]'?form:null},preventDefault(){intercepted=true;}});
      assert.equal(intercepted,true);
      submitted=globalThis.location.pathname+globalThis.location.search;
      for(let i=0;i<10&&!main.innerHTML.includes('1 adversário encontrado');i++)await new Promise(r=>setTimeout(r,1));
      assert.match(main.innerHTML,/Brock/);
      assert.match(main.innerHTML,/1 adversário encontrado/);
    }
    return {html:initial,submitted};
  }finally{for(const [key,descriptor] of Object.entries(prev)){if(descriptor)Object.defineProperty(globalThis,key,descriptor);else delete globalThis[key];}}
}
test('real app nav, battle filters, both showcase routes and implementation status',async()=>{
  assert.match(html,/href="\/status-implementacao"[^>]*>Status de implementação/);
  assert.match(html,/href="\/liga"[^>]*>Liga/);
  const trainers=await show('/treinadores');
  assert.match(trainers.html,/data-battle-filters/);
  assert.equal(trainers.submitted,'/treinadores?region=KANTO&team=rematch&q=Brock');
  assert.match((await show('/chefes?regiao=kanto&team=rematch')).html,/Brock/);
  const league=(await show('/liga?region=KANTO&team=rematch')).html;
  assert.match(league,/Elite Four/);
  assert.match(league,/Lorelei/);
  const status=(await show('/status-implementacao')).html;
  assert.doesNotMatch(status,/>Planejado</);
  assert.match(status,/Programação/);
  assert.match(status,/Mapas jogáveis/);
  assert.match(status,/Testado/);
  const maps=(await show('/status-implementacao?visao=mapas')).html;
  assert.match(maps,/impl-metric--maps/);
  assert.doesNotMatch(maps,/impl-metric--programmed|impl-metric--tested/);
});

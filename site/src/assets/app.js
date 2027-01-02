import {hisuiNotice,hisuiGuide,loadHisuiDex,hisuiDexPage} from './hisui.js';
import {campaignEvidencePanel} from './campaign-evidence.js';
import {bindHomeMap} from './home-map-interaction.js';
import {bindHomeLegendaries} from './home-legendaries.js';
import {clearBattleTeamTabs,selectBattleTeamTab,refreshBattleTeamLevel} from './battle-evolution.js';
import {loadBattlePlanning} from './battle-planning.js';
import {loadBattleCatalog,battleCatalogPage,battleCatalogRegion,updateBattleLevel,openBattleEstimate} from './battle-catalog.js';
import {loadImplementationStatus,implementationStatusPage} from './implementation-status.js';
import {loadPortal,loadDetails,loadRegularTrainers,effectiveDetail} from './data.js';
import {esc,icon} from './utils.js';
import {home,pokedex,dexResults,locations,locationResults,locationDetail,updates,updateResults as updateTimelineResults,guides,guideDetail,empty} from './views.js';
import {pokemonDetail,moveRows} from './detail.js';
import {storyIndex,bossesIndex,trainerDetail,allTrainers} from './story.js';
import {regularIndex,regularResults,regularTrainerById,regularDetail} from './regular-trainers.js';
import {changesPage} from './changes.js';
import {loadRegions,regionsPage,regionPicker} from './regions.js';
import {loadUnovaGithubProgress,unovaGithubProgressPage} from './unova-progress.js';
import {loadUnovaGuide,unovaGuidePage} from './unova-guide.js';
import {loadRegionalLocations,regionalLocationIds,regionalEventLocationIds,regionalLocationPage} from './regional-locations.js';
import {loadKanto,kantoIndex,kantoLocation,kantoTrainer} from './kanto.js';
import {loadPilotCatalog,pilotIndex} from './regional-pilot.js';
import {presentationPage} from './presentation.js';
import {paldeaProgressPage} from './paldea-progress.js';
import {downloadsPage} from './downloads.js';
import {loadStrongestTeams,leagueIndex,leagueDetail} from './league.js';
import {bindAndroidRelease} from './android-release.js';
import {loadPendingRegions,loadTrainerBindings,pendingBlocks,pendingPage,pendingOnlyRegion,trainerBindingsPanel} from './pending.js';
import {loadSinnohGuide,sinnohGuidePage} from './sinnoh-guide.js';
import {loadSinnohImplementation} from './sinnoh-implementation.js';
const sinnohSearchOptions=url=>({busca:url.searchParams.get('busca')||'',pendencia:url.searchParams.get('pendencia')||'todas',tipo:url.searchParams.get('tipo')||'todos'});

const main=document.getElementById('main');
let disposeHome=()=>{};
let model,detailData,currentBase,currentEffective,currentRoute='',renderId=0;
let favorites;try{favorites=new Set(JSON.parse(localStorage.getItem('blue:favorites')??'[]'));}catch{favorites=new Set();}
const initial=()=>({q:'',type:'',generation:'',group:'all',sort:'number',limit:24,locationQ:'',method:'',locationLimit:12,version:'0',category:'all',updateQ:'',updateLimit:24,form:'',moveKind:'level',moveQ:'',moveLimit:40,trainerQ:'',trainerArea:'all',trainerLimit:24});
let state=initial();
const toast=message=>{const el=document.getElementById('toast');el.textContent=message;el.classList.add('show');clearTimeout(toast.timer);toast.timer=setTimeout(()=>el.classList.remove('show'),2600);};
function navigate(url){history.pushState({},'',url);render(true);}
function setPage(title){document.title=title==='Início'?'Pokémon Blue — Dessastre Paradoxal':`${title} · Pokémon Blue`;}
function updateResults(){
  if(currentRoute==='pokedex'){
    const result=dexResults(model,state,favorites);document.getElementById('dex-results').innerHTML=result.html;document.getElementById('dex-count').textContent=result.count.toLocaleString('pt-BR');
  }else if(currentRoute==='localizacoes'&&!currentBase){
    const result=locationResults(model,state);document.getElementById('location-results').innerHTML=result.html;document.getElementById('location-count').textContent=result.count;
  }else if(currentRoute==='atualizacoes'){
    const result=updateTimelineResults(model,state);document.getElementById('update-results').innerHTML=result.html;document.getElementById('update-count').textContent=result.count;
  }else if(currentRoute==='treinadores'&&!currentBase&&model.regularData&&document.getElementById('regular-results')){
    const result=regularResults(model,model.regularData,state);
    document.getElementById('regular-results').innerHTML=result.html;
    document.getElementById('regular-count').textContent=result.count;
  }else if(currentRoute==='pokemon'&&currentEffective){
    const result=moveRows(currentEffective,detailData,state);document.getElementById('moves-body').innerHTML=result.html;document.getElementById('moves-count').textContent=`${result.count} golpes`;
  }
}
function addRegionPicker(route){
  main.firstElementChild?.insertAdjacentHTML('afterbegin',regionPicker(route,'decades'));
}

async function render(scroll=false){
  clearBattleTeamTabs();
  disposeHome();disposeHome=()=>{};
  const id=++renderId;const url=new URL(location.href);const parts=url.pathname.split('/').filter(Boolean);const section=parts[0]??'home';const route=section==='pokedex'&&parts[1]?'pokemon':section;
  const selectedHisui=(url.searchParams.get('regiao')||url.searchParams.get('region')||'').toLowerCase()==='hisui';
  const identity=[route,parts[1],url.searchParams.get('regiao'),url.searchParams.get('visao')].join('/');
  if(main.dataset.identity!==identity){state=initial();if(['paradox','future'].includes(url.searchParams.get('grupo')))state.group=url.searchParams.get('grupo');if(url.searchParams.get('pokemon'))state.locationQ=model?.byId.get(url.searchParams.get('pokemon'))?.name??url.searchParams.get('pokemon');state.form=url.searchParams.get('forma')??'';state.generation=url.searchParams.get('geracao')??'';}
  main.dataset.identity=identity;currentRoute=route;currentBase=null;currentEffective=null;
  document.getElementById('nav').classList.remove('open');document.getElementById('menu-toggle').setAttribute('aria-expanded','false');
  document.querySelectorAll('[data-nav]').forEach(link=>{const active=link.dataset.nav===section;link.classList.toggle('active',active);if(active)link.setAttribute('aria-current','page');else link.removeAttribute('aria-current');});
  main.setAttribute('aria-busy','true');
  try{
    if(route==='home'){
      main.innerHTML=home(model,favorites);
      const disposeMap=bindHomeMap(main.querySelector('[data-home-atlas]'));
      const disposeLegends=bindHomeLegendaries(main.querySelector('[data-home-legends]'));
      disposeHome=()=>{disposeMap();disposeLegends();};
      setPage('Início');
    }
    else if(route==='hisui'&&!parts[1]){main.innerHTML=hisuiGuide();setPage('Hisui · Em planejamento');}
    else if(!parts[1]&&selectedHisui&&['historia','guias'].includes(route)){main.innerHTML=hisuiGuide(route);setPage((route==='historia'?'História':'Guias')+' de Hisui');}
    else if(route==='pokedex'&&selectedHisui){const dex=await loadHisuiDex();if(id!==renderId)return;currentRoute='hisui-pokedex';main.innerHTML=hisuiDexPage(dex,model,url.searchParams);setPage('Pokédex de Hisui');}
    else if(route==='pokedex'){main.innerHTML=pokedex(model,state,favorites);setPage('Pokédex');}
    else if(route==='pokemon'){
      const base=model.byId.get(decodeURIComponent(parts[1]).toUpperCase());if(!base)throw new Error('not-found');
      main.innerHTML='<div class="loading"><span class="loader"></span> Consultando a ficha…</div>';
      const [detailsForPokemon,regional]=await Promise.all([loadDetails(),loadRegionalLocations().then(data=>({data})).catch(()=>({unavailable:true}))]);
      detailData=detailsForPokemon;if(id!==renderId)return;
      currentBase=base;const form=state.form?detailData.species[`${base.id},${state.form}`]:null;currentEffective=effectiveDetail(base,form,detailData);
      main.innerHTML=pokemonDetail(model,base,detailData,state,favorites,regional);setPage(base.name);
    }else if(route==='status-implementacao'&&!parts[1]){
      const status=await loadImplementationStatus();if(id!==renderId)return;
      main.innerHTML=implementationStatusPage(status,url.searchParams.get('visao'));setPage('Status de implementação');
    }else if(!parts[1]&&['treinadores','chefes','liga'].includes(route)&&(url.searchParams.get('visao')!=='anterior'||selectedHisui)){
      const data=await loadBattleCatalog();if(id!==renderId)return;
      const kinds={treinadores:'trainer',chefes:'boss',liga:'league'};
      const titles={treinadores:'Treinadores',chefes:'Líderes de ginásio e chefes',liga:'Elite Four e Campeões'};
      const legacy=new URL(url);
      legacy.searchParams.set('visao','anterior');
      const region=(url.searchParams.get('region')||url.searchParams.get('regiao')||'').toLowerCase();
      if(/^[a-z]+$/.test(region)&&region!=='all')legacy.searchParams.set('regiao',region);
      const kind=kinds[route];
      const [planning,status]=await Promise.all([loadBattlePlanning(battleCatalogRegion(data,url,kind)),loadImplementationStatus().catch(()=>null)]);if(id!==renderId)return;
      main.innerHTML=battleCatalogPage(data,{url,kind,model,planning,status});
      const currentRegion=battleCatalogRegion(data,url,kind);
      const evidence=campaignEvidencePanel(data,currentRegion,kind,url.searchParams);
      if(evidence)main.insertAdjacentHTML('beforeend','<div class="container">'+evidence+'</div>');
      if(!selectedHisui)main.insertAdjacentHTML('beforeend',`<div class="container"><p><a class="button" href="${esc(legacy.pathname+legacy.search)}">Ver guia e fichas anteriores</a></p></div>`);
      setPage(titles[route]);
    }else if(route==='pendencias'){
      const pending=await loadPendingRegions();if(id!==renderId)return;
      const bindings=await loadTrainerBindings();if(id!==renderId)return;
      main.innerHTML=pendingPage(pending,(url.searchParams.get('regiao')||'kanto').toUpperCase(),bindings);
      setPage('Pendências das regiões');
    }else if(route==='sinnoh'){
      const [guide,implementation]=await Promise.all([loadSinnohGuide(),loadSinnohImplementation()]);if(id!==renderId)return;
      main.innerHTML=sinnohGuidePage(guide,url.searchParams.get('aba')||'visao',url.searchParams.get('fase')||'all',sinnohSearchOptions(url),implementation);
      setPage('Guia de Sinnoh');
    }else if(route==='balanceamento'){
      const data=await loadKanto();if(id!==renderId)return;
      main.innerHTML=kantoIndex(model,data,'balanceamento');
      setPage('Balanceamento de Kanto');
    }else if(route==='liga'){
      if(!parts[1] && url.searchParams.get('regiao')==='sinnoh'){
        const [guide,implementation]=await Promise.all([loadSinnohGuide(),loadSinnohImplementation()]);if(id!==renderId)return;
        main.innerHTML=sinnohGuidePage(guide,'liga','all',{},implementation);
        setPage('Liga de Sinnoh');
      }else{
      const db=await loadStrongestTeams();if(id!==renderId)return;
      if(parts[1]){
        const entry=db.teams.find(t=>t.id===decodeURIComponent(parts[1]));if(!entry)throw new Error('not-found');
        const details=await loadDetails();if(id!==renderId)return;
        main.innerHTML=leagueDetail(model,db,entry,details);setPage(entry.name+' · Liga');
      }else{
        const region=(url.searchParams.get('regiao')||'kanto').toUpperCase();
        const pending=await loadPendingRegions();if(id!==renderId)return;
        main.innerHTML=leagueIndex(model,db,region);
        main.firstElementChild?.insertAdjacentHTML('beforeend',pendingBlocks(pending,region,'liga'));
        setPage('Elite Four e Campeões');
      }
      }
    }
    else if(route==='localizacoes'&&!parts[1]&&[...regionalLocationIds,...regionalEventLocationIds].includes(url.searchParams.get('regiao'))){
      const region=url.searchParams.get('regiao');
      const [data,status]=await Promise.all([loadRegionalLocations(),loadImplementationStatus().catch(()=>null)]);if(id!==renderId)return;
      main.innerHTML=regionalLocationPage(data,region,model,url.searchParams,status);
      const area=data.regions[region].areas.find(a=>a.id===url.searchParams.get('area'));
      setPage(area?.name??'Localizações de '+data.regions[region].name);
    }
    else if(['localizacoes','treinadores','chefes'].includes(route) &&
      !parts[1] && ['johto','hoenn','sinnoh'].includes(url.searchParams.get('regiao'))){
      const region=url.searchParams.get('regiao');
      const pending=await loadPendingRegions();if(id!==renderId)return;
      if(region==='sinnoh'){
        const [guide,implementation]=await Promise.all([loadSinnohGuide(),loadSinnohImplementation()]);if(id!==renderId)return;
        const tab={localizacoes:'areas',treinadores:'treinadores',chefes:'ginasios'}[route];
        main.innerHTML=sinnohGuidePage(guide,tab,url.searchParams.get('fase')||'all',sinnohSearchOptions(url),implementation);
      }else{
        const data=await loadPilotCatalog(region);if(id!==renderId)return;
        main.innerHTML=pilotIndex(data,route);
        const existing=(route==='localizacoes'?data.locations:data.trainers.filter(row=>row.leader===(route==='chefes'))).map(row=>row.name);
        main.firstElementChild?.insertAdjacentHTML('beforeend',pendingBlocks(pending,region.toUpperCase(),route,{excludeNames:existing}));
        if(route==='treinadores'){
          const bindings=await loadTrainerBindings();if(id!==renderId)return;
          main.firstElementChild?.insertAdjacentHTML('beforeend',trainerBindingsPanel(bindings,region.toUpperCase()));
        }
      }
      setPage({localizacoes:'Localizações',treinadores:'Treinadores',chefes:'Líderes de ginásio'}[route]+' de '+region[0].toUpperCase()+region.slice(1));
    }else if(['localizacoes','treinadores','chefes'].includes(route) &&
      (parts[1]?.startsWith('kanto-') || (!parts[1] && url.searchParams.get('regiao')==='kanto'))){
      const data=await loadKanto();if(id!==renderId)return;
      if(!parts[1]){
        main.innerHTML=kantoIndex(model,data,route);
        const pending=await loadPendingRegions();if(id!==renderId)return;
        const existing=(route==='localizacoes'?data.locations:data.trainers.filter(row=>row.leader===(route==='chefes'))).map(row=>row.name);
        main.firstElementChild?.insertAdjacentHTML('beforeend',pendingBlocks(pending,'KANTO',route,{excludeNames:existing}));
        setPage({localizacoes:'Localizações de Kanto',treinadores:'Treinadores de Kanto',chefes:'Líderes de Kanto'}[route]);
      }else if(route==='localizacoes'){
        const area=data.locations.find(row=>row.id===parts[1]);
        if(!area)throw new Error('not-found');
        currentBase=area;main.innerHTML=kantoLocation(model,data,area);setPage(area.name);
      }else{
        const trainer=data.trainers.find(row=>row.id===parts[1] && row.leader===(route==='chefes'));
        if(!trainer)throw new Error('not-found');
        const details=await loadDetails();if(id!==renderId)return;
        currentBase=trainer;main.innerHTML=kantoTrainer(model,data,trainer,details);setPage(trainer.name);
      }
    }else if(route==='localizacoes'){
      if(parts[1]){const area=model.locations.find(x=>x.id===Number(parts[1]));if(!area)throw new Error('not-found');currentBase=area;main.innerHTML=locationDetail(model,area,state);setPage(area.name);}
      else{main.innerHTML=locations(model,state);addRegionPicker(route);setPage('Localizações');}
    }else if(route==='unova'){
      const [guide,status]=await Promise.all([loadUnovaGuide(),loadImplementationStatus().catch(()=>null)]);if(id!==renderId)return;
      const guideSection=parts[1]||'home';const ref=parts[2]??null;
      main.innerHTML=unovaGuidePage(guide,guideSection,ref,url.searchParams,status);
      setPage(guideSection==='home'?'Guia de Unova':'Guia Unova · '+guideSection);
    }else if(route==='unova-progresso'){
      const progress=await loadUnovaGithubProgress();if(id!==renderId)return;
      main.innerHTML=unovaGithubProgressPage(progress);setPage('Unova · Progresso GitHub');
    }else if(route==='regioes'){
      const [registry,status]=await Promise.all([loadRegions(),loadImplementationStatus().catch(()=>null)]);if(id!==renderId)return;
      main.innerHTML=regionsPage(registry,status);setPage('Circuito de regiões');
    }else if(route==='atualizacoes'){main.innerHTML=updates(model,state);setPage('Atualizações');}
    else if(route==='o-que-mudou'){main.innerHTML=changesPage();setPage('O que mudou');}
    else if(route==='apresentacao'){main.innerHTML=presentationPage(model);setPage('Apresentação');}
    else if(route==='paldea'&&!parts[1]){const status=await loadImplementationStatus().catch(()=>null);if(id!==renderId)return;main.innerHTML=paldeaProgressPage(status);setPage('Paldea no MapID');}
    else if(route==='downloads'){main.innerHTML=downloadsPage();setPage('Downloads');void bindAndroidRelease(main);}
    else if(route==='historia'){main.innerHTML=storyIndex(model);setPage('Guia da História');}
    else if(route==='treinadores'){
      const data=await loadRegularTrainers();if(id!==renderId)return;
      model.regularData=data;
      if(parts[1]){
        const trainer=regularTrainerById(data,decodeURIComponent(parts[1]));
        if(!trainer)throw new Error('not-found');
        detailData=await loadDetails();if(id!==renderId)return;
        currentBase=trainer;
        main.innerHTML=regularDetail(model,data,trainer,url.searchParams.get('modo'),detailData,url.searchParams.get('nivel')??50);
        setPage(trainer.name);
      }else{main.innerHTML=regularIndex(model,data,state);addRegionPicker(route);setPage('Treinadores');}
    }
    else if(route==='chefes'){
      if(parts[1]){
        const trainer=allTrainers(model.story).find(x=>x.id===decodeURIComponent(parts[1]));
        if(!trainer)throw new Error('not-found');
        detailData=await loadDetails();if(id!==renderId)return;
        main.innerHTML=trainerDetail(model,trainer,url.searchParams.get('modo'),detailData,url.searchParams.get('nivel')??50);setPage(trainer.name);
      }else{main.innerHTML=bossesIndex(model);addRegionPicker(route);setPage('Mestres e Chefes');}
    }
    else if(route==='guias'){
      if(parts[1]){const guide=model.guides.find(x=>x.id===parts[1]);if(!guide)throw new Error('not-found');main.innerHTML=guideDetail(model,guide);setPage(guide.title);}
      else{main.innerHTML=guides(model);setPage('Guias');}
    }else throw new Error('not-found');
    if(route==='localizacoes'&&!parts[1]){
      const data=await loadBattleCatalog().catch(()=>null);if(id!==renderId)return;
      const key=(url.searchParams.get('regiao')||'decades').toUpperCase();
      const evidence=data?campaignEvidencePanel(data,key,'map'):'';
      if(evidence)main.insertAdjacentHTML('beforeend','<div class="container">'+evidence+'</div>');
    }
    if(!parts[1]&&!(selectedHisui&&['historia','guias','pokedex'].includes(route))&&
       (selectedHisui||!url.searchParams.has('regiao')&&!url.searchParams.has('region'))){
      const panel=hisuiNotice(route,{selected:selectedHisui});
      if(panel)main.insertAdjacentHTML('beforeend','<div class="container">'+panel+'</div>');
    }
  }catch(error){
    main.innerHTML=`<div class="container">${empty(error.message==='not-found'?'Este caminho ainda não foi descoberto.':'Não foi possível abrir esta página.',error.message==='not-found'?'Volte ao início e encontre um novo destino.':'Tente recarregar a página em alguns instantes.')}<div class="load-more"><a class="button button-primary" href="/">Voltar ao início ${icon('arrow')}</a></div></div>`;setPage('Página não encontrada');
  }finally{if(id===renderId){main.removeAttribute('aria-busy');if(scroll){main.focus({preventScroll:true});
    const anchor=url.hash&&document.getElementById(url.hash.slice(1));
    if(anchor&&main.contains(anchor))anchor.scrollIntoView({behavior:'instant'});
    else window.scrollTo({top:0,behavior:'instant'});}}}
}
main.addEventListener('toggle',event=>{
  if(event.target.matches?.('[data-battle-estimate]'))
    openBattleEstimate(event.target,model,loadRegularTrainers,loadDetails);
},true);
main.addEventListener('submit',event=>{
  const paldeaForm=event.target.closest('form[data-paldea-field-filters]');
  if(paldeaForm){event.preventDefault();navigate('/treinadores?'+new URLSearchParams(new FormData(paldeaForm)).toString()+'#paldea-lote5');return;}
  const unovaForm=event.target.closest('form[data-unova-filters]');
  if(unovaForm){
    event.preventDefault();
    const query=new URLSearchParams(new FormData(unovaForm));
    const destination=unovaForm.getAttribute('action')+'?'+query.toString();
    navigate(destination);
    return;
  }
  const form=event.target.closest('form[data-sinnoh-filters]');
  if(!form)return;
  event.preventDefault();
  const query=new URLSearchParams(new FormData(form));
  navigate('/sinnoh?'+query.toString());
});
document.addEventListener('click',event=>{
  const link=event.target.closest('a[href]');if(!link||event.button!==0||event.ctrlKey||event.metaKey||event.shiftKey||event.altKey||link.target==='_blank'||link.hasAttribute('download'))return;
  const href=link.getAttribute('href');if(href.startsWith('#'))return;
  const url=new URL(link.href,location.href);if(url.origin!==location.origin)return;
  event.preventDefault();navigate(url.pathname+url.search+url.hash);
});
main.addEventListener('click',event=>{
  const tab=event.target.closest('[data-team-tab]');if(tab){selectBattleTeamTab(tab,model,loadDetails);return;}
  const favorite=event.target.closest('[data-favorite]');if(favorite){
    const id=favorite.dataset.favorite;const active=!favorites.has(id);if(active)favorites.add(id);else favorites.delete(id);
    try{localStorage.setItem('blue:favorites',JSON.stringify([...favorites]));}catch{}
    document.querySelectorAll(`[data-favorite="${id}"]`).forEach(button=>{button.classList.toggle('is-favorite',active);button.setAttribute('aria-pressed',String(active));button.setAttribute('aria-label',`${active?'Remover dos':'Adicionar aos'} favoritos`);});
    const counter=document.querySelector('[data-group="favorites"] small');if(counter)counter.textContent=favorites.size;
    if(state.group==='favorites'&&currentRoute==='pokedex')updateResults();toast(active?'Pokémon adicionado aos favoritos.':'Pokémon removido dos favoritos.');return;
  }
  const group=event.target.closest('[data-group]');if(group){state.group=group.dataset.group;state.limit=24;document.querySelectorAll('[data-group]').forEach(b=>{b.classList.toggle('active',b===group);b.setAttribute('aria-pressed',String(b===group));});updateResults();return;}
  const category=event.target.closest('[data-category]');if(category){state.category=category.dataset.category;state.updateLimit=24;document.querySelectorAll('[data-category]').forEach(b=>{b.classList.toggle('active',b===category);b.setAttribute('aria-pressed',String(b===category));});updateResults();return;}
  const kind=event.target.closest('[data-move-kind]');if(kind){state.moveKind=kind.dataset.moveKind;state.moveLimit=40;document.querySelectorAll('[data-move-kind]').forEach(b=>{b.classList.toggle('active',b===kind);b.setAttribute('aria-pressed',String(b===kind));});updateResults();return;}
  const more=event.target.closest('[data-more]');if(more){if(more.dataset.more==='dex')state.limit+=24;else if(more.dataset.more==='locations')state.locationLimit+=12;else if(more.dataset.more==='updates')state.updateLimit+=24;else if(more.dataset.more==='trainers')state.trainerLimit+=24;else state.moveLimit+=40;updateResults();return;}
  const reset=event.target.closest('[data-reset]');if(reset){state=initial();render(false);}
});
main.addEventListener('input',event=>{
  const input=event.target;if(input.matches?.('[data-battle-player]')){updateBattleLevel(input);const card=input.closest('.battle-catalog-card');if(card)refreshBattleTeamLevel(card,model);return;}
  if(!input.dataset.search)return;
  if(input.dataset.search==='dex'){state.q=input.value;state.limit=24;}
  else if(input.dataset.search==='locations'){state.locationQ=input.value;state.locationLimit=12;}
  else if(input.dataset.search==='updates'){state.updateQ=input.value;state.updateLimit=24;}
  else if(input.dataset.search==='trainers'){state.trainerQ=input.value;state.trainerLimit=24;}
  else{state.moveQ=input.value;state.moveLimit=40;}
  updateResults();
});
main.addEventListener('keydown',event=>{
  const button=event.target.closest('[data-team-tab]');
  if(!button||!['ArrowLeft','ArrowRight','Home','End'].includes(event.key))return;
  const tabs=[...button.parentElement.querySelectorAll('[data-team-tab]')],i=tabs.indexOf(button);
  const index=event.key==='Home'?0:event.key==='End'?tabs.length-1:(i+(event.key==='ArrowLeft'?-1:1)+tabs.length)%tabs.length;
  event.preventDefault();
  tabs[index].focus();
  selectBattleTeamTab(tabs[index],model,loadDetails);
});
function updateTrainerLevel(value){const url=new URL(location.href);url.searchParams.set('nivel',String(Math.min(100,Math.max(1,Math.trunc(Number(value))||50))));history.replaceState({},'',url);render(false);}
main.addEventListener('keydown',event=>{if(event.target.dataset.select==='trainerLevel'&&event.key==='Enter'){event.preventDefault();updateTrainerLevel(event.target.value);}});
main.addEventListener('change',event=>{
  // Selecting a planned-data filter submits the scoped Sinnoh search.
  const form=event.target.closest('form[data-sinnoh-filters]');
  if(form&&event.target.tagName==='SELECT'){form.requestSubmit();return;}
  const key=event.target.dataset.select;if(!key)return;state[key]=event.target.value;
  if(key==='version')render(false);
  else if(key==='trainerVariant'){const url=new URL(location.href);url.searchParams.set('modo',state.trainerVariant);history.replaceState({},'',url);render(false);}
  else if(key==='trainerLevel')updateTrainerLevel(state.trainerLevel);
  else if(key==='trainerArea'){state.trainerLimit=24;updateResults();}
  else if(key==='form'){const url=new URL(location.href);if(state.form)url.searchParams.set('forma',state.form);else url.searchParams.delete('forma');history.replaceState({},'',url);render(false);}
  else{state.limit=24;state.locationLimit=12;updateResults();}
});
document.addEventListener('error',event=>{const image=event.target;if(image.tagName!=='IMG')return;if(image.dataset.fallback){const fallback=image.dataset.fallback;delete image.dataset.fallback;image.src=fallback;}else{image.classList.add('image-unavailable');image.alt=image.alt||'Imagem indisponível';}},true);
document.getElementById('menu-toggle').addEventListener('click',()=>{const nav=document.getElementById('nav');nav.classList.toggle('open');document.getElementById('menu-toggle').setAttribute('aria-expanded',String(nav.classList.contains('open')));});
window.addEventListener('popstate',()=>render(true));
try{model=await loadPortal();await render(Boolean(location.hash));}catch(error){main.innerHTML=`<div class="container">${empty('O arquivo não abriu desta vez.','Não foi possível carregar os dados do portal.')}<div class="load-more"><button class="button button-primary" id="reload-page">Tentar novamente ${icon('arrow')}</button></div></div>`;document.getElementById('reload-page').addEventListener('click',()=>location.reload());}

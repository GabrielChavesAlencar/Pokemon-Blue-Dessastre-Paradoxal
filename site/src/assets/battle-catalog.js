import {regionalImplementationNote} from './implementation-status.js';
import {battleTeamTabs,isDynamicTrainer} from './battle-evolution.js';
import {plannedRowsFor,regionalPhaseList} from './battle-planning.js';
import {hasRegionalEndgame,regionalEndgameNote} from './battle-endgame.js';
import {esc,pokemonPath,sprite} from './utils.js';
import {futureSprite} from './future-eevee.js';
import {regularTeam,regularTrainerById} from './regular-trainers.js';

const difficulties=[
  {id:'beginner',label:'Inicial',percent:70},
  {id:'intermediate',label:'Intermediário',percent:70},
  {id:'advanced',label:'Avançado',percent:70},
  {id:'master',label:'Master',percent:90}
];
const roles={trainer:'Treinador comum',gym:'Líder de ginásio',elite:'Elite Four',champion:'Campeão',rival:'Rival',story:'Chefe da história','master-trainer':'Mestre de tipo'};
const originLabels={
  'decades-pbs':'PBS-base Decades · várias localizações ainda não publicadas',
  'blue-engine':'Exportação da engine Blue · Decades', 'blue-pbs':'PBS Blue · Decades',
  'kanto-pbs':'Catálogo PBS de Kanto · disponibilidade no jogo varia por área',
  'johto-pilot':'Piloto de Johto · New Bark–Violet', 'hoenn-pilot':'Catálogo PBS do piloto de Hoenn · não certifica gameplay'
};
const paths={trainer:'/treinadores',boss:'/chefes',league:'/liga'};
const titles={trainer:'Treinadores',boss:'Líderes de ginásio e chefes',league:'Elite Four e campeões'};
const dbCache=new WeakMap();
export async function loadBattleCatalog(fetcher=fetch){
  if(!dbCache.has(fetcher)){
    const request=(async()=>{
      const response=await fetcher('/data/battle-catalog.json');
      if(!response.ok)throw Error('battle-catalog-unavailable');
      const data=await response.json();
      if(data?.schema!==1||!Array.isArray(data.rows)||!Array.isArray(data.regions)||!Array.isArray(data.notices))
        throw Error('battle-catalog-invalid');
      return data;
    })();
    dbCache.set(fetcher,request);
    request.catch(()=>dbCache.delete(fetcher));
  }
  return dbCache.get(fetcher);
}
const level=value=>/^[0-9]{1,3}$/.test(String(value??''))&&Number(value)>=1&&Number(value)<=100?Number(value):null;
const params=url=>url instanceof URLSearchParams?url:new URL(url?.href??url??'/', 'https://portal.invalid').searchParams;
const matchesKind=(role,kind)=>kind==='league'?['elite','champion'].includes(role):
  kind==='boss'?['gym','master-trainer','story'].includes(role):true;
export const battleCatalogRows=(data,kind,region='')=>data.rows.filter(r=>matchesKind(r.role,kind)&&(!region||region===r.region));
export const projectedBattleLevel=(percent,raw)=>{
  const lv=level(raw);
  return lv&&[70,90].includes(Number(percent))?Math.max(1,Math.floor(lv*Number(percent)/100)):null;
};
export function applicableDifficulties(variant){
  return variant.levelPolicy==='campaign'?difficulties.filter(mode=>!variant.difficulty||variant.difficulty.includes(mode.id)):[];
}

function pokemonCard(value,model){
  const id=String(value.species).replace(/♀/g,'FE').replace(/♂/g,'MA').normalize('NFD')
    .replace(/[\u0300-\u036f]/g,'').toUpperCase().replace(/[^A-Z0-9_]/g,''),byId=model?.byId;
  const base=byId?.get(value.species)??byId?.get(id)
    ??(value.reference&&value.dex?model?.catalog?.species?.find(p=>p.number===value.dex):null);
  const future=Number(value.form)===50;
  const suffix=value.form?(byId?.get(id+','+value.form)??(future?byId?.get(id+'_50'):null)):null;
  const entity=suffix??base, baseImage=Boolean(value.form&&!suffix&&base);
  const name=entity?.name??String(value.species);
  const art=(entity?.future?futureSprite(entity,'icon','battle-future-sprite'):'')||
    '<img class="battle-pokemon-image" src="'+esc(entity?sprite(entity):'/assets/fan-placeholder.svg')+
    '" alt="" width="56" height="56" loading="lazy" decoding="async" data-fallback="/assets/fan-placeholder.svg"'+(baseImage?' title="Imagem da espécie-base"':'')+'>';
  const content=art+'<strong>'+esc(name)+'</strong>';
  const link=entity?'<a class="battle-pokemon-link" href="'+esc(pokemonPath(entity))+'">'+content+'</a>':content;
  return '<li>'+link+(value.form?'<small>Forma '+esc(value.form)+(baseImage?' · imagem-base':'')+'</small>':'')+
    (value.formLabel?'<small>'+esc(value.formLabel)+' · imagem-base</small>':'')+
    '<small>'+(value.reference?'Nível na referência ':value.calculatedLevel?'Nível previsto ':'Nível-base ')+esc(value.level)+'</small>'+
    (value.preview?'<small>Reforço estimado</small>':'')+'</li>';
}
function projectedLabel(percent,raw){
  const v=projectedBattleLevel(percent,raw);
  return v===null?percent+'% do seu maior nível':'Nv. '+v+' · '+percent+'%';
}
function team(variant,index,playerLevel,model,row,position){
  const levels=variant.team.map(p=>p.level);
  const min=Math.min(...levels),max=Math.max(...levels),range=min===max?String(min):min+'–'+max;
  const modes=applicableDifficulties(variant);
  const roster=variant.difficulty?'Composição documentada para: '+modes.map(m=>m.label).join(', '):
    modes.length?'Composição-base documentada. O jogo pode ajustar os Pokémon e os golpes.':
    variant.pool?'Reserva do torneio. O confronto usa parte ou toda a lista conforme o formato.':
    variant.levelPolicy==='historical-reference'?'Níveis da edição indicada. Não são níveis previstos no Blue.':
    'Níveis da fonte; não há escala por dificuldade confirmada para este perfil.';
  return '<details class="battle-team"'+(index===0?' open':'')+'><summary>'+esc(variant.label)+
    '<span>'+(variant.levelPolicy==='historical-reference'?'Nível na referência ':'Nível-base ')+esc(range)+(variant.sourceGame?' · '+esc(variant.sourceGame):'')+'</span></summary>'+
    battleTeamTabs('<p class="data-note">'+esc(roster)+'</p><ul class="battle-party">'+variant.team.map(p=>pokemonCard(p,model)).join('')+'</ul>',variant,{modes,playerLevel,dynamic:isDynamicTrainer(row),position:'catalog-'+position+'-'+index,reference:variant.levelPolicy==='historical-reference'})+
    (modes.length?'<dl class="battle-modes" aria-label="Nível previsto por dificuldade">'+modes.map(m=>
      '<div><dt>'+m.label+'</dt><dd data-battle-percent="'+m.percent+'">'+esc(projectedLabel(m.percent,playerLevel))+'</dd></div>').join('')+'</dl>':'')+
    (variant.referenceTrainerId?'<p class="data-note"><strong>Não confirmado no Blue</strong> · Revanche de pós-jogo em HeartGold / SoulSilver.</p>':
      variant.regionalEndgame?'<p class="data-note"><strong>Não confirmado no Blue</strong> · Referência do jogo original.</p>':'')+
    (variant.source?'<p class="data-note">'+[variant.area,variant.match,variant.note].filter(Boolean).map(esc).join(' · ')+
      '</p><a class="text-link" href="'+esc(variant.source)+'" target="_blank" rel="noopener noreferrer">Conferir fonte ↗</a>'+(variant.proof?'<p><a class="text-link" href="'+esc(variant.proof)+'" target="_blank" rel="noopener noreferrer">Local e contexto ↗</a></p>':''):'')+
    '</details>';
}
function previewHref(path,mode,playerLevel){
  const q=new URLSearchParams({modo:mode});const v=level(playerLevel);if(v!==null)q.set('nivel',v);
  return path+'?'+q.toString();
}
const qaEvidence=(url)=>url?'<p class="data-note"><a class="text-link" href="'+esc(url)+'" target="_blank" rel="noopener noreferrer">Evidência de QA do projeto ↗</a> · não comprova disponibilidade no jogo publicado.</p>':'';
function card(row,playerLevel,regionNames,model,position){
  const title=row.href?'<a href="'+esc(row.href)+'">'+esc(row.name)+'</a>':esc(row.name);
  const terms=[regionNames.get(row.region)??row.region,row.roleLabel||roles[row.role],row.area].filter(Boolean);
  if(row.planning){
    return '<article class="panel battle-catalog-card battle-card-planned"><div class="battle-card-title"><h3>'+title+
      '</h3><span class="battle-not-implemented">Não implementado</span></div><p>'+esc(terms.join(' · '))+'</p>'+
      (row.variants.length?row.variants.map((v,index)=>team(v,index,null,model,row,position)+qaEvidence(v.qa)).join(''):
       '<p class="data-note">Equipe ainda não verificada na fonte. '+esc(row.sourceGame)+'</p>'+
       (row.note?'<p class="data-note">'+esc(row.note)+'</p>':'')+
       '<a class="text-link" href="'+esc(row.source)+'" target="_blank" rel="noopener noreferrer">Conferir fonte ↗</a>'+qaEvidence(row.qa))+
      '</article>';
  }
  const scales=row.variants.some(v=>applicableDifficulties(v).length);
  const rematch=['gym','elite','champion'].includes(row.role)&&!row.variants.some(v=>v.kind==='rematch'||v.regionalEndgame)?
    '<p class="data-note">2º time de revanche: não confirmado nesta fonte.</p>':'';
  const estimate=row.origin==='decades-pbs'&&row.role==='trainer'&&row.href
    ?'<details class="battle-preview" data-battle-estimate="'+esc(row.href.slice('/treinadores/'.length))+'"><summary>Prévia de composição por dificuldade</summary><p class="data-note">Esta simulação não é uma escalação confirmada pelo jogo.</p><div class="battle-estimate-output" aria-live="polite"></div><div>'+
      difficulties.map(d=>'<a class="text-link" data-battle-preview="'+d.id+'" data-battle-path="'+esc(row.href)+'" href="'+
        esc(previewHref(row.href,d.id,playerLevel))+'">'+d.label+' ↗</a>').join('')+'</div></details>':'';
  return '<article class="panel battle-catalog-card"><h2>'+title+'</h2><p>'+esc(terms.join(' · '))+'</p>'+
    '<p class="data-note">'+esc(originLabels[row.origin]??row.origin)+'</p>'+
    (scales?'<details class="battle-simulation"><summary>Calcular níveis desta ficha</summary><label>Maior nível da sua equipe (sem ovos) <input type="number" min="1" max="100" step="1" inputmode="numeric" data-battle-player value="'+esc(playerLevel??'')+'" aria-label="'+esc('Maior nível da equipe contra '+row.name)+'"></label><p class="data-note">Atualiza a aba Time por nível desta ficha, sem ocultar outros times.</p></details>':'')+
    row.variants.map((v,index)=>team(v,index,playerLevel,model,row,position)).join('')+estimate+rematch+'</article>';
}
const estimateState=new WeakMap();
function showRegularEstimate(root,model,data,trainer,details){
  const input=root.closest('.battle-catalog-card')?.querySelector('[data-battle-player]');
  const highest=level(input?.value)??50;
  // Planned Paradoxos are not current possibilities in the game.
  const documented={...trainer,plannedIronSpecies:null};
  const normal=regularTeam(model,data,documented,'beginner',details,highest);
  const master=regularTeam(model,data,documented,'master',details,highest);
  const label=level(input?.value)?'Maior nível informado: ':'Exemplo com maior nível ';
  const group=(title,roster)=>'<h3>'+title+'</h3><ul class="battle-party">'+
    roster.map(p=>pokemonCard(p,model)).join('')+'</ul>';
  root.querySelector('.battle-estimate-output').innerHTML='<p class="data-note">'+label+highest+'.</p>'+
    group('Inicial, Intermediário e Avançado · equipe-base com nível previsto',normal.team)+
    group('Master · composição estimada',master.team);
}
export async function openBattleEstimate(root,model,loadData,loadDetails){
  if(!root.open||estimateState.has(root))return;
  estimateState.set(root,null);
  const out=root.querySelector('.battle-estimate-output');
  out.textContent='Carregando a prévia…';
  try{
    const [data,details]=await Promise.all([loadData(),loadDetails()]);
    const trainer=regularTrainerById(data,decodeURIComponent(root.dataset.battleEstimate));
    if(!trainer)throw Error('trainer-estimate-unavailable');
    const render=()=>showRegularEstimate(root,model,data,trainer,details);
    estimateState.set(root,render);
    if(root.isConnected)render();
  }catch{
    estimateState.delete(root);
    out.textContent='Prévia indisponível aqui. Use os links de dificuldade para abrir a ficha.';
  }
}

// The calculator is local to one card. It never changes the URL, roster or visibility.
export function updateBattleLevel(input){
  const card=input.closest('.battle-catalog-card');if(!card)return;
  for(const node of card.querySelectorAll('[data-battle-percent]'))
    node.textContent=projectedLabel(Number(node.dataset.battlePercent),input.value);
  for(const link of card.querySelectorAll('[data-battle-preview]'))
    link.href=previewHref(link.dataset.battlePath,link.dataset.battlePreview,input.value);
  const estimate=card.querySelector?.('[data-battle-estimate]');
  if(estimate?.open)estimateState.get(estimate)?.();
}
const perPage=24;
function pageUrl(path,region,page,endgame=false){
  const query=new URLSearchParams();
  if(region)query.set('regiao',region.toLowerCase());
  if(page>1)query.set('page',page);
  if(endgame)query.set('fase','pos-jogo');
  return path+(query.size?'?'+query:'');
}
const regionOrder=['KANTO','JOHTO','HOENN','SINNOH','UNOVA','KALOS','ALOLA','GALAR','PALDEA','HISUI','DECADES'];
const sinnohGuide={trainer:'/sinnoh?aba=treinadores',boss:'/sinnoh?aba=ginasios',league:'/sinnoh?aba=liga'};

function battleRegionNav(path,regionNames,current){
  const known=regionOrder.filter(id=>regionNames.has(id));
  const ordered=[...known,...[...regionNames.keys()].filter(id=>!known.includes(id))];
  return '<nav class="battle-region-nav" aria-label="Regiões do guia de batalhas">'+ordered.map(id=>
    '<a href="'+esc(pageUrl(path,id,1))+'"'+(id===current?' aria-current="page"':'')+'>'+esc(regionNames.get(id))+'</a>'
  ).join('')+'</nav>';
}

export function battleCatalogRegion(data,url,kind='trainer'){
  const q=params(url),requested=(q.get('regiao')||q.get('region')||'').trim().toUpperCase();
  const regionNames=new Map([...data.notices,...data.regions].map(x=>[x.id,x.name]));
  return regionNames.has(requested)?requested:
    regionOrder.find(id=>regionNames.has(id)&&battleCatalogRows(data,kind,id).length)??regionNames.keys().next().value??'KANTO';
}
export function battleCatalogPage(data,{url,kind='trainer',model,planning,status}={}){
  if(!Object.hasOwn(paths,kind))kind='trainer';
  const q=params(url),action=paths[kind];
  const region=battleCatalogRegion(data,url,kind);
  const regionNames=new Map([...data.notices,...data.regions].map(x=>[x.id,x.name]));
  const playerLevel=level(q.get('player'));
  const originalNative=battleCatalogRows(data,kind,region).map(row=>{
    if((region!=='JOHTO'&&!hasRegionalEndgame(region))||!['boss','league'].includes(kind))return row;
    // Show Falkner's documented Blue teams and HGSS rematch on the same card.
    // Any actual Blue rematch takes precedence; references never gain campaign levels.
    if(row.variants.some(v=>v.kind==='rematch'))return row;
    const matching=(planning?.records??[]).filter(p=>p.region===row.region&&p.name===row.name&&p.role===row.role);
    const references=matching.flatMap(regionalPhaseList);
    return references.length?{...row,variants:[...row.variants,...references]}:row;
  });
  const nativeView=new Map(originalNative.map(row=>[row.id,row]));
  const originalFuture=plannedRowsFor(data.rows.map(row=>nativeView.get(row.id)??row),planning,kind,region);
  const eligibleForPostgame=kind!=='trainer'&&hasRegionalEndgame(region)&&!(region==='HISUI'&&kind==='league');
  const onlyPostgame=eligibleForPostgame&&q.get('fase')==='pos-jogo';
  const hasPhase=row=>regionalPhaseList(row).length>0||row.variants.some(v=>v.kind==='rematch');
  const native=onlyPostgame?originalNative.filter(hasPhase):originalNative;
  const future=onlyPostgame?originalFuture.filter(hasPhase):originalFuture;
  const rows=[...native,...future];
  const regionName=regionNames.get(region)??region;
  const pages=Math.max(1,Math.ceil(rows.length/perPage));
  const wanted=/^[0-9]{1,5}$/.test(q.get('page')??'')?Number(q.get('page')):1;
  const page=Math.min(pages,Math.max(1,wanted));
  const visible=rows.slice((page-1)*perPage,page*perPage);
  const firstFuturePage=Math.floor(native.length/perPage)+1;
  let cardPosition=0;
  const panel=(entries,label)=>entries.length?'<h3 class="battle-group-title">'+label+'</h3><div class="battle-catalog-grid">'+
    entries.map(r=>card(r,playerLevel,regionNames,model,cardPosition++)).join('')+'</div>':'';
  const pagination=pages>1?'<nav aria-label="Páginas de equipes" class="battle-pagination">'+
    (page>1?'<a class="button" href="'+esc(pageUrl(action,region,page-1,onlyPostgame))+'">← Anterior</a>':'')+
    '<span>Página '+page+' de '+pages+'</span>'+(page<pages?'<a class="button" href="'+esc(pageUrl(action,region,page+1,onlyPostgame))+'">Próxima →</a>':'')+'</nav>':'';
  const evidenceCount=data.campaignEvidence?.teams?.filter(x=>x.region===region&&x.kind===kind).length??0;
  const l5Count=region==='PALDEA'&&kind==='trainer'?(data.campaignEvidence?.teams?.filter(x=>x.id.startsWith('paldea-l5-')).length??0):0;
  const sourceIndex=evidenceCount?'<p><a class="text-link" href="#campaign-evidence-heading">Ver '+evidenceCount+' equipes de fonte e QA da região ↓</a></p>':'';
  const notice=data.notices.find(n=>n.id===region);
  const guide=region==='SINNOH'?sinnohGuide[kind]:notice?.href;
  const johtoNote=region==='JOHTO'&&['boss','league'].includes(kind)&&(planning?.records??[]).some(r=>r.variants.some(v=>v.referenceTrainerId))?
    '<p class="data-note">Os times Full Power de Johto são as revanches dos jogos originais. As equipes estão no site como referência, sem confirmação de disponibilidade no Blue.</p>':'';
  const leagueNote=kind==='league'&&region==='HISUI'?'<p class="data-note">Hisui não tem Liga nem Elite Four. Veja Volo, Giratina, Arceus e os desafios de pós-jogo em <a href="/hisui">Hisui · Em planejamento</a>.</p>':kind==='league'&&region==='GALAR'?
    '<p class="data-note">Galar usa a Copa dos Campeões em vez de Elite Four.</p>':'';

  const showPostgame=eligibleForPostgame&&(onlyPostgame||[...originalNative,...originalFuture].some(hasPhase));
  const postgameFilter=showPostgame?'<nav class="battle-region-nav" aria-label="Fase das batalhas"><a href="'+esc(pageUrl(action,region,1))+'"'+(!onlyPostgame?' aria-current="page"':'')+'>Todas</a> <a href="'+esc(pageUrl(action,region,1,true))+'"'+(onlyPostgame?' aria-current="page"':'')+'>Full Power e pós-jogo</a></nav>':'';
  const contextNote=eligibleForPostgame?'<p class="data-note">'+esc(regionalEndgameNote[region])+'</p>':'';
  const emptyReason=onlyPostgame?'Nenhum confronto de pós-jogo tem fonte confirmada nesta seção.':region==='HISUI'&&kind==='league'?'Hisui não tem Liga nem Elite Four nesta edição. Veja os confrontos em Treinadores e Chefes.':notice?.reason??'Ainda não há equipes documentadas nesta seção desta região.';
  const empty='<div class="panel battle-region-empty"><p>'+esc(emptyReason)+'</p>'+
    (guide?'<a class="text-link" href="'+esc(guide)+'">'+(region==='SINNOH'?'Consultar o guia de Sinnoh':'Ver referências da região')+' ↗</a>':'')+'</div>';
  return '<div class="container story-container battle-catalog"><header class="section"><span class="eyebrow">Guia de batalhas</span><h1>'+((region==='GALAR'&&kind==='league')?'Copa dos Campeões e Torneio das Estrelas':(region==='HISUI'&&kind==='boss')?'Chefes, nobres e desafios de Hisui':(region==='ALOLA'&&kind==='boss')?'Kahunas e chefes':titles[kind])+'</h1>'+
    '<p>Escolha uma região para ver as equipes, revanches e dificuldades documentadas.</p>'+
    battleRegionNav(action,regionNames,region)+postgameFilter+'</header>'+regionalImplementationNote(status,region,kind)+'<section class="section" aria-labelledby="battle-region-heading"><div class="battle-region-heading">'+
    '<h2 id="battle-region-heading">'+esc(regionName)+'</h2>'+(region==='HISUI'?'<span class="eyebrow">Em planejamento</span>':'')+'<p class="data-note">'+native.length+' do catálogo Blue · '+future.length+' referências externas</p></div>'+sourceIndex+(l5Count?'<p><a class="text-link" href="#paldea-lote5">Consultar '+l5Count+' fichas de treinadores de campo de Paldea ↓</a></p>':'')+leagueNote+johtoNote+contextNote+
    (native.length?'<p class="data-note battle-region-note">No catálogo Blue, quando confirmado: 70% do maior nível da sua equipe nos três primeiros modos e 90% no Master. Inicial escolhido e Master não são times de revanche.</p>':'')+
    (future.length?'<p class="data-note battle-region-note">O selo Não implementado indica que esta equipe do jogo original ainda não foi confirmada na versão jogável do Blue. Não muda o status do adversário ou de outro time já catalogado.</p>'+
      (page<firstFuturePage?'<p><a class="text-link" href="'+esc(pageUrl(action,region,firstFuturePage,onlyPostgame))+'">Ver as fichas não implementadas →</a></p>':'')+
      '<a class="text-link" href="https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/main/docs/PORTAL_PLANEJAMENTO_BATALHAS_ATE_PALDEA.md">Pesquisa e plano de implementação ↗</a>':'')+
    (planning?.error?'<p class="data-note" role="status">As referências externas não carregaram nesta tentativa. O catálogo Blue continua disponível.</p>':'')+
    (rows.length?panel(visible.filter(r=>!r.planning),'Catálogo Blue')+panel(visible.filter(r=>r.planning),'Roadmap e referências dos jogos originais')+(!native.length&&guide?'<p><a class="text-link" href="'+esc(guide)+'">Consultar o guia da região ↗</a></p>':''):empty)+
    pagination+'</section></div>';
}

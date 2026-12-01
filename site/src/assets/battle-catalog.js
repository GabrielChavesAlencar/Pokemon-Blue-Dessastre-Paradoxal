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
  const id=String(value.species).toUpperCase(),byId=model?.byId;
  const base=byId?.get(value.species)??byId?.get(id);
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
    '<small>'+(value.calculatedLevel?'Nível previsto ':'Nível-base ')+esc(value.level)+'</small>'+
    (value.preview?'<small>Reforço estimado</small>':'')+'</li>';
}
function projectedLabel(percent,raw){
  const v=projectedBattleLevel(percent,raw);
  return v===null?percent+'% do seu maior nível':'Nv. '+v+' · '+percent+'%';
}
function team(variant,index,playerLevel,model){
  const levels=variant.team.map(p=>p.level);
  const min=Math.min(...levels),max=Math.max(...levels),range=min===max?String(min):min+'–'+max;
  const modes=applicableDifficulties(variant);
  const roster=variant.difficulty?'Composição documentada para: '+modes.map(m=>m.label).join(', '):
    modes.length?'Composição-base documentada. O jogo pode ajustar os Pokémon e os golpes.':
    'Níveis da fonte; não há escala por dificuldade confirmada para este perfil.';
  return '<details class="battle-team"'+(index===0?' open':'')+'><summary>'+esc(variant.label)+
    '<span>Nível-base '+esc(range)+(variant.sourceGame?' · '+esc(variant.sourceGame):'')+'</span></summary>'+
    '<p class="data-note">'+esc(roster)+'</p><ul class="battle-party">'+variant.team.map(p=>pokemonCard(p,model)).join('')+'</ul>'+
    (modes.length?'<dl class="battle-modes" aria-label="Nível previsto por dificuldade">'+modes.map(m=>
      '<div><dt>'+m.label+'</dt><dd data-battle-percent="'+m.percent+'">'+esc(projectedLabel(m.percent,playerLevel))+'</dd></div>').join('')+'</dl>':'')+
    '</details>';
}
function previewHref(path,mode,playerLevel){
  const q=new URLSearchParams({modo:mode});const v=level(playerLevel);if(v!==null)q.set('nivel',v);
  return path+'?'+q.toString();
}
function card(row,playerLevel,regionNames,model){
  const title=row.href?'<a href="'+esc(row.href)+'">'+esc(row.name)+'</a>':esc(row.name);
  const terms=[regionNames.get(row.region)??row.region,row.roleLabel||roles[row.role],row.area].filter(Boolean);
  const scales=row.variants.some(v=>applicableDifficulties(v).length);
  const rematch=['gym','elite','champion'].includes(row.role)&&!row.variants.some(v=>v.kind==='rematch')?
    '<p class="data-note">2º time de revanche: não confirmado nesta fonte.</p>':'';
  const estimate=row.origin==='decades-pbs'&&row.role==='trainer'&&row.href
    ?'<details class="battle-preview" data-battle-estimate="'+esc(row.href.slice('/treinadores/'.length))+'"><summary>Prévia de composição por dificuldade</summary><p class="data-note">Esta simulação não é uma escalação confirmada pelo jogo.</p><div class="battle-estimate-output" aria-live="polite"></div><div>'+
      difficulties.map(d=>'<a class="text-link" data-battle-preview="'+d.id+'" data-battle-path="'+esc(row.href)+'" href="'+
        esc(previewHref(row.href,d.id,playerLevel))+'">'+d.label+' ↗</a>').join('')+'</div></details>':'';
  return '<article class="panel battle-catalog-card"><h2>'+title+'</h2><p>'+esc(terms.join(' · '))+'</p>'+
    '<p class="data-note">'+esc(originLabels[row.origin]??row.origin)+'</p>'+
    (scales?'<details class="battle-simulation"><summary>Calcular níveis desta ficha</summary><label>Maior nível da sua equipe (sem ovos) <input type="number" min="1" max="100" step="1" inputmode="numeric" data-battle-player value="'+esc(playerLevel??'')+'" aria-label="'+esc('Maior nível da equipe contra '+row.name)+'"></label><p class="data-note">Só muda a estimativa de nível. Nenhum time é ocultado.</p></details>':'')+
    row.variants.map((v,index)=>team(v,index,playerLevel,model)).join('')+estimate+rematch+'</article>';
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
function pageUrl(path,region,page){
  const query=new URLSearchParams();
  if(region)query.set('regiao',region.toLowerCase());
  if(page>1)query.set('page',page);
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

export function battleCatalogPage(data,{url,kind='trainer',model}={}){
  if(!Object.hasOwn(paths,kind))kind='trainer';
  const q=params(url),action=paths[kind];
  const requested=(q.get('regiao')||q.get('region')||'').trim().toUpperCase();
  const regionNames=new Map([...data.notices,...data.regions].map(x=>[x.id,x.name]));
  // Old region links remain valid. Other legacy filter parameters do not hide teams.
  const region=regionNames.has(requested)?requested:
    regionOrder.find(id=>regionNames.has(id)&&battleCatalogRows(data,kind,id).length)??regionNames.keys().next().value??'KANTO';
  const playerLevel=level(q.get('player'));
  const rows=battleCatalogRows(data,kind,region);
  const regionName=regionNames.get(region)??region;
  const pages=Math.max(1,Math.ceil(rows.length/perPage));
  const wanted=/^[0-9]{1,5}$/.test(q.get('page')??'')?Number(q.get('page')):1;
  const page=Math.min(pages,Math.max(1,wanted));
  const pagination=pages>1?'<nav aria-label="Páginas de equipes" class="battle-pagination">'+
    (page>1?'<a class="button" href="'+esc(pageUrl(action,region,page-1))+'">← Anterior</a>':'')+
    '<span>Página '+page+' de '+pages+'</span>'+(page<pages?'<a class="button" href="'+esc(pageUrl(action,region,page+1))+'">Próxima →</a>':'')+'</nav>':'';
  const notice=data.notices.find(n=>n.id===region);
  const guide=region==='SINNOH'?sinnohGuide[kind]:notice?.href;
  const empty='<div class="panel battle-region-empty"><p>'+esc(notice?.reason??'Ainda não há equipes documentadas nesta seção desta região.')+'</p>'+
    (guide?'<a class="text-link" href="'+esc(guide)+'">'+(region==='SINNOH'?'Consultar o guia de Sinnoh':'Ver referências da região')+' ↗</a>':'')+'</div>';
  return '<div class="container story-container battle-catalog"><header class="section"><span class="eyebrow">Guia de batalhas</span><h1>'+titles[kind]+'</h1>'+
    '<p>Escolha uma região para ver as equipes, revanches e dificuldades documentadas.</p>'+
    battleRegionNav(action,regionNames,region)+'</header><section class="section" aria-labelledby="battle-region-heading"><div class="battle-region-heading">'+
    '<h2 id="battle-region-heading">'+esc(regionName)+'</h2><p class="data-note">'+rows.length+' '+(rows.length===1?'adversário':'adversários')+' no catálogo</p></div>'+
    (rows.length?'<p class="data-note battle-region-note">Quando a fonte confirma a regra da campanha, a estimativa usa 70% do maior nível da sua equipe nos três primeiros modos e 90% no Master. Inicial escolhido e Master não são times de revanche.</p>'+
      '<div class="battle-catalog-grid">'+rows.slice((page-1)*perPage,page*perPage).map(r=>card(r,playerLevel,regionNames,model)).join('')+'</div>':empty)+
    pagination+'</section></div>';
}

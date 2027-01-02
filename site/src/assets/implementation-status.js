import {esc} from './utils.js';

const ENDPOINT='/data/implementation-status.json';
const REPOSITORY='https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/';
const RECENT_FIELDS={map:'Localizações',trainer:'Treinadores',boss:'Chefes e líderes de ginásio',league:'Liga e pós-jogo'};
const ID=/^[a-z][a-z0-9-]*$/;
const FIELDS=[
  ['programmed','Programação'],
  ['maps','Mapas jogáveis'],
  ['tested','Testado']
];
const VIEWS=[
  ['','Visão geral',null],
  ['programacao','Programação','programmed'],
  ['mapas','Mapas jogáveis','maps'],
  ['testes','Testes','tested']
];
const DESCRIPTION={
  programmed:'Etapas com o código do seu recorte concluído. Código pronto em ramo de trabalho conta mesmo sem integração.',
  maps:'Áreas acessíveis em uma versão do jogo, com entrada ou percurso funcional. Não precisam ter passado em todos os testes. Terreno pronto sem acesso não conta.',
  tested:'Aceites no jogo conforme o registro de cada região. Testes sintéticos não contam.'
};
const percentFormat=new Intl.NumberFormat('pt-BR',{style:'percent',maximumFractionDigits:2});
const countFormat=new Intl.NumberFormat('pt-BR');
const dateFormat=new Intl.DateTimeFormat('pt-BR',{day:'2-digit',month:'long',year:'numeric',timeZone:'UTC'});

function sourceUrl(value){
  if(typeof value!=='string'||!value.startsWith(REPOSITORY))return null;
  try{
    const url=new URL(value);
    return url.origin==='https://github.com'&&url.href.startsWith(REPOSITORY)?url.href:null;
  }catch{return null;}
}

function validMeasurement(m,kind){
  if(!m||typeof m.scope!=='string'||!m.scope||typeof m.description!=='string')return false;
  if(m.minimum!==undefined&&(kind!=='maps'||typeof m.minimum!=='boolean'||(m.minimum&&!(m.done>0))))return false;
  if(m.done===null&&m.total===null)return true;
  if(m.total===null)return kind==='maps'&&Number.isSafeInteger(m.done)&&m.done>=0;
  return Number.isSafeInteger(m.done)&&Number.isSafeInteger(m.total)&&m.done>=0&&m.total>0&&m.done<=m.total;
}

export function validateImplementationStatus(data){
  const date=typeof data?.asOf==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(data.asOf)
    ?new Date(data.asOf+'T00:00:00Z'):null;
  if(data?.version!==3||!date||!Number.isFinite(date.getTime())||date.toISOString().slice(0,10)!==data.asOf||
     !Array.isArray(data.regions)||!data.regions.length)throw new Error('implementation-status-invalid');
  const seen=new Set();
  for(const r of data.regions){
    if(typeof r?.id!=='string'||!ID.test(r.id)||seen.has(r.id)||
       typeof r.name!=='string'||!r.name||typeof r.track!=='string'||
       (r.detail!==undefined&&typeof r.detail!=='string')||
       (r.recent!==undefined&&(!r.recent||typeof r.recent!=='object'||Array.isArray(r.recent)||
         Object.entries(r.recent).some(([key,value])=>!Object.hasOwn(RECENT_FIELDS,key)||typeof value!=='string'||!value)))||
       Object.hasOwn(r,'planned')||!FIELDS.every(([f])=>validMeasurement(r[f],f))||
       !Array.isArray(r.sources)||!r.sources.length||
       r.sources.some(s=>typeof s?.label!=='string'||!s.label||!sourceUrl(s.url))){
      throw new Error('implementation-status-invalid-region');
    }
    seen.add(r.id);
  }
  return data;
}

export async function loadImplementationStatus(fetcher=globalThis.fetch){
  const response=await fetcher(ENDPOINT);
  if(!response.ok)throw new Error('implementation-status-unavailable');
  return validateImplementationStatus(await response.json());
}

function measurement(label,kind,m,region){
  const known=m.done!==null&&m.total!==null;
  const ratio=known?m.done/m.total:null;
  const display=known?(m.minimum?'≥ ':'')+percentFormat.format(ratio):
    m.done!==null?(m.minimum?'≥ ':'')+countFormat.format(m.done)+' '+(m.done===1?'mapa':'mapas'):'N/D';
  const count=known?(m.minimum?'Pelo menos ':'')+countFormat.format(m.done)+' de '+countFormat.format(m.total):
    m.done!==null?(m.minimum?'Pelo menos ':'')+countFormat.format(m.done)+' '+(m.done===1?'mapa jogável':'mapas jogáveis')+' · total sem medição':
      'Sem contagem confirmada';
  const id='implementation-'+region+'-'+kind;
  const bar=known
    ?'<progress id="'+id+'" value="'+m.done+'" max="'+m.total+'" aria-labelledby="'+id+'-title" aria-describedby="'+id+'-scope '+id+'-description">'+
      esc(count+' — '+display)+'</progress>'
    :'<div class="impl-track-unknown" aria-hidden="true"></div>';
  return '<div class="impl-metric impl-metric--'+kind+'"><div class="impl-metric-head"><h3 id="'+id+'-title">'+esc(label)+
    '</h3><strong>'+esc(display)+'</strong></div>'+bar+'<p id="'+id+'-scope" class="impl-scope"><strong>'+esc(count)+'</strong> · '+
    esc(m.scope)+'</p><p id="'+id+'-description" class="impl-description">'+esc(m.description)+'</p></div>';
}

function recentNotes(r,section){
  const entries=Object.entries(r.recent??{}).filter(([key])=>!section||key===section);
  if(!entries.length)return '';
  const list='<ul>'+entries.map(([key,value])=>'<li><strong>'+esc(RECENT_FIELDS[key])+':</strong> '+esc(value)+'</li>').join('')+'</ul>';
  return '<div class="impl-detail"><strong>Atualização de desenvolvimento · 02/01/2027</strong>'+
    '<p class="data-note">Registros locais de integração e QA; não é uma nova versão pública do jogo.</p>'+list+'</div>';
}
function siteDate(value){return dateFormat.format(new Date(value+'T00:00:00Z'));}

export function implementationStatusPage(data,requestedView=''){
  const {asOf,regions}=validateImplementationStatus(data);
  const [view,,filter]=VIEWS.find(([id])=>id===requestedView)||VIEWS[0];
  const fields=filter?FIELDS.filter(([key])=>key===filter):FIELDS;
  const nav='<nav class="impl-tabs" aria-label="Frentes de implementação">'+VIEWS.map(([id,label])=>
    '<a href="/status-implementacao'+(id?'?visao='+id:'')+'"'+(id===view?' aria-current="page"':'')+
    '>'+esc(label)+'</a>').join('')+'</nav>';
  const cards=regions.map(r=>'<section class="impl-card" id="status-'+r.id+'" aria-labelledby="status-title-'+r.id+'">'+
    '<header><p class="impl-kicker">'+esc(r.id==='hisui'?'Em planejamento · '+r.track:r.track)+'</p><h2 id="status-title-'+r.id+'">'+esc(r.name)+'</h2></header>'+
    '<div class="impl-metrics'+(filter?' impl-metrics--single':'')+'">'+fields.map(([key,label])=>measurement(label,key,r[key],r.id)).join('')+'</div>'+
    (r.detail&&(!filter||filter==='programmed')?'<p class="impl-detail">'+esc(r.detail)+'</p>':'')+
    (!filter?recentNotes(r):'')+
    (r.id==='paldea'?'<p><a class="text-link" href="/paldea">Ver o progresso no MapID Android</a></p>':'')+
    '<footer class="impl-sources"><strong>Fontes</strong><ul>'+r.sources.map(s=>'<li><a href="'+esc(sourceUrl(s.url))+
      '">'+esc(s.label)+'</a></li>').join('')+'</ul></footer></section>').join('');
  return '<div class="container implementation-status"><header class="impl-intro"><span class="impl-kicker">Acompanhamento regional</span>'+
    '<h1>Status de implementação</h1><p>Acompanhe separadamente o código escrito, os mapas que já dá para jogar e os testes no jogo.</p>'+
    '<p class="impl-as-of">Dados de <time datetime="'+esc(asOf)+'">'+esc(siteDate(asOf))+'</time>.</p></header>'+
    nav+'<dl class="impl-legend'+(filter?' impl-legend--single':'')+'">'+fields.map(([key,label])=>
      '<div><dt>'+esc(label)+'</dt><dd>'+esc(DESCRIPTION[key])+'</dd></div>').join('')+'</dl>'+
    '<p class="impl-note">Cada barra tem seu próprio recorte. Mapas de uma prévia jogável aparecem como prévia, não como parte da versão pública. Se a contagem for parcial, ela aparece como mínimo confirmado. <strong>N/D</strong> não significa 0%.</p>'+
    '<div class="impl-regions">'+cards+'</div></div>';
}

// Shared regional indicators: the requested catalog pages use the same audited
// measurements as the dashboard instead of inventing a region-wide percentage.
export function regionalImplementationNote(data,region,section){
  if(!data)return '';
  const {asOf,regions}=validateImplementationStatus(data);
  const r=regions.find(x=>x.id===String(region).toLowerCase());
  if(!r)return '';
  return '<section class="panel implementation-status regional-progress" aria-label="Progresso regional"><h3>Progresso de '+esc(r.name)+'</h3>'+
    '<p class="data-note">Dados de '+esc(siteDate(asOf))+' · recortes separados; não é um percentual geral da campanha.</p>'+
    '<div class="impl-metrics">'+measurement('Programação','programmed',r.programmed,r.id)+
    measurement('Mapas jogáveis','maps',r.maps,r.id)+'</div>'+
    (r.detail?'<p class="data-note">'+esc(r.detail)+'</p>':'')+recentNotes(r,section)+
    '<p><a class="text-link" href="/status-implementacao#status-'+esc(r.id)+'">Ver testes, critérios e fontes ↗</a></p></section>';
}

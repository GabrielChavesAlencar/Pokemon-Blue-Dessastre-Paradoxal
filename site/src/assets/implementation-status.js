import {esc} from './utils.js';

const ENDPOINT='/data/implementation-status.json';
const REPOSITORY='https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/';
const ID=/^[a-z][a-z0-9-]*$/;
const FIELDS=[
  ['planned','Planejado'],
  ['programmed','Programado'],
  ['tested','Testado']
];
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

function validMeasurement(m){
  if(!m||typeof m.scope!=='string'||!m.scope||typeof m.description!=='string')return false;
  if(m.done===null&&m.total===null)return true;
  return Number.isSafeInteger(m.done)&&Number.isSafeInteger(m.total)&&m.done>=0&&m.total>0&&m.done<=m.total;
}

export function validateImplementationStatus(data){
  const date=typeof data?.asOf==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(data.asOf)
    ?new Date(data.asOf+'T00:00:00Z'):null;
  if(data?.version!==1||!date||!Number.isFinite(date.getTime())||date.toISOString().slice(0,10)!==data.asOf||
     !Array.isArray(data.regions)||!data.regions.length)throw new Error('implementation-status-invalid');
  const seen=new Set();
  for(const r of data.regions){
    if(typeof r?.id!=='string'||!ID.test(r.id)||seen.has(r.id)||
       typeof r.name!=='string'||!r.name||typeof r.track!=='string'||
       (r.detail!==undefined&&typeof r.detail!=='string')||
       !FIELDS.every(([f])=>validMeasurement(r[f]))||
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
  const known=m.done!==null;
  const ratio=known?m.done/m.total:null;
  const display=known?percentFormat.format(ratio):'N/D';
  const count=known?countFormat.format(m.done)+' de '+countFormat.format(m.total):'Sem contagem publicada';
  const id='implementation-'+region+'-'+kind;
  const bar=known
    ?'<progress id="'+id+'" value="'+m.done+'" max="'+m.total+'" aria-labelledby="'+id+'-title" aria-describedby="'+id+'-scope '+id+'-description">'+
      esc(count+' — '+display)+'</progress>'
    :'<div class="impl-track-unknown" aria-hidden="true"></div>';
  return '<div class="impl-metric impl-metric--'+kind+'"><div class="impl-metric-head"><h3 id="'+id+'-title">'+esc(label)+
    '</h3><strong>'+esc(display)+'</strong></div>'+bar+'<p id="'+id+'-scope" class="impl-scope"><strong>'+esc(count)+'</strong> · '+
    esc(m.scope)+'</p><p id="'+id+'-description" class="impl-description">'+esc(m.description)+'</p></div>';
}

function siteDate(value){return dateFormat.format(new Date(value+'T00:00:00Z'));}

export function implementationStatusPage(data){
  const {asOf,regions}=validateImplementationStatus(data);
  const cards=regions.map(r=>'<section class="impl-card" id="status-'+r.id+'" aria-labelledby="status-title-'+r.id+'">'+
    '<header><p class="impl-kicker">'+esc(r.track)+'</p><h2 id="status-title-'+r.id+'">'+esc(r.name)+'</h2></header>'+
    '<div class="impl-metrics">'+FIELDS.map(([key,label])=>measurement(label,key,r[key],r.id)).join('')+'</div>'+
    (r.detail?'<p class="impl-detail">'+esc(r.detail)+'</p>':'')+
    '<footer class="impl-sources"><strong>Fontes</strong><ul>'+r.sources.map(s=>'<li><a href="'+esc(sourceUrl(s.url))+
      '">'+esc(s.label)+'</a></li>').join('')+'</ul></footer></section>').join('');
  return '<div class="container implementation-status"><header class="impl-intro"><span class="impl-kicker">Acompanhamento regional</span>'+
    '<h1>Status de implementação</h1><p>Veja o que já entrou no roteiro, o que foi programado e o que passou por testes no jogo.</p>'+
    '<p class="impl-as-of">Dados de <time datetime="'+esc(asOf)+'">'+esc(siteDate(asOf))+'</time>.</p></header>'+
    '<dl class="impl-legend"><div><dt>Planejado</dt><dd>Etapas com escopo documentado.</dd></div>'+
    '<div><dt>Programado</dt><dd>Código concluído no recorte indicado, sem pressupor teste ou publicação.</dd></div>'+
    '<div><dt>Testado</dt><dd>Aceite integral conforme o registro. Testes sintéticos não contam.</dd></div></dl>'+
    '<p class="impl-note">O total abaixo de cada barra indica o que está sendo contado. Recortes diferentes não são diretamente comparáveis. <strong>N/D</strong> significa que não há uma medição comprovada; não é 0%.</p>'+
    '<div class="impl-regions">'+cards+'</div></div>';
}

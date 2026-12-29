import {esc} from './utils.js';

const labels={
  'qa-source':'Programado em QA',
  'qa-mounted':'Montado em cópia de teste Windows',
  'qa-tested':'Teste jogado em QA Windows',
  android:'Aplicado no Android'
};
const types={BUG:'Inseto',GRASS:'Planta',ELECTRIC:'Elétrico',WATER:'Água',NORMAL:'Normal',GHOST:'Fantasma',PSYCHIC:'Psíquico',ICE:'Gelo',GROUND:'Terra',STEEL:'Aço',FLYING:'Voador',DRAGON:'Dragão',ROCK:'Pedra'};
const sourceURL=(s)=>'https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/'+s.ref+'/'+s.path;
const source=(s)=>'<a class="text-link" href="'+esc(sourceURL(s))+'">Ver evidência ↗</a>';
const regionHref=(path,region)=>path+'?regiao='+encodeURIComponent(region.toLowerCase());

export function campaignEvidencePanel(catalog,region,kind){
  const data=catalog.campaignEvidence;
  if(data?.schema!==1)return '';
  const roster=data.teams.filter(x=>x.region===region&&x.kind===kind);
  const relatedMaps=kind==='map'?data.maps.filter(x=>x.region===region):[];
  const planned=data.roadmap.filter(x=>x.region===region&&x.scope===kind);
  const showEndgame=kind==='boss'||kind==='league';
  if(!roster.length&&!relatedMaps.length&&!planned.length&&!showEndgame)return '';
  const roles=kind==='boss'?['gym']:['elite','champion'];
  const supported=showEndgame?catalog.rows.filter(x=>x.region===region&&roles.includes(x.role)).flatMap(x=>x.variants.filter(y=>y.kind==='rematch')):[];
  const endgame=showEndgame?'<p class="data-note">'+(supported.length?
    '<strong>Endgame:</strong> '+supported.length+' '+(supported.length===1?'time de revanche documentado':'times de revanche documentados')+' no Catálogo Blue desta seção.':
    '<strong>Endgame:</strong> sem time de revanche confirmado para esta seção no catálogo Blue. Consulte o roadmap e as referências abaixo, quando disponíveis.')+'</p>':'';
  const notApplicable=showEndgame&&(region==='HISUI'||(kind==='league'&&region==='GALAR'));
  const cards=roster.map(x=>'<details class="panel"><summary><strong>'+esc(x.name)+'</strong> · '+esc(x.area)+
    ' <span class="data-note">('+esc(labels[x.status])+')</span></summary><p>'+esc(labels[x.status])+(x.map?' · MapID '+x.map:'')+
    ' · '+(x.kind==='trainer'?'Treinador':'Equipe-base do desafio')+'</p><ul>'+x.team.map(p=>'<li>'+
    esc(p.species==='MRMIME'?'Mr. Mime':p.species[0]+p.species.slice(1).toLowerCase())+' · Nv. de referência '+p.level+
    (p.form?' · forma '+p.form:'')+(p.tera?' · Tera '+esc(types[p.tera]??p.tera):'')+'</li>').join('')+'</ul>'+
    (x.note?'<p>'+esc(x.note)+'</p>':'')+source(x.source)+'</details>').join('');
  const places=relatedMaps.map(x=>'<li><strong>'+esc(x.name)+'</strong> · '+esc(labels[x.status])+
    '<br><small>MapIDs '+esc(x.ids.join(', '))+'</small><br>'+esc(x.note)+' '+source(x.source)+'</li>').join('');
  const todo=planned.map(x=>'<li>'+esc(x.label)+' '+source(x.source)+'</li>').join('');
  const cross=kind==='map'?'<p><a class="text-link" href="'+regionHref('/treinadores',region)+'">Treinadores</a> · <a class="text-link" href="'+regionHref('/chefes',region)+'">Ginásios</a> · <a class="text-link" href="'+regionHref('/liga',region)+'">Liga</a></p>':'';
  return '<section class="section" aria-labelledby="campaign-evidence-heading"><h3 id="campaign-evidence-heading">Evidências da campanha</h3>'+
    '<p class="data-note">Verificação de '+esc(data.date.split('-').reverse().join('/'))+'. Cópia de teste, fonte de QA e instalação publicada são estados diferentes.</p>'+
    (notApplicable?'':endgame)+(places?'<ul>'+places+'</ul>':'')+cross+
    (cards?'<h4>Equipes com fonte no projeto</h4><p class="data-note">Estas equipes de QA ou fontes de referência não entram na contagem do Catálogo Blue nesta página. Os níveis são os valores da fonte e podem ser recalculados no jogo.</p><div class="battle-catalog-grid">'+cards+'</div>':'')+
    (todo?'<h4>Roadmap · ainda sem confirmação na entrega principal</h4><ul>'+todo+'</ul>':'')+'</section>';
}

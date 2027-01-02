import {esc,normalize} from './utils.js';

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

export function campaignEvidencePanel(catalog,region,kind,query){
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
  const renderCard=x=>'<details class="panel"><summary><strong>'+esc(x.name)+'</strong> · '+esc(x.area)+
    ' <span class="data-note">('+esc(labels[x.status])+')</span></summary><p>'+esc(labels[x.status])+(x.map?' · MapID '+x.map:'')+
    ' · '+(x.kind==='trainer'?'Treinador':'Equipe-base do desafio')+'</p><ul>'+x.team.map(p=>'<li>'+
    esc(p.species==='MRMIME'?'Mr. Mime':p.species[0]+p.species.slice(1).toLowerCase())+' · Nv. de referência '+p.level+
    (p.form?' · forma '+p.form:'')+(p.tera?' · Tera '+esc(types[p.tera]??p.tera):'')+'</li>').join('')+'</ul>'+
    (x.note?'<p>'+esc(x.note)+'</p>':'')+source(x.source)+'</details>';
  const lot5=roster.filter(x=>x.region==='PALDEA'&&x.id.startsWith('paldea-l5-'));
  const cards=roster.filter(x=>!lot5.includes(x)).map(renderCard).join('');
  const mapGroups=new Map();
  for(const row of lot5){if(!mapGroups.has(row.map))mapGroups.set(row.map,[]);mapGroups.get(row.map).push(row);}
  const search=String(query?.get?.('treinador')??'').slice(0,100),map=String(query?.get?.('mapa')??'');
  const selected=lot5.filter(x=>(!mapGroups.has(Number(map))||x.map===Number(map))&&
    (!search||normalize([x.name,x.area,x.note,...x.team.map(p=>p.species)].join(' ')).includes(normalize(search))));
  const shown=new Map();
  for(const row of selected){if(!shown.has(row.map))shown.set(row.map,[]);shown.get(row.map).push(row);}
  const lot5Panel=lot5.length?'<section class="panel" id="paldea-lote5"><h4>Treinadores de campo · Lote 5 de Paldea</h4>'+
    '<p><strong>'+lot5.length+' fichas · '+mapGroups.size+' MapIDs · '+lot5.reduce((n,x)=>n+x.team.length,0)+' Pokémon nas equipes-base</strong></p>'+
    '<p class="data-note">Programados e instalados em conjunto. Cada ficha mostra a fonte R110, não a equipe ou nível escalado confirmado na versão atual. 56 vitórias distintas históricas, sem identificação individual neste recorte.</p>'+
    '<form class="location-toolbar" data-paldea-field-filters method="get" action="/treinadores#paldea-lote5"><input type="hidden" name="regiao" value="paldea">'+
    '<label class="search-field"><span>Treinador ou Pokémon</span><input type="search" name="treinador" maxlength="100" value="'+esc(search)+'" placeholder="Buscar nome ou Pokémon" aria-label="Buscar treinador ou Pokémon"></label>'+
    '<label class="select-field"><span>Mapa</span><select name="mapa" aria-label="Filtrar por mapa"><option value="">Todos os mapas</option>'+
    [...mapGroups].map(([id,group])=>'<option value="'+id+'"'+(String(id)===map?' selected':'')+'>'+esc(group[0].area)+' · '+id+'</option>').join('')+
    '</select></label><button class="button button-secondary" type="submit">Filtrar</button><a class="text-link" href="/treinadores?regiao=paldea#paldea-lote5">Limpar</a></form>'+
    '<p class="data-note">'+selected.length+' de '+lot5.length+' fichas encontradas.</p>'+
    (shown.size?[...shown].map(([id,group])=>'<details class="panel"'+(search||map?' open':'')+'><summary><strong>'+esc(group[0].area)+'</strong> · MapID '+id+' · '+group.length+' fichas</summary><div class="battle-catalog-grid">'+group.map(renderCard).join('')+'</div></details>').join(''):'<p>Nenhuma ficha corresponde aos filtros.</p>')+'</section>':'';
  const places=relatedMaps.map(x=>'<li><strong>'+esc(x.name)+'</strong> · '+esc(labels[x.status])+
    '<br><small>MapIDs '+esc(x.ids.join(', '))+'</small><br>'+esc(x.note)+' '+source(x.source)+'</li>').join('');
  const todo=planned.map(x=>'<li>'+esc(x.label)+' '+source(x.source)+'</li>').join('');
  const cross=kind==='map'?'<p><a class="text-link" href="'+regionHref('/treinadores',region)+'">Treinadores</a> · <a class="text-link" href="'+regionHref('/chefes',region)+'">Ginásios</a> · <a class="text-link" href="'+regionHref('/liga',region)+'">Liga</a></p>':'';
  return '<section class="section" aria-labelledby="campaign-evidence-heading"><h3 id="campaign-evidence-heading">Evidências da campanha</h3>'+
    '<p class="data-note">Verificação de '+esc(data.date.split('-').reverse().join('/'))+'. Cópia de teste, fonte de QA e instalação publicada são estados diferentes.</p>'+
    (notApplicable?'':endgame)+(places?'<ul>'+places+'</ul>':'')+cross+
    (cards?'<h4>Equipes com fonte no projeto</h4><p class="data-note">Estas equipes de QA ou fontes de referência não entram na contagem do Catálogo Blue nesta página. Os níveis são os valores da fonte e podem ser recalculados no jogo.</p><div class="battle-catalog-grid">'+cards+'</div>':'')+
    lot5Panel+(todo?'<h4>Roadmap · ainda sem confirmação na entrega principal</h4><ul>'+todo+'</ul>':'')+'</section>';
}

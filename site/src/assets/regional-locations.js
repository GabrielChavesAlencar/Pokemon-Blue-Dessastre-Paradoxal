import {regionalImplementationNote} from './implementation-status.js';
import {esc,icon,normalize,pokemonPath,sprite} from './utils.js';
import {regionPicker} from './regions.js';
import {atlasMap} from './regional-atlas-maps.js';
import {originalPokemon,originalSpecies} from './original-encounters.js';

export const regionalLocationIds = Object.freeze(['kanto','johto','hoenn','sinnoh','unova','kalos']);
export const regionalEventLocationIds = Object.freeze(['alola','galar','paldea','hisui']);
const badge={catalog:'Catálogo da fonte',pilot:'Dados do piloto',scenario:'Somente cenário',
  review:'Em revisão',source:'Prévia em código',planned:'Referência planejada',
  'device-preview':'Prévia jogável no Android',qa:'Teste parcial no Windows',reference:'Subárea de referência'};
const atlasBadges={...badge,source:'Programação parcial',planned:'Roadmap',design:'Arte aprovada',
  'installed-preview':'Incluído na prévia Android'};
const badgesFor=region=>region==='hisui'?{...atlasBadges,planned:'Em planejamento',reference:'Em planejamento · Referência'}:region==='galar'?{...atlasBadges,qa:'Checagem parcial em QA'}:['alola','paldea'].includes(region)?atlasBadges:badge;
const areaBadge=(region,a)=>badgesFor(region)[a.status];
const guides={sinnoh:'/sinnoh?aba=areas',unova:'/unova/areas'};
const pageSize=18;
let catalog;
export async function loadRegionalLocations(fetcher=fetch) {
  if(!catalog){
    const response=await fetcher('/data/regional-locations.json');
    if(!response.ok) throw new Error('atlas indisponível');
    const parsed=await response.json();
    if(parsed.schema!==1||![...regionalLocationIds,...regionalEventLocationIds].every(r=>Array.isArray(parsed.regions?.[r]?.areas)))
      throw new Error('atlas inválido');
    catalog=parsed;
  }
  return catalog;
}
const urlFor=(region,params={})=>{
  const search=new URLSearchParams({regiao:region});
  for(const [k,v] of Object.entries(params)) if(v)search.set(k,v);
  return '/localizacoes?'+search.toString();
};
const resolved=(model,id)=>model.byId.get(id)??model.byId.get(id.toUpperCase());
const types=new Set(['todos','tabelas','originais','referencias','sem-tabela','sem-referencia','nao-aplicavel']);
const unique=ids=>[...new Set(ids)];
const encounterIds=a=>unique(a.methods.flatMap(m=>m.slots.map(slot=>slot[0])));
const references=a=>unique([...(a.references??[]),...(a.gifts??[]),...(a.events??[]).map(x=>x.species)]);
const values=a=>unique([...encounterIds(a),...references(a)]);
export function filterRegionalLocations(areas,model,{q='',kind='todos'}={}) {
  const text=normalize(q);
  return areas.filter(a=>
    (kind==='tabelas'?a.methods.length>0:kind==='originais'?!!a.originalEncounters:kind==='referencias'?references(a).length>0||!!a.originalEncounters:
       kind==='sem-tabela'?a.methods.length===0:
       kind==='sem-referencia'?a.originalEncounterState==='unverified':
       kind==='nao-aplicavel'?a.originalEncounterState==='not-applicable':true) &&
    (!text||normalize(a.name).includes(text)||values(a).some(id=>normalize(resolved(model,id)?.name??id).includes(text))||
       originalSpecies(a).some(p=>normalize(p.name).includes(text)||normalize(originalPokemon(model,p)?.pokemon.name??'').includes(text))));
}
function imageMarkup(region,a){
  const {label,html}=atlasMap(region,a);
  return `<div class="location-card-map atlas-card-map">${html}<span class="atlas-map-label">${esc(a.island??label)}</span><span class="location-variants">${esc(areaBadge(region,a))}</span></div>`;
}
const iconSprite=(model,id)=>{
  const p=resolved(model,id);
  return p?`<img src="${esc(sprite(p))}" alt="${esc(p.name)}" title="${esc(p.name)}" width="40" height="40" loading="lazy" decoding="async"/>`:'';
};
function card(region,a,model,back){
  const count=encounterIds(a).length, reference=references(a).length;
  const original=originalSpecies(a), special=a.originalEncounterState;
  const preview=values(a).filter(id=>resolved(model,id)).slice(0,4);
  const originalPreview=preview.length?[]:original.map(p=>originalPokemon(model,p)).filter(hit=>hit&&!hit.form).map(hit=>hit.pokemon).slice(0,4);
  const originalCount=original.length?`${original.length} ${original.length===1?'referência selvagem':'referências selvagens'} no original`:'';
  const originalGap=special==='not-applicable'?'Sem tabela selvagem aplicável nesta ficha':special==='unverified'?'Sem referência verificada para esta ficha':'';
  const line=a.methods.length?unique(a.methods.map(m=>m.label)).slice(0,3).join(' · '):
    a.gifts?.length?(region==='alola'&&a.status==='device-preview'?'Iniciais da prévia':'Iniciais planejados'):a.events?.length?'Eventos documentados':reference?'Espécies de referência':original.length?'Pokémon do jogo original':a.island?(a.status==='planned'?'Sem acesso confirmado no Blue':'Ver escopo da área'):'Sem tabela de encontros no catálogo';
  const countLabel=count?`${count} ${count===1?'espécie':'espécies'} no catálogo`
    :reference?`${reference} ${reference===1?'referência':'referências'}`:originalCount||originalGap||'Sem dados confirmados';
  return `<a class="location-card atlas-card" href="${esc(urlFor(region,{...back,area:a.id}))}">
    ${imageMarkup(region,a)}<div class="location-card-copy">
    <h3>${esc(a.name)} ${icon('arrow')}</h3><p>${esc(line)}</p>
    <div class="location-sprites atlas-card-sprites">${preview.map(id=>iconSprite(model,id)).join('')}${originalPreview.map(p=>`<img src="${esc(sprite(p))}" alt="${esc(p.name)}" width="40" height="40" loading="lazy" decoding="async"/>`).join('')}<span>${esc(countLabel)}${count&&originalCount?' · '+esc(originalCount):''}</span></div></div></a>`;
}
function chipList(model,ids){
  return `<div class="atlas-reference-list">${ids.map(id=>{
    const p=resolved(model,id),label=p?.name??id;
    return p?`<a class="filter-chip" href="${esc(pokemonPath(p))}">${iconSprite(model,id)} ${esc(label)}</a>`:`<span class="filter-chip">${esc(label)}</span>`;
  }).join('')}</div>`;
}
function originalPanel(a,model){
  const data=a.originalEncounters;
  const originalSourceLinks=sources=>`<p class="atlas-source-links">${sources.map(src=>`<a class="text-link" href="${esc(src.url)}" target="_blank" rel="noopener noreferrer">${esc(src.label)} ↗</a>`).join(' ')}</p>`;
  if(!data){
    if(a.originalEncounterNote){
      const heading=a.originalEncounterState==='not-applicable'?'Sem tabela selvagem para esta ficha':'Ainda sem referência exata';
      return `<section class="panel atlas-references"><h2>${heading}</h2><p>${esc(a.originalEncounterNote)}</p>${originalSourceLinks(a.originalEncounterSources??[])}</section>`;
    }
    if(a.originalEncounterState==='not-applicable')
      return '<p class="data-note">Não se aplica a encontros selvagens nesta ficha de cidade, serviço, interior ou cenário de história. Isso não descreve eventuais Pokémon de evento ou de presente.</p>';
    if(a.originalEncounterState==='unverified')
      return '<p class="data-note">Ainda não há referência de encontros selvagens verificada para esta ficha exata. Isso não significa que não existam encontros.</p>';
    return '';
  }
  const first=data.groups.find(g=>/grama|solo|habitat|vis[ií]ve|livres|comun/i.test(g.label))??data.groups[0];
  const groups=[first,...data.groups.filter(g=>g!==first)];
  return `<section class="panel atlas-references"><h2>Pokémon selvagens nos jogos originais</h2>
    <p>Referência dos jogos originais, não confirmada no Blue. A lista reúne os registros da fonte para a área; clima, horário ou progresso podem mudar a disponibilidade.</p>
    ${data.note?`<p>${esc(data.note)}</p>`:''}
    ${groups.map((group,i)=>`<details${i===0?' open':''}><summary>${esc(group.label)} · ${esc(group.editions.join(' / '))} · ${group.species.length}</summary>
      <div class="atlas-reference-list">${group.species.map(p=>{
        const hit=originalPokemon(model,p),label=esc(p.name);
        if(!hit)return `<span class="filter-chip">${label}</span>`;
        const url='/pokedex/'+encodeURIComponent(hit.id)+(hit.form?'?forma='+encodeURIComponent(hit.form):'');
        return `<a class="filter-chip" href="${esc(url)}">${hit.form?'':`<img src="${esc(sprite(hit.pokemon))}" alt="" width="40" height="40" loading="lazy" decoding="async"/>`} ${label}</a>`;
      }).join('')}</div></details>`).join('')}
    ${originalSourceLinks(data.sources)}
    </section>`;
}
function table(method,model){
  const rows=method.slots.map(([id,min,max,chance])=>{
    const p=resolved(model,id),name=p?.name??id;
    const title=p?`<a href="${esc(pokemonPath(p))}">${iconSprite(model,id)} ${esc(name)}</a>`:`<span>${esc(name)}</span>`;
    return `<tr><td>${title}</td><td>${min===max?min:`${min}–${max}`}</td><td>${chance.toLocaleString('pt-BR',{maximumFractionDigits:2})}%</td></tr>`;
  }).join('');
  return `<section class="encounter-card atlas-encounters"><h2>${esc(method.label)}</h2><table><thead><tr><th scope="col">Pokémon</th><th scope="col">Nível-base</th><th scope="col">Chance</th></tr></thead><tbody>${rows}</tbody></table></section>`;
}
function detail(data,region,a,model,back){
  const mapFile=atlasMap(region,a).file;
  const fullMap=mapFile?`<a class="text-link atlas-open-map" href="${esc(mapFile)}" target="_blank" rel="noopener">Abrir mapa regional completo ↗</a>`:'';
  const fileLink=(data.kalosRevision&&region==='kalos'&&/^[0-9a-f]{40}$/.test(data.kalosRevision))
    ? (a.sources??[]).filter(s=>/^scripts\/regions\/kalos_[a-z0-9_]+\.py$/.test(s))
      .map(s=>`<a class="text-link" href="https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/${data.kalosRevision}/${esc(s)}">Fonte da prévia ↗</a>`).join(' ') :'';
  const legacy=region==='kanto'&&a.legacyId?.startsWith('kanto-')
    ? `<a class="text-link" href="/localizacoes/${encodeURIComponent(a.legacyId)}">Ver ficha anterior de Kanto →</a>`:'';
  return `<div class="container detail-container atlas-page">${regionPicker('localizacoes',region)}
    <a class="back-link" href="${esc(urlFor(region,back))}">← Localizações de ${esc(data.regions[region].name)}</a>
    <div class="article-heading"><span class="eyebrow">${esc(areaBadge(region,a))}</span><h1>${esc(a.name)}</h1>
    <p>${esc(a.note??'As tabelas abaixo mostram o catálogo indicado, não um teste de captura no jogo.')}</p></div>
    ${a.parent?`<p><a class="text-link" href="${esc(urlFor(region,{area:a.parent}))}">Ver a área principal ↗</a></p>`:''}
    <figure class="atlas-detail-map">${imageMarkup(region,a)}</figure>
    ${fullMap}
    ${a.blueEncounterNote?`<div class="panel atlas-references"><h2>Encontros da prévia do Blue</h2><p>${esc(a.blueEncounterNote)}</p>
      <div class="atlas-source-links">${a.blueEncounterSources.map(x=>`<a class="text-link" href="${esc(x.url)}" target="_blank" rel="noopener noreferrer">${esc(x.label)} ↗</a>`).join(' ')}</div></div>`:''}
    ${a.methods.length?`<div class="encounter-grid">${a.methods.map(m=>table(m,model)).join('')}</div><p class="data-note">Chance dentro da tabela do método, não chance de captura. O jogo pode ajustar níveis e disponibilidade.</p>`
      :'<p class="future-notice">Sem tabela de encontros selvagens confirmada no catálogo do Blue para esta área.</p>'}
    ${originalPanel(a,model)}
    ${a.references?.length?`<section class="panel atlas-references"><h2>Espécies de referência</h2><p>Não confirmadas no Blue.</p>${chipList(model,a.references)}</section>`:''}
    ${a.gifts?.length?`<section class="panel atlas-references"><h2>${region==='alola'&&a.status==='device-preview'?'Iniciais da prévia':'Iniciais planejados'}</h2><p>Presente da história, não encontro selvagem.</p>${chipList(model,a.gifts)}</section>`:''}
    ${a.events?.length?`<section class="panel atlas-references"><h2>Eventos documentados</h2>${a.events.map(e=>`<div>${chipList(model,[e.species])}<p>${esc(e.label)} · <a class="text-link" href="${esc(e.url)}" target="_blank" rel="noopener noreferrer">Conferir evidência ↗</a></p></div>`).join('')}</section>`:''}
    <div class="atlas-source-links">${legacy}${fileLink}${(a.evidence??[]).map(x=>`<a class="text-link" href="${esc(x.url)}" target="_blank" rel="noopener noreferrer">${esc(x.label)} ↗</a>`).join(' ')}</div></div>`;
}
export function regionalLocationPage(data,region,model,search,statusData) {
  const entry=data.regions[region];
  const q=(search.get('busca')||search.get('pokemon')||'').slice(0,100);
  const kind=types.has(search.get('tipo'))?search.get('tipo'):'todos';
  const island=entry.islands?.includes(search.get('ilha'))?search.get('ilha'):'';
  const labels=badgesFor(region);
  const baseStatuses=['device-preview','installed-preview','qa','source','design','planned','reference'];
  const atlasStatuses=baseStatuses.filter(id=>entry.areas.some(a=>a.status===id));
  const status=entry.islands&&atlasStatuses.includes(search.get('estado'))?search.get('estado'):'';
  const back={busca:q,tipo:kind==='todos'?'':kind,ilha:island,estado:status,pagina:search.get('pagina')};
  const a=entry.areas.find(a=>a.id===search.get('area'));
  if(a)return detail(data,region,a,model,back);
  const visible=filterRegionalLocations(entry.areas,model,{q,kind})
    .filter(a=>(!island||a.island===island)&&(!status||a.status===status))
    .sort((a,b)=>entry.islands?atlasStatuses.indexOf(a.status)-atlasStatuses.indexOf(b.status):
      Number(values(b).length>0)-Number(values(a).length>0));
  const pages=Math.max(1,Math.ceil(visible.length/pageSize));
  const n=Math.max(1,Math.min(pages,Math.trunc(Number(search.get('pagina'))) || 1));
  const filtered=visible.slice((n-1)*pageSize,n*pageSize);
  const currentGuide=guides[region];
  const nTables=entry.areas.filter(a=>a.methods.length).length;
  const nOriginals=entry.areas.filter(a=>a.originalEncounters).length;
  const nNotApplicable=entry.areas.filter(a=>a.originalEncounterState==='not-applicable').length;
  const nUnverified=entry.areas.filter(a=>a.originalEncounterState==='unverified').length;
  const choice=(value,label,active)=>`<option value="${esc(value)}"${active===value?' selected':''}>${esc(label)}</option>`;
  const paldeaLink=region==='paldea'?'<p class="data-note"><a class="text-link" href="/paldea">Ver o progresso no MapID Android</a> · 32 zonas de encontros e histórico V15 de 24/12; veja a atualização do Lote 6 acima.</p>':'';
  const atlasSummary=entry.islands?`<p class="atlas-disclaimer">Base: ${esc(entry.edition)}.
      ${entry.scopeLabel?esc(entry.scopeLabel):`São ${entry.projectCount} entradas do inventário do projeto e ${entry.areas.length-entry.projectCount} locais e subdivisões complementares.`}
      As fichas distinguem provas históricas e revisões recentes. Uma prévia jogável não significa campanha completa; as tabelas do original não são tabelas validadas do Blue.</p>
      ${paldeaLink}
      ${nOriginals?`<p class="data-note">${nOriginals} com Pokémon do original · ${nNotApplicable} sem tabela selvagem aplicável · ${nUnverified} sem fonte para a ficha exata. Referências não entram na contagem de tabelas do Blue.</p>`:''}
      <p class="data-note">${atlasStatuses.map(id=>esc(labels[id])+': '+entry.areas.filter(a=>a.status===id).length).join(' · ')}</p>
      <div class="atlas-source-links">${entry.references.map(r=>`<a class="text-link" href="${esc(r.url)}" target="_blank" rel="noopener noreferrer">${esc(r.label)} ↗</a>`).join(' ')}</div>`:'';
  return `<div class="container atlas-page">${regionPicker('localizacoes',region)}
    <header class="page-heading"><div><span class="eyebrow">${esc(entry.planLabel??'ATLAS DE ENCONTROS')}</span><h1>Localizações de <em>${esc(entry.name)}</em></h1>
    <p>${entry.planLabel?'Áreas de Legends: Arceus como referência. Não há encontros implementados nesta região.':'Explore as áreas, os métodos de encontro e os Pokémon registrados no catálogo.'}</p></div>
    <span class="page-counter">${icon('map')} <b>${entry.areas.length}</b> áreas · <b>${nTables}</b> com tabelas</span></header>
    ${regionalImplementationNote(statusData,region,'map')}
    ${atlasSummary||'<p class="atlas-disclaimer">Quando há mapa regional, o zoom é aproximado. Prévia, presente e referência não significam encontro confirmado na versão instalada.</p>'}
    <form class="location-toolbar atlas-search" action="/localizacoes" method="get">
      <input type="hidden" name="regiao" value="${esc(region)}"/><label class="search-field">${icon('search')}
      <input type="search" name="busca" value="${esc(q)}" placeholder="Busque uma área ou um Pokémon…" aria-label="Buscar área ou Pokémon" maxlength="100"/></label>
      <label class="select-field"><span>Dados</span><select name="tipo" aria-label="Filtrar por dados">${[['todos','Todas as áreas'],['tabelas','Com tabela do Blue'],['originais','Pokémon nos originais'],['referencias','Com referências'],['sem-tabela','Sem tabela'],...(entry.islands?[['sem-referencia','Sem fonte para a ficha'],['nao-aplicavel','Não se aplica a selvagens']]:[])].map(([id,label])=>`<option value="${id}"${kind===id?' selected':''}>${label}</option>`).join('')}</select></label>
      ${entry.islands?`<label class="select-field"><span>${region==='alola'?'Ilha ou grupo':'Área ou expansão'}</span><select name="ilha">${choice('','Todos os grupos',island)}${entry.islands.map(i=>choice(i,i,island)).join('')}</select></label>
      <label class="select-field"><span>Estado</span><select name="estado">${choice('','Todos os estados',status)}${atlasStatuses.map(id=>choice(id,labels[id],status)).join('')}</select></label>`:''}
      <button class="button button-secondary" type="submit">Filtrar</button>
    </form><div class="results-heading"><span><b>${visible.length}</b> áreas encontradas</span>${currentGuide?`<a class="text-link" href="${currentGuide}">Consultar o guia ${icon('arrow')}</a>`:''}</div>
    ${filtered.length?`<section class="location-grid">${filtered.map(a=>card(region,a,model,{...back,pagina:n>1?n:''})).join('')}</section>`
      :`<div class="empty-state"><h2>Nenhuma área encontrada.</h2><p>Tente outro nome ou escolha um filtro diferente.</p><a class="button button-secondary" href="${esc(urlFor(region))}">Limpar filtros</a></div>`}
    ${pages>1?`<nav class="atlas-pagination" aria-label="Páginas do atlas">${n>1?`<a class="button button-secondary" href="${esc(urlFor(region,{...back,pagina:n-1}))}">← Anterior</a>`:''}<span>Página ${n} de ${pages}</span>${n<pages?`<a class="button button-secondary" href="${esc(urlFor(region,{...back,pagina:n+1}))}">Próxima →</a>`:''}</nav>`:''}
    </div>`;
}


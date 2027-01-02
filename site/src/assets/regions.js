import {esc,icon} from './utils.js';

export async function loadRegions(){
  const response=await fetch('/data/regions.json');
  if(!response.ok) throw new Error('regions-unavailable');
  return response.json();
}

export function regionsPage(registry,status=null){
  const {regions,circuit,hisui}=registry;
  const labels={playable:'Jogável',prototype:'Piloto em preparação',planned:'Planejada'};
  const order=circuit.map(key=>'<li>'+esc(regions[key].name)+'</li>').join('');
  const cards=[...circuit,'HISUI'].map((key,i)=>{
    const region=regions[key];
    // The shared registry controls travel in the main game. Android has its own test build.
    const current=status?.regions?.find(r=>r.id===key.toLowerCase());
    const stage=current&&['UNOVA','ALOLA','GALAR'].includes(key)?(key==='GALAR'?'Campanha base concluída · desenvolvimento':key==='UNOVA'?'Escopo aprovado instalado · desenvolvimento':'v17 R2 instalada · desenvolvimento'):key==='PALDEA'?'Em teste no MapID · Android':key==='HISUI'?'Em planejamento':labels[region.status];
    const description=key==='PALDEA'
      ? 'O MapID para Android reúne 32 zonas de encontros, 188 pontos de coleta e ajustes nos Centros Pokémon. A validação da campanha continua.'
      : key==='HISUI'
      ? 'Expedição sem Liga. Quem começa em Hisui libera '+hisui.startExits.map(id=>regions[id].name).join(' e ')+' ao terminar o arco principal.'
      : 'Viagem livre pelo NPC da cidade inicial, sem precisar vencer a Liga. O destino aparece quando os mapas estiverem integrados e validados no mesmo jogo.';
    return '<article class="panel region-entry"><span class="eyebrow">'+stage+
      '</span><h2>'+esc(region.name)+'</h2><p><strong>'+esc(region.base)+'</strong></p><p>'+esc(current?.detail??description)+'</p>'+
      (current?'<p><a class="text-link" href="/status-implementacao#status-'+esc(current.id)+'">Ver status e evidências '+icon('arrow')+'</a></p>':'')+
      (region.pilot?'<p>Trecho em preparação: '+region.pilot.map(esc).join(', ')+'.</p>':'')+
      (key==='PALDEA'?'<a class="text-link" href="/paldea">Progresso de Paldea '+icon('arrow')+'</a>':'')+
      (key==='HISUI'?'<a class="text-link" href="/hisui">Ver plano de Hisui '+icon('arrow')+'</a>':'')+
      (key==='DECADES'?'<a class="text-link" href="/localizacoes">Ver mapa e encontros '+icon('arrow')+'</a>':'')+
      (key==='KANTO'?'<a class="text-link" href="/localizacoes?regiao=kanto">Explorar piloto '+icon('arrow')+'</a><p><a class="text-link" href="/balanceamento?regiao=kanto">Balanceamento de Kanto '+icon('arrow')+'</a></p>':'')+
      (key==='JOHTO'?'<a class="text-link" href="/localizacoes?regiao=johto">Explorar piloto de Johto '+icon('arrow')+'</a>':'')+
      (key==='HOENN'?'<a class="text-link" href="/localizacoes?regiao=hoenn">Explorar piloto de Hoenn '+icon('arrow')+'</a>':'')+
      (key==='SINNOH'?'<a class="text-link" href="/sinnoh">Guia planejado de Sinnoh '+icon('arrow')+'</a>':'')+
      (key==='UNOVA'?'<a class="text-link" href="/unova">Guia planejado de Unova '+icon('arrow')+'</a><p><a class="text-link" href="/unova-progresso">Ver progresso GitHub de Unova '+icon('arrow')+'</a></p>':'')+
      (['KANTO','JOHTO','HOENN','SINNOH'].includes(key)?'<p><a class="text-link" href="/pendencias?regiao='+key.toLowerCase()+'">Próximas fases · Não adicionado '+icon('arrow')+'</a></p>':'')+
      '</article>';
  }).join('');
  return '<div class="container detail-container"><a class="back-link" href="/localizacoes">← Localizações</a>'+
    '<header class="article-heading"><span class="eyebrow">EXPANSÃO DA CAMPANHA</span>'+
    '<h1>Circuito de regiões</h1><p>O transporte entre regiões integradas é livre pelo NPC na cidade inicial. A Liga não libera viagens; regiões ainda em preparação não são destinos jogáveis.</p></header>'+
    '<ol class="region-circuit" aria-label="Ordem do circuito">'+order+'</ol><div class="region-entries">'+cards+'</div></div>';
}

export function regionPicker(page,region){
  const choices=[['decades','Decades','/'+page],['kanto','Kanto','/'+page+'?regiao=kanto'],['johto','Johto','/'+page+'?regiao=johto'],['hoenn','Hoenn','/'+page+'?regiao=hoenn'],['sinnoh','Sinnoh','/'+page+'?regiao=sinnoh']];
  if(page==='localizacoes')choices.push(['unova','Unova','/localizacoes?regiao=unova'],['kalos','Kalos','/localizacoes?regiao=kalos'],['alola','Alola','/localizacoes?regiao=alola'],['galar','Galar','/localizacoes?regiao=galar'],['paldea','Paldea','/localizacoes?regiao=paldea'],['hisui','Hisui · Em planejamento','/localizacoes?regiao=hisui']);
  return '<nav class="region-picker" aria-label="Selecionar região">'+choices.map(([id,name,href])=>
    '<a class="filter-chip'+(id===region?' active':'')+'" href="'+href+'"'+
    (id===region?' aria-current="page"':'')+'>'+name+'</a>').join('')+'</nav>';
}


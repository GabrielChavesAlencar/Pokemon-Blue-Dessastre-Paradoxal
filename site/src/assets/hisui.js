import {esc,icon,pokemonPath,sprite} from './utils.js';

export const hisuiLabel='Em planejamento';
export const hisuiTabs=[
  ['Visão geral','/hisui'],['Localizações','/localizacoes?regiao=hisui'],
  ['Pokédex','/pokedex?regiao=hisui'],['História','/historia?regiao=hisui'],
  ['Guias','/guias?regiao=hisui'],['Treinadores','/treinadores?regiao=hisui'],
  ['Chefes','/chefes?regiao=hisui'],['Liga e pós-jogo','/liga?regiao=hisui'],
  ['Status','/status-implementacao?regiao=hisui#status-hisui']
];
const related={
  apresentacao:'Expedição inspirada em Legends: Arceus, separada das nove gerações do circuito.',
  downloads:'Hisui ainda não tem instalador, atualização ou versão jogável para baixar. Os downloads atuais não incluem a expedição.',
  atualizacoes:'O catálogo foi preparado para documentar o plano. Nenhuma publicação do jogo ou alteração de save faz parte dessa tarefa.',
  'o-que-mudou':'Hisui é uma expansão planejada. Não aparece na comparação de mudanças já implementadas no jogo.',
  regioes:'Expedição do passado de Sinnoh; não é uma Liga adicional do circuito principal.',
  pendencias:'Mapas, roteiro, capturas, montarias e batalhas ainda precisam de implementação e validação.',
  'status-implementacao':'Não há mapa, batalha ou campanha de Hisui validados como jogáveis no Blue.',
  localizacoes:'Cidades, postos, cavernas, áreas de expedição e arenas do jogo de referência.',
  historia:'Veja as missões do original e a ordem proposta para a expedição.',
  guias:'Pesquisa, montarias, nobres e desafios do pós-jogo documentados como referência.',
  treinadores:'Confrontos conhecidos de Legends: Arceus. As equipes não estão implementadas no Blue.',
  chefes:'Nobres, guardiões, chefes de história e suas revanches são referências do original.',
  liga:'Hisui não tem Liga, insígnias de ginásio ou Elite Four em Legends: Arceus. O equivalente no atlas é o pós-jogo de Volo, Giratina e Arceus.',
  pokedex:'A lista regional do original tem 242 espécies. Ela não confirma locais de captura nesta versão do Blue.'
};
export function hisuiNav(){
  return '<nav class="region-picker" aria-label="Seções de Hisui">'+hisuiTabs.map(([label,href])=>
    '<a class="filter-chip" href="'+esc(href)+'">'+esc(label)+'</a>').join('')+'</nav>';
}
export function hisuiNotice(route,{selected=false}={}){
  if(!Object.hasOwn(related,route))return '';
  const local=['pokedex','localizacoes','historia','guias','treinadores','chefes','liga','status-implementacao'];
  const href=local.includes(route)?'/'+route+'?regiao=hisui'+(route==='status-implementacao'?'#status-hisui':''):'/hisui';
  return '<section class="panel" aria-label="Hisui em planejamento"><span class="eyebrow">'+hisuiLabel+'</span><h2>Hisui</h2>'+
    '<p>'+esc(related[route])+'</p>'+
    (selected?hisuiNav():'<a class="text-link" href="'+href+'">Conhecer o plano de Hisui '+icon('arrow')+'</a>')+'</section>';
}

const milestones=[["Chegada e pesquisa","Jubilife Village","Laventon, Equipe Galáxia, escolha do inicial, teste de captura, fabricação e tarefas de pesquisa.","jubilife-village"],["Floresta","Obsidian Fieldlands","Mai e Wyrdeer; acalmar Kleavor em Grandtree Arena, com a batalha e os bálsamos tratados como etapas diferentes.","grandtree-arena"],["Pântano","Crimson Mirelands","Arezu e Ursaluna; Lilligant de Hisui em Brava Arena.","brava-arena"],["Costa","Cobalt Coastlands","Iscan e Basculegion; travessia pelos mares e Arcanine de Hisui nas proximidades de Firespit Island.","firespit-island"],["Montanhas","Coronet Highlands","Ingo e Sneasler; cavernas, escalada e Electrode de Hisui em Moonview Arena.","moonview-arena"],["Tundra","Alabaster Icelands","Sabi e Braviary de Hisui; Snowpoint Temple e Avalugg de Hisui em Icepeak Arena.","icepeak-arena"],["Fenda e Corrente Vermelha","Lagos e Temple of Sinnoh","Provas de Verity, Valor e Acuity; escolha do clã, Kamado e caminhos de Dialga/Palkia.","temple-of-sinnoh"],["Pós-jogo","Placas, Volo e Arceus","Busca das placas, confronto de Volo seguido pelas duas formas de Giratina; Hall of Origin fica como etapa distinta.","hall-of-origin"],["Daybreak e desafios extras","Jubilife e expedições","Investigações de surtos massivos, desafios de treino e Eternal Battle Reverie. Sistemas opcionais e ainda sem implementação no Blue.","massive-mass-outbreaks"]];
const missions=["In an Unfamiliar Land","The Galaxy Team's Entry Trial","The Basics of Crafting","Getting to Work on Research Tasks","A Request from Mai","Summoned by Commander Kamado","The Frenzy of the Lord of the Woods","Arezu's Predicament","A New Mission","The Lordless Island","Scaling Perilous Heights","The Slumbering Lord of the Tundra","Disaster Looming","Seeking the Red Chain","The Trial of Lake Verity","The Trial of Lake Valor","The Trial of Lake Acuity","Atop Mount Coronet","The Counterpart","A New Day Dawns","The Researcher of Myths","The Plate of the Lakes","The Plate of Firespit Island","The Plate of Moonview Arena","The Plate of Snowpoint Temple","The Plate of Prelude Beach","Seeking the Remaining Plates","The Deified Pokémon"];
const storySource="https://www.serebii.net/legendsarceus/missions.shtml";
export function hisuiGuide(mode='overview'){
  const title={overview:'Hisui',historia:'História de Hisui',guias:'Guias de Hisui'}[mode]??'Hisui';
  const mount=['Wyrdeer · corrida e salto','Ursaluna · rastreio','Basculegion · travessia da água','Sneasler · escalada','Braviary · voo'];
  return '<div class="container detail-container"><header class="article-heading"><span class="eyebrow">'+hisuiLabel+
    '</span><h1>'+title+'</h1><p>Expedição inspirada em Pokémon Legends: Arceus. Hisui é o passado de Sinnoh, não uma décima geração nem um destino já disponível no Blue.</p></header>'+
    hisuiNav()+'<p><a class="text-link" href="https://www.pokemon.com/us/pokemon-video-games/pokemon-legends-arceus">Consultar o jogo original ↗</a></p>'+
    '<div class="region-entries">'+milestones.map(([title,area,summary,id],index)=>
      '<article class="panel region-entry"><span class="eyebrow">'+String(index+1).padStart(2,'0')+' · '+hisuiLabel+
      '</span><h2>'+esc(title)+'</h2><p>'+esc(summary)+'</p><a class="text-link" href="/localizacoes?regiao=hisui&amp;area='+esc(id)+'">'+esc(area)+' ↗</a></article>').join('')+'</div>'+
    (mode!=='overview'?'<section class="panel"><h2>Missões do original</h2><p>Lista de referência; a ordem e os requisitos do Blue ainda precisam ser implementados e testados.</p><ol>'+
      missions.map(m=>'<li>'+esc(m)+'</li>').join('')+'</ol><p><a href="'+esc(storySource)+'">Ver roteiro de referência ↗</a></p></section>':'')+
    '<section class="panel"><h2>Montarias planejadas</h2><ul>'+mount.map(m=>'<li>'+esc(m)+'</li>').join('')+
    '</ul><p>Sem HMs ou viagens inter-regionais inventadas. As permissões, retornos e condições de save ainda precisam ser definidos e testados.</p></section></div>';
}

export function decodeHisuiDex(doc){
  if(doc?.schema!==1 || !/^https:\/\/bulbapedia\.bulbagarden\.net\//.test(doc.source??'') ||
    !Array.isArray(doc.nationalNumbers)||doc.nationalNumbers.length!==242||
    new Set(doc.nationalNumbers).size!==242||!doc.nationalNumbers.every(n=>Number.isInteger(n)&&n>=1&&n<=905))
    throw new Error('hisui-dex-invalid');
  return doc;
}
export async function loadHisuiDex(fetcher=fetch){
  const r=await fetcher('/data/hisui-dex.json');
  if(!r.ok)throw new Error('hisui-dex-unavailable');
  return decodeHisuiDex(await r.json());
}
export function hisuiDexPage(doc,model,params=new URLSearchParams()){
  const {source,nationalNumbers}=decodeHisuiDex(doc);
  const byNumber=new Map((model.catalog?.species??[]).filter(p=>p.number).map(p=>[Number(p.number),p]));
  const search=(params.get('busca')??'').trim().slice(0,75);
  const text=s=>s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'');
  const matches=nationalNumbers.map((n,i)=>({n,order:i+1,p:byNumber.get(n)})).filter(({p,n,order})=>
    !search||text(p?.name??'').includes(text(search))||[String(n),String(order),String(order).padStart(3,'0')].includes(search));
  const pageSize=36,pages=Math.max(1,Math.ceil(matches.length/pageSize));
  const page=Math.max(1,Math.min(pages,Math.trunc(Number(params.get('pagina')))||1));
  const link=n=>'/pokedex?'+new URLSearchParams({regiao:'hisui',...(search?{busca:search}:{}),pagina:String(n)}).toString();
  return '<div class="container detail-container"><header class="article-heading"><span class="eyebrow">'+hisuiLabel+
  '</span><h1>Pokédex de Hisui</h1><p>242 espécies em ordem regional no original. Formas regionais compartilham o número da espécie; as fichas do Blue não confirmam encontros em Hisui.</p></header>'+hisuiNav()+
  '<form class="location-toolbar" action="/pokedex" method="get"><input type="hidden" name="regiao" value="hisui"/>'+
  '<label class="search-field">Buscar <input type="search" maxlength="75" name="busca" value="'+esc(search)+'" placeholder="Pokémon ou número"/></label><button type="submit" class="button button-secondary">Filtrar</button></form>'+
  '<p class="data-note">'+matches.length+' espécies na busca · <a href="'+esc(source)+'">Ordem do original ↗</a></p>'+
  '<ol class="location-grid">'+matches.slice((page-1)*pageSize,page*pageSize).map(({p,n,order})=>'<li class="panel" value="'+order+'"><span class="eyebrow">#'+String(order).padStart(3,'0')+' · HISUI</span>'+
    (p?'<h3><a href="'+esc(pokemonPath(p))+'"><img src="'+esc(sprite(p))+'" width="40" height="40" loading="lazy" alt=""/> '+esc(p.name)+'</a></h3>':'<h3>#'+n+' na Pokédex Nacional</h3>')+'</li>').join('')+'</ol>'+
  (matches.length?'':'<p>Nenhuma espécie encontrada.</p>')+
  (pages>1?'<nav class="atlas-pagination" aria-label="Páginas da Pokédex de Hisui">'+
    (page>1?'<a class="button button-secondary" href="'+esc(link(page-1))+'">← Anterior</a>':'')+'<span>Página '+page+' de '+pages+'</span>'+
    (page<pages?'<a class="button button-secondary" href="'+esc(link(page+1))+'">Próxima →</a>':'')+'</nav>':'')+'</div>';
}

import {icon} from './utils.js';
import {homeLegendaryShowcase} from './home-legendaries.js';

// Editorial routes for the home page, not an availability or completion registry.
export const homeRegions = [
  {id:'kanto', crop:[1258,479,153,164], name:'Kanto', gen:'I', hue:155, line:'De Pallet à Liga: onde a jornada começou.', atlas:true},
  {id:'johto', crop:[1019,467,239,177], name:'Johto', gen:'II', hue:43, line:'Torres antigas, lendas e trilhas entre cidades.', atlas:true},
  {id:'hoenn', crop:[995,646,297,204], name:'Hoenn', gen:'III', hue:182, line:'Do alto dos vulcões ao fundo do oceano.', atlas:true},
  {id:'sinnoh', crop:[1008,167,291,230], name:'Sinnoh', gen:'IV', hue:214, line:'Montanhas nevadas e mitos sobre a origem do mundo.', atlas:true},
  {id:'unova', crop:[654,668,296,210], name:'Unova', gen:'V', hue:264, line:'Pontes, metrópoles e o contraste entre verdade e ideais.', atlas:true},
  {id:'kalos', crop:[660,254,357,276], name:'Kalos', gen:'VI', hue:324, line:'De Lumiose aos castelos, a terra da Mega Evolução.', atlas:true},
  {id:'alola', crop:[1469,458,502,270], name:'Alola', gen:'VII', hue:27, line:'Quatro ilhas e um desafio diferente em cada uma.'},
  {id:'galar', crop:[383,150,272,333], name:'Galar', gen:'VIII', hue:345, line:'Campos abertos, cidades industriais e estádios lotados.'},
  {id:'paldea', crop:[532,487,240,183], name:'Paldea', gen:'IX', hue:98, line:'Em teste no MapID para Android, de Porto Marinada à Área Zero.'},
];

// All views reuse the exact image supplied for the portal; no stretched or redrawn regions.
const worldMap = {src:'/assets/home/poke-world.jpg', width:2048, height:1281};

export function homeWorldAtlas() {
  return `<section class="home-atlas" aria-labelledby="home-atlas-title" data-home-atlas>
    <header class="home-atlas-heading">
      <div><span class="eyebrow">ATLAS BLUE</span><h2 id="home-atlas-title">Mapa-múndi<span>.</span></h2></div>
      <div class="home-map-controls" aria-label="Controles do mapa">
        <button type="button" data-map="out" aria-label="Diminuir zoom" disabled>−</button>
        <output data-map-scale aria-label="Nível de zoom">100%</output>
        <button type="button" data-map="in" aria-label="Aumentar zoom">+</button>
        <button type="button" data-map="reset">Restaurar</button>
      </div>
    </header>
    <div class="home-map-view" data-map-view data-zoomed="false" tabindex="0" role="group"
         aria-label="Mapa-múndi navegável" aria-describedby="home-map-instructions">
      <img src="${worldMap.src}" width="${worldMap.width}" height="${worldMap.height}"
           alt="Mapa-múndi ilustrado de Pokémon com as nove regiões" draggable="false" />
    </div>
    <p id="home-map-instructions">Use + e − para dar zoom e arraste para mover. No computador, clique no mapa para usar a roda do mouse ou as setas. No celular, amplie primeiro com +.</p>
    <p class="home-map-credit">Ilustração de fã. Não representa a disponibilidade das regiões no jogo.</p>
  </section>`;
}

function regionMap(region) {
  const [x,y,width,height]=region.crop;
  return `<svg class="home-region-map" viewBox="${region.crop.join(' ')}"
    preserveAspectRatio="xMidYMid meet" role="img" aria-label="Recorte do mapa de ${region.name}" focusable="false">
    <defs><clipPath id="home-map-${region.id}"><rect x="${x}" y="${y}" width="${width}" height="${height}"/></clipPath></defs>
    <image href="${worldMap.src}" x="0" y="0" width="${worldMap.width}" height="${worldMap.height}" clip-path="url(#home-map-${region.id})"/>
  </svg>`;
}

export function homeRegionHero() {
  return `<section class="home-world" aria-labelledby="home-world-title">
    <div class="home-world-copy">
      <p class="home-world-kicker"><i></i> POKÉMON BLUE <span>/</span> DESSASTRE PARADOXAL</p>
      <h1 id="home-world-title">Nove regiões.<br><em>Uma só jornada.</em></h1>
      <p>De <strong>Kanto a Paldea</strong>, a proposta do Blue é reunir as nove regiões oficiais de Pokémon e expandir a aventura com o conteúdo autoral de Dessastre Paradoxal.</p>
      <div class="home-world-actions">
        <a class="button button-primary" href="#nove-regioes">${icon('map')} Explorar as 9 regiões</a>
        <a class="button button-secondary" href="/downloads">${icon('download')} Baixar o jogo</a>
      </div>
    </div>
    ${homeLegendaryShowcase()}
  </section>`;
}

export function homeRegionCatalog() {
  return `<section class="home-region-section" id="nove-regioes" aria-labelledby="home-region-title">
    <div class="section-heading">
      <div>
        <span class="eyebrow">GUIA DE DESTINOS · GERAÇÕES I A IX</span>
        <h2 id="home-region-title">As 9 regiões oficiais<span>.</span></h2>
        <p>Conheça cada região que faz parte do projeto, dos primeiros passos em Kanto aos caminhos abertos de Paldea.</p>
      </div>
      <a class="text-link" href="/status-implementacao">Ver progresso por região ${icon('arrow')}</a>
    </div>
    <p class="home-region-note">As 9 regiões fazem parte da proposta do fangame. A disponibilidade no jogo varia conforme a versão e o estágio de integração.</p>
    <ol class="home-region-grid">
      ${homeRegions.map((region,index)=>`<li class="home-region-card" data-home-region="${region.id}" style="--region-hue:${region.hue}">
        <div class="home-region-plate">${regionMap(region)}</div>
        <div class="home-region-body">
          <span class="home-region-index">${String(index+1).padStart(2,'0')} <span>· GERAÇÃO ${region.gen}</span></span>
          <h3>${region.name}</h3>
          <p>${region.line}</p>
        </div>
        <a class="home-region-link" href="${region.atlas?'/localizacoes?regiao='+region.id:'/pokedex?geracao='+(index+1)}" aria-label="${region.atlas?'Ver atlas de ':'Ver Pokémon de '}${region.name}">${region.atlas?'Ver atlas':'Ver Pokémon'} ${icon('arrow')}</a>
      </li>`).join('')}
    </ol>
    <article class="panel region-entry"><span class="eyebrow">Em planejamento</span><h3>Hisui · Expedição especial</h3><p>Explore as referências de Legends: Arceus, separadas das nove gerações do circuito.</p><a class="text-link" href="/hisui">Ver plano de Hisui ${icon('arrow')}</a></article>
  </section>`;
}

export function homeFanGame() {
  return `<section class="home-original" aria-labelledby="home-original-title">
    <span class="home-original-mark" aria-hidden="true">${icon('spark')}</span>
    <div>
      <span class="eyebrow">CONTEÚDO AUTORAL DO FANGAME</span>
      <h2 id="home-original-title">Dessastre Paradoxal<span>.</span></h2>
      <p>Uma aventura que parte de Pokémon Decades e traz espécies, formas regionais e Mega Evoluções criadas para o Blue. Os Paradoxos também fazem parte desse universo, ao lado das nove regiões clássicas.</p>
    </div>
    <div class="home-original-actions">
      <a class="button button-primary" href="/apresentacao">Conhecer o fangame ${icon('arrow')}</a>
      <a class="text-link" href="/pokedex?geracao=dessastre-paradoxal">Ver a geração autoral ${icon('arrow')}</a>
    </div>
  </section>`;
}

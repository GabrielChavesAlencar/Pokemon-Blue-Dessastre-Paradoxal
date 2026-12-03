import {art, icon, sprite} from './utils.js';

// Editorial routes for the home page, not an availability or completion registry.
export const homeRegions = [
  {id:'kanto', name:'Kanto', gen:'I', hue:155, pokemon:25, line:'De Pallet à Liga: onde a jornada começou.', atlas:true},
  {id:'johto', name:'Johto', gen:'II', hue:43, pokemon:249, line:'Torres antigas, lendas e trilhas entre cidades.', atlas:true},
  {id:'hoenn', name:'Hoenn', gen:'III', hue:182, pokemon:384, line:'Do alto dos vulcões ao fundo do oceano.', atlas:true},
  {id:'sinnoh', name:'Sinnoh', gen:'IV', hue:214, pokemon:448, line:'Montanhas nevadas e mitos sobre a origem do mundo.', atlas:true},
  {id:'unova', name:'Unova', gen:'V', hue:264, pokemon:644, line:'Pontes, metrópoles e o contraste entre verdade e ideais.', atlas:true},
  {id:'kalos', name:'Kalos', gen:'VI', hue:324, pokemon:658, line:'De Lumiose aos castelos, a terra da Mega Evolução.', atlas:true},
  {id:'alola', name:'Alola', gen:'VII', hue:27, pokemon:791, line:'Quatro ilhas e um desafio diferente em cada uma.'},
  {id:'galar', name:'Galar', gen:'VIII', hue:345, pokemon:823, line:'Campos abertos, cidades industriais e estádios lotados.'},
  {id:'paldea', name:'Paldea', gen:'IX', hue:98, pokemon:906, line:'Uma academia, caminhos livres e o mistério da Área Zero.'},
];

const points = [[104,75],[208,52],[333,76],[407,137],[361,197],[252,164],[132,207],[66,270],[243,277]];

function atlasGraphic() {
  return `<div class="home-atlas" aria-hidden="true">
    <div class="home-atlas-label"><span>ATLAS BLUE</span><span>01—09</span></div>
    <svg viewBox="0 0 472 334" focusable="false">
      <defs>
        <pattern id="home-atlas-grid" width="24" height="24" patternUnits="userSpaceOnUse">
          <path d="M 24 0 L 0 0 0 24" fill="none" stroke="#88d6d3" stroke-opacity=".15"/>
        </pattern>
      </defs>
      <rect width="472" height="334" fill="url(#home-atlas-grid)"/>
      <g class="home-atlas-land">
        <path d="m49 90 19-34 54-20 48 5 42-21 49 10 22 17 49-9 36 14 26 32 30 5 16 40-17 31-41 10-35-12-35 24-41 6-39-13-33 13-35-17-32 4-16-24-45-7-26-22z"/>
        <path d="m300 203 31-21 25-3 39 19-2 30-28 23-31-12-30 4-15-18zM97 195l36-17 32 12 16 20-21 19-33 6-28-8-16-12zM30 261l35-15 18 5 12 25-25 22-33-9zM181 271l24-31 39-8 41 14 23 26-21 34-37 13-45-16zM109 263l12-8 11 7-4 11-13 3zM311 288l13-17 16 8 2 18-11 6z"/>
      </g>
      <path class="home-atlas-trail" d="M ${points.map(point=>point.join(' ')).join(' L ')}"/>
      ${homeRegions.map((region,index)=>`<g class="home-atlas-pin" style="--region-hue:${region.hue}" transform="translate(${points[index].join(' ')})"><circle r="15"/><text y=".37em" text-anchor="middle">${String(index+1).padStart(2,'0')}</text></g>`).join('')}
    </svg>
    <div class="home-atlas-label"><span>CIRCUITO REGIONAL</span><span>ILUSTRAÇÃO</span></div>
  </div>`;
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
    ${atlasGraphic()}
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
        <div class="home-region-body">
          <span class="home-region-index">${String(index+1).padStart(2,'0')} <span>· GERAÇÃO ${region.gen}</span></span>
          <h3>${region.name}</h3>
          <p>${region.line}</p>
        </div>
        <img src="${art(region.pokemon)}" data-fallback="${sprite(region.pokemon)}" alt="" width="126" height="126" loading="lazy" decoding="async"/>
        <a class="home-region-link" href="${region.atlas?'/localizacoes?regiao='+region.id:'/pokedex?geracao='+(index+1)}" aria-label="${region.atlas?'Ver atlas de ':'Ver Pokémon de '}${region.name}">${region.atlas?'Ver atlas':'Ver Pokémon'} ${icon('arrow')}</a>
      </li>`).join('')}
    </ol>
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

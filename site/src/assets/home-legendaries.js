import {esc,icon} from './utils.js';

// Editorial rotation of special restricted species across generations, not a current VGC legality list.
// https://www.pokemon.com/us/pokemon-news/pokemon-sword-and-pokemon-shield-ranked-battles-november-2022-season-season-36/
// https://sv-news.pokemon.co.jp/en/page/295.html
export const legendaryRounds=[
  {region:'Kanto',species:[[150,'MEWTWO','Mewtwo']]},
  {region:'Johto',species:[[250,'HOOH','Ho-Oh'],[249,'LUGIA','Lugia']]},
  {region:'Hoenn',species:[[382,'KYOGRE','Kyogre'],[383,'GROUDON','Groudon']]},
  {region:'Hoenn',species:[[384,'RAYQUAZA','Rayquaza']]},
  {region:'Sinnoh',species:[[483,'DIALGA','Dialga'],[484,'PALKIA','Palkia']]},
  {region:'Sinnoh',species:[[487,'GIRATINA','Giratina']]},
  {region:'Unova',species:[[643,'RESHIRAM','Reshiram'],[644,'ZEKROM','Zekrom']]},
  {region:'Unova',species:[[646,'KYUREM','Kyurem']]},
  {region:'Kalos',species:[[716,'XERNEAS','Xerneas'],[717,'YVELTAL','Yveltal']]},
  {region:'Kalos',species:[[718,'ZYGARDE','Zygarde']]},
  {region:'Alola',species:[[791,'SOLGALEO','Solgaleo'],[792,'LUNALA','Lunala']]},
  {region:'Alola',species:[[800,'NECROZMA','Necrozma']]},
  {region:'Alola',species:[[789,'COSMOG','Cosmog'],[790,'COSMOEM','Cosmoem']]},
  {region:'Galar',species:[[888,'ZACIAN','Zacian'],[889,'ZAMAZENTA','Zamazenta']]},
  {region:'Galar',species:[[890,'ETERNATUS','Eternatus'],[898,'CALYREX','Calyrex']]},
  {region:'Paldea',species:[[1007,'KORAIDON','Koraidon'],[1008,'MIRAIDON','Miraidon']]},
  {region:'Paldea',species:[[1024,'TERAPAGOS','Terapagos']]},
];
const hues=[281,38,208,151,227,294,33,198,335,134,264,267,236,349,275,347,192];
export const legendaryArtwork=number=>`https://www.pokemon.com/static-assets/content-assets/cms2/img/pokedex/detail/${String(number).padStart(3,'0')}.png`;

export function legendaryRound(index){
  const {region,species}=legendaryRounds[index];
  return `<p class="home-legend-region">${esc(region)}</p>
    <ul class="home-legend-species" data-size="${species.length}" style="--legend-hue:${hues[index]}">
      ${species.map(([number,id,name])=>`<li><a href="/pokedex/${id}" aria-label="Ver ${esc(name)} na Pokédex">
        <span class="home-legend-art">${icon('spark')}<img src="${legendaryArtwork(number)}" width="215" height="215" alt="" decoding="async" /></span>
        <strong>${esc(name)}</strong>
      </a></li>`).join('')}
    </ul>`;
}

export function homeLegendaryShowcase(){
  return `<section class="home-legend" aria-label="Carrossel de lendários restritos" data-home-legends>
    <header><span>POKÉMON LENDÁRIOS</span><span>RESTRITOS</span></header>
    <div class="home-legend-slide" data-legend-slide>${legendaryRound(0)}</div>
    <div class="home-legend-controls" aria-label="Controles dos lendários">
      <button type="button" data-legend="prev" aria-label="Lendários anteriores">‹</button>
      <span data-legend-count>01 / ${legendaryRounds.length}</span>
      <button type="button" data-legend="next" aria-label="Próximos lendários">›</button>
      <button type="button" data-legend="toggle" aria-label="Pausar rotação">Pausar</button>
    </div>
    <span class="home-visually-hidden" role="status" data-legend-status></span>
  </section>`;
}

export function bindHomeLegendaries(root){
  if(!root)return ()=>{};
  const lifetime=new AbortController(),{signal}=lifetime;
  const slide=root.querySelector('[data-legend-slide]');
  const counter=root.querySelector('[data-legend-count]');
  const status=root.querySelector('[data-legend-status]');
  const toggle=root.querySelector('[data-legend="toggle"]');
  const reduced=matchMedia('(prefers-reduced-motion: reduce)');
  let index=0,running=!reduced.matches,timer;
  function updateToggle(){
    toggle.textContent=running?'Pausar':'Reproduzir';
    toggle.setAttribute('aria-label',running?'Pausar rotação':'Reproduzir rotação');
  }
  function loadImages(){
    slide.querySelectorAll('img').forEach(img=>{
      const failed=()=>img.hidden=true;
      img.addEventListener('error',failed,{once:true,signal});
      if(img.complete&&!img.naturalWidth)failed();
    });
  }
  function show(next,manual=false){
    index=(next+legendaryRounds.length)%legendaryRounds.length;
    slide.innerHTML=legendaryRound(index);
    counter.textContent=`${String(index+1).padStart(2,'0')} / ${legendaryRounds.length}`;
    if(manual)status.textContent=legendaryRounds[index].species.map(p=>p[2]).join(' e ')+' · '+legendaryRounds[index].region;
    loadImages();
  }
  function start(){
    clearInterval(timer);
    if(running)timer=setInterval(()=>{
      if(!document.hidden&&!slide.matches(':hover')&&!slide.contains(document.activeElement))show(index+1);
    },6500);
  }
  root.addEventListener('click',event=>{
    const button=event.target.closest('button[data-legend]');
    if(!button)return;
    if(button.dataset.legend==='toggle'){running=!running;updateToggle();}
    else show(index+(button.dataset.legend==='next'?1:-1),true);
    start();
  },{signal});
  reduced.addEventListener('change',e=>{if(e.matches){running=false;updateToggle();start();}},{signal});
  updateToggle();loadImages();start();
  return ()=>{clearInterval(timer);lifetime.abort();};
}

import {art,esc} from './utils.js';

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
export const legendaryArtwork=number=>art(number);
const compactArtwork=number=>`https://www.pokemon.com/static-assets/content-assets/cms2/img/pokedex/detail/${String(number).padStart(3,'0')}.png`;

export function legendaryRound(index){
  const {species}=legendaryRounds[index];
  return `<ul class="home-legend-species" data-size="${species.length}">
    ${species.map(([number,id,name])=>`<li><a href="/pokedex/${id}" aria-label="Ver ${esc(name)} na Pokédex">
      <img src="${legendaryArtwork(number)}" data-art-fallback="${compactArtwork(number)}" width="475" height="475" alt="" decoding="async" />
    </a></li>`).join('')}
  </ul>`;
}

export function homeLegendaryShowcase(){
  return `<section class="home-legend" aria-label="Pokémon lendários restritos" data-home-legends>
    <div class="home-legend-slide" data-legend-slide>${legendaryRound(0)}</div>
  </section>`;
}

export function bindHomeLegendaries(root){
  if(!root)return ()=>{};
  const lifetime=new AbortController(),{signal}=lifetime;
  const slide=root.querySelector('[data-legend-slide]');
  const reduced=matchMedia('(prefers-reduced-motion: reduce)');
  let index=0,timer;

  function prepareImages(){
    slide.querySelectorAll('img').forEach(img=>{
      const failed=()=>{
        if(img.dataset.artFallback){
          img.src=img.dataset.artFallback;
          delete img.dataset.artFallback;
        }else{
          img.closest('li').hidden=true;
        }
      };
      img.addEventListener('error',failed,{signal});
      if(img.complete&&!img.naturalWidth)failed();
    });
  }
  function start(){
    clearInterval(timer);
    if(reduced.matches)return;
    timer=setInterval(()=>{
      // Never replace a link the visitor is reading or using.
      if(document.hidden||slide.matches(':hover')||slide.contains(document.activeElement))return;
      index=(index+1)%legendaryRounds.length;
      slide.innerHTML=legendaryRound(index);
      prepareImages();
    },6500);
  }
  reduced.addEventListener('change',start,{signal});
  prepareImages();start();
  return ()=>{clearInterval(timer);lifetime.abort();};
}

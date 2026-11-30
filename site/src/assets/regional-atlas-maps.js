import {esc} from './utils.js';

// Original wayfinding diagrams: only these documented starting corridors.
// Coordinates are editorial for legibility, not in-game coordinates.
const atlas = {
  kanto: {nodes:[
    ['Pallet Town',45,132],['Route 1',74,116],['Viridian City',104,100],['Route 2',144,76],
    ['Viridian Forest',180,52],['Pewter City',214,48],['Route 3',252,65],
    ['Mt. Moon',279,93],['Route 4',316,107],['Cerulean City',351,115]
  ],land:'M0 0H386V128L355 143L309 128L232 143L188 172H0Z',hill:'M30 25L118 15L155 43L120 71L37 69Z'},
  johto: {nodes:[
    ['New Bark Town',344,112],['Rota 29',301,94],['Cherrygrove City',252,100],
    ['Rota 30',196,62],['Rota 31',137,51],['Violet City',82,57]
  ],land:'M0 0H386V119L351 143L290 137L225 160H0Z',hill:'M18 17L115 10L155 32L126 61L48 76Z'},
  hoenn: {nodes:[
    ['Littleroot Town',83,131],['Rota 101',104,105],['Oldale Town',128,79],
    ['Rota 102',178,74],['Petalburg City',230,69]
  ],land:'M0 24L72 0H248L291 47L268 84L211 95L164 119L130 165H0Z',hill:'M10 23L108 12L178 32L156 65L66 62Z'},
  sinnoh: {nodes:[
    ['Twinleaf Town',42,129],['Route 201',91,107],['Sandgem Town',143,105],
    ['Route 202',187,74],['Jubilife City',232,51],['Route 203',285,57],['Oreburgh Gate',320,72],['Oreburgh City',352,90]
  ],land:'M0 4L136 0L213 13L289 0H386V128L348 148L254 150L191 171H0Z',hill:'M215 15L295 5L363 19L355 64L293 48L239 40Z'},
  unova: {nodes:[
    ['Nuvema Town',55,138],['Route 1',99,115],['Accumula Town',144,98],
    ['Route 2',205,87],['Striaton City',259,69],['Route 3',318,53]
  ],land:'M0 38L65 20L107 37L162 42L218 18L306 0H386V90L306 121L238 119L177 140L112 161H0Z',hill:'M205 17L277 5L349 19L339 49L267 47Z'},
  kalos: {nodes:[
    ['Vaniville Town',325,136],['Rota 1',297,120],['Aquacorde Town',263,111],['Rota 2',224,94],
    ['Floresta de Santalune',192,82],['Rota 3',152,61],['Santalune City',108,53],
    ['Rota 4',75,58],['Lumiose City',35,68]
  ],land:'M0 0H386V130L355 151L267 158L185 129L107 117L29 113L0 96Z',hill:'M36 12L128 5L179 29L139 44L81 41Z'}
};
const normalize = value => value.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'')
  .replace(/\broute\b/g,'rota').replace(/[^a-z0-9]+/g,' ').trim();

export function atlasMap(region, area) {
  const diagram=area.diagram;
  if (diagram?.length && diagram.length<=20 && diagram.every(r=>/^[#.GSHD]{1,24}$/.test(r)&&r.length===diagram[0].length)) {
    const colors={'#':'#284e51','.':'#d6bd8c',G:'#79ab69',S:'#8cd8f5',H:'#a75b45',D:'#eec267'};
    const g=diagram.flatMap((r,y)=>[...r].map((cell,x)=>
      `<rect x="${x}" y="${y}" width="1" height="1" fill="${colors[cell]}"/>`)).join('');
    return {label:'Planta autoral · prévia',html:`<svg class="atlas-plan" viewBox="0 0 ${diagram[0].length} ${diagram.length}" role="img" aria-label="${esc('Planta autoral de '+area.name)}" shape-rendering="crispEdges">${g}</svg>`};
  }
  const map=atlas[region];
  const focus=map.nodes.findIndex(([name])=>normalize(name)===normalize(area.name));
  const points=map.nodes.map(([,x,y])=>[x,y]);
  const route=points.map(([x,y],i)=>i===0?`M${x} ${y}`:`H${x}V${y}`).join(' ');
  const nodes=points.map(([x,y],i)=>`<rect x="${x-3}" y="${y-3}" width="6" height="6" rx="1" fill="#f7e4a9" stroke="#304437"/>`+
    (focus===i?`<rect x="${x-9}" y="${y-9}" width="18" height="18" rx="3" stroke="#fff3c2" stroke-width="2" fill="#dd587c" fill-opacity=".45"/><circle cx="${x}" cy="${y}" r="3" fill="#fff4b5"/>`:'')).join('');
  const trees=[[26,35],[47,45],[67,30],[119,22],[154,23],[179,29],[233,32],[275,34],[315,28],[348,35]];
  const cover=trees.map(([x,y])=>`<path d="M${x} ${y}l-5 8h3l-4 6h12l-4-6h3z" fill="#426e58" opacity=".72"/>`).join('');
  return {label:focus<0?'Esquema regional · sem marcador':'Esquema regional · ponto de referência',
    html:`<svg viewBox="0 0 386 172" role="img" aria-label="${esc(focus<0?'Esquema do corredor inicial da região, sem indicar a posição desta área':'Esquema regional com destaque em '+area.name)}"><rect width="386" height="172" fill="#3c8298"/><path d="${map.land}" fill="#78a56d" stroke="#b7c789" stroke-width="7"/><path d="${map.hill}" fill="#577e66"/>${cover}<path d="${route}" fill="none" stroke="#304f40" stroke-width="8" stroke-linejoin="round"/><path d="${route}" fill="none" stroke="#d9b66f" stroke-width="4" stroke-linejoin="round"/>${nodes}</svg>`};
}

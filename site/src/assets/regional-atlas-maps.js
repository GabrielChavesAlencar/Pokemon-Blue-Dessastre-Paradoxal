import {esc} from './utils.js';
import {atlasPositions} from './regional-atlas-positions.js';

const key = name => String(name??'').normalize('NFD').replace(/[\u0300-\u036f]/g,'')
  .toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();
const keyed = record => new Map(Object.entries(record??{}).map(([name,point])=>[key(name),point]));
const atlas = new Map(Object.entries(atlasPositions).map(([id,record])=>[id,{
  ...record, file:'/assets/regional-atlas/'+id+'.png', names:keyed({...record.places,...record.names}),
}]));

export function atlasPosition(region,area) {
  const map=atlas.get(region);
  if(!map)return null;
  const raw=String(area.name??'');
  const name=key(raw);
  const parent=key(raw.split(/\s+[·—–-]\s+/,1)[0].replace(/\s+B?[1-9]F$/i,''));
  const route=name.match(/^(?:rota|route) (\d+)(?: |$)/);
  return (Object.hasOwn(map.areas??{},area.id)?map.areas[area.id]:null)
    ?? map.names.get(name) ?? map.names.get(parent) ?? (route?map.routes[Number(route[1])]:null) ?? null;
}

export function atlasMap(region, area) {
  const map=atlas.get(region);
  if(!map) return {label:'Mapa não disponível',html:'',file:null};
  const [w,h]=map.size;
  const p=atlasPosition(region,area);
  if(!p) return {label:'Mapa regional · sem ponto marcado',file:map.file,
    html:`<img class="atlas-overview" src="${map.file}" width="${w}" height="${h}" alt="Mapa da região, sem posição confirmada para ${esc(area.name)}" loading="lazy" decoding="async"/>`};
  const [x,y]=p;
  const cw=map.span, ch=Math.round(cw/1.85);
  const left=Math.round(Math.max(0,Math.min(w-cw,x-cw/2)));
  const top=Math.round(Math.max(0,Math.min(h-ch,y-ch/2)));
  const radius=Math.max(3,cw/27);
  return {label:'Mapa regional · zoom aproximado',file:map.file,
    html:`<svg class="atlas-zoom" viewBox="${left} ${top} ${cw} ${ch}" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Mapa regional com zoom aproximado em ${esc(area.name)}"><svg x="${left}" y="${top}" width="${cw}" height="${ch}" viewBox="${left} ${top} ${cw} ${ch}" overflow="hidden"><image href="${map.file}" x="0" y="0" width="${w}" height="${h}"/><circle class="atlas-focus-halo" cx="${x}" cy="${y}" r="${radius}" vector-effect="non-scaling-stroke"/><circle class="atlas-focus-ring" cx="${x}" cy="${y}" r="${radius}" vector-effect="non-scaling-stroke"/></svg></svg>`};
}

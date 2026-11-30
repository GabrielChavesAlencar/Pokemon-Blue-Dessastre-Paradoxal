import {readFile, writeFile} from 'node:fs/promises';
import {resolve} from 'node:path';

const names = {kanto:'Kanto', johto:'Johto', hoenn:'Hoenn', sinnoh:'Sinnoh', unova:'Unova', kalos:'Kalos'};
const key = value => value.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase()
  .replace(/\broute\b|\brota\b/g,'rota').replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');
const methodLabels = {Land:'Grama',LandDay:'Grama de dia',LandNight:'Grama à noite',LandMorning:'Grama de manhã',
  Water:'Surf',OldRod:'Vara velha',GoodRod:'Vara boa',SuperRod:'Supervara',Cave:'Caverna',
  CaveDay:'Caverna de dia',CaveNight:'Caverna à noite',RockSmash:'Quebra de pedras'};
const row = (id,name,status,extra={}) => ({id,name,status,methods:[],references:[],...extra});
const pilotRows = data => data.locations.map(a => row(key(a.name), a.name, 'pilot', {
  methods:Object.entries(a.encounters??{}).map(([label,slots])=>({label,slots}))
}));

export function makeRegionalLocations({kanto,johto,johtoPreview,hoenn,sinnoh,unova,unovaGift,kalos}) {
  const johtoRows = pilotRows(johto);
  const knownJohto = new Set(johtoRows.map(r=>key(r.name)));
  const gifts = unovaGift.events?.find(evt=>evt.event_key==='UNOVA_U07_STARTER_GIFT'||evt.key==='UNOVA_U07_STARTER_GIFT'||evt.id==='UNOVA_U07_STARTER_GIFT');
  const starterChoices = gifts?.starter_options?.map(s=>typeof s==='string'?s:s.species)??[];
  const groups = {
    kanto:kanto.locations.map(a=>row(a.id,a.name,a.status==='experimental'?'catalog':a.status==='preview'?'scenario':'review',{
      legacyId:a.id,
      methods:(a.methods??[]).map(m=>({label:methodLabels[m.id]??m.id,slots:m.slots.map(s=>[s.species,s.min,s.max,s.chance])}))
    })),
    johto:[...johtoRows,...johtoPreview.locations.filter(a=>!knownJohto.has(key(a.name)))
      .map(a=>row(a.key.toLowerCase(),a.name,'planned'))],
    hoenn:pilotRows(hoenn),
    sinnoh:sinnoh.areas.map(a=>row(a.id,a.name,'planned',{references:a.speciesCandidates??[]})),
    unova:unova.areas.map(a=>row(a.key,a.name,'planned',{
      gifts:a.key===gifts?.area_key ? starterChoices : []
    })),
    kalos:kalos.areas.map(a=>row(a.id,a.name,a.methods.length||a.diagram?'source':'planned',{
      methods:a.methods, diagram:a.diagram, sources:a.sources
    }))
  };
  const output = {};
  for (const [region,areas] of Object.entries(groups)) {
    const ids = new Set();
    const slugCounts = new Map();
    for (const a of areas) {
      const original = key(a.id);
      const count = (slugCounts.get(original)??0)+1;
      slugCounts.set(original,count);
      a.id = count===1?original:`${original}-${count}`;
      if(!a.id||ids.has(a.id)||!a.name) throw new Error(`Invalid atlas location: ${region}/${a.id}`);
      ids.add(a.id);
      for(const {slots} of a.methods) for(const slot of slots) {
        if (!/^[A-Za-z0-9_]+$/.test(slot[0]) || ![...slot.slice(1,4)].every(Number.isFinite) ||
          slot[1]<1 || slot[2]<slot[1] || slot[2]>100 || slot[3]<0 || slot[3]>100)
          throw new Error(`Invalid exported slot: ${region}/${a.id}`);
      }
    }
    output[region]={name:names[region],areas};
  }
  return {schema:1,kalosRevision:kalos.revision,regions:output};
}

export async function buildRegionalLocations(siteRoot,dist,sinnoh,unova) {
  const read=async name=>JSON.parse(await readFile(resolve(siteRoot,'public/data',name+'.json'),'utf8'));
  const [kanto,johto,johtoPreview,hoenn,kalos,unovaGift]=await Promise.all([
    read('kanto'), read('johto-pilot'), read('johto-preview'), read('hoenn-pilot'), read('kalos-locations-preview'),
    readFile(resolve(siteRoot,'../data/regions/unova-u07-nuvema-events.json'),'utf8').then(JSON.parse)
  ]);
  const data=makeRegionalLocations({kanto,johto,johtoPreview,hoenn,sinnoh,unova,unovaGift,kalos});
  await writeFile(resolve(dist,'data/regional-locations.json'),JSON.stringify(data));
  return Object.fromEntries(Object.entries(data.regions).map(([id,r])=>[id,r.areas.length]));
}

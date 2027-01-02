import {readFile, writeFile} from 'node:fs/promises';
import {resolve} from 'node:path';

const names = {kanto:'Kanto', johto:'Johto', hoenn:'Hoenn', sinnoh:'Sinnoh', unova:'Unova', kalos:'Kalos', alola:'Alola', galar:'Galar', paldea:'Paldea', hisui:'Hisui'};
const key = value => value.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase()
  .replace(/\broute\b|\brota\b/g,'rota').replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');
const methodLabels = {Land:'Grama',LandDay:'Grama de dia',LandNight:'Grama à noite',LandMorning:'Grama de manhã',
  Water:'Surf',OldRod:'Vara velha',GoodRod:'Vara boa',SuperRod:'Supervara',Cave:'Caverna',
  CaveDay:'Caverna de dia',CaveNight:'Caverna à noite',RockSmash:'Quebra de pedras'};
const row = (id,name,status,extra={}) => ({id,name,status,methods:[],references:[],...extra});
const originalSource = url => {
  try {
    const u=new URL(url);
    return u.protocol==='https:'&&!u.username&&!u.password&&!u.port&&(
      (['serebii.net','www.serebii.net'].includes(u.hostname)&&(u.pathname.startsWith('/pokearth/')||u.pathname.startsWith('/legendsarceus/')||['/scarletviolet/areazerounderdepths.shtml','/scarletviolet/titanpokemon.shtml'].includes(u.pathname)))||
      (u.hostname==='github.com'&&/^\/(cristobalmitchell\/pokedex|Scotts-Thoughts\/pokemon-data|PokeAPI\/pokeapi)\/(blob|tree)\//.test(u.pathname))||
      ['pokemondb.net','www.pokemondb.net'].includes(u.hostname)&&u.pathname.startsWith('/location/')||u.hostname==='hisui.beaterstudios.com'||u.hostname==='altissimo1.github.io'||
      (u.hostname==='bulbapedia.bulbagarden.net'&&u.pathname.startsWith('/wiki/'))||
      (['wikidex.net','www.wikidex.net'].includes(u.hostname)&&u.pathname.startsWith('/wiki/'))||
      (u.hostname==='www.gamerguides.com'&&u.pathname.startsWith('/pokemon-ultra-sun-moon/'))||
      (u.hostname==='www.thonky.com'&&u.pathname.startsWith('/pokemon-sword-shield/'))||
      (u.hostname==='www.nintendolife.com'&&u.pathname==='/guides/pokemon-scarlet-and-violet-all-wild-tera-pokemon-locations')||
      (u.hostname==='androdromachebrog.com'&&u.pathname==='/pokemon-legends-top/zukantask0/zukantask104/')||
      (u.hostname==='swordshield.pokemon.com'&&u.pathname.startsWith('/'))||
      (u.hostname==='pokeidb.com'&&u.pathname.startsWith('/location/'))||
      (u.hostname==='playtested.guide'&&u.pathname.startsWith('/pokemon-scarlet-violet/guides/'))
    );
  } catch {return false;}
};
const validOriginal = record => {
  if(!record||!Array.isArray(record.sources)||!record.sources.length||
    !record.sources.every(s=>s?.label&&originalSource(s.url)))return false;
  const noteOk=typeof record.note==='string'&&record.note.length>0&&record.note.length<=220;
  if(record.state!==undefined)
    return ['not-applicable','unverified'].includes(record.state)&&noteOk&&record.groups===undefined;
  return (record.note===undefined||noteOk)&&Array.isArray(record.groups)&&record.groups.length&&
    record.groups.every(g=>g.label&&Array.isArray(g.editions)&&g.editions.length&&
      g.editions.every(x=>typeof x==='string'&&x.length<=40)&&Array.isArray(g.species)&&g.species.length&&
      g.species.every(p=>Number.isInteger(p.number)&&p.number>=1&&p.number<=1025&&
        typeof p.name==='string'&&p.name.length>=2&&p.name.length<=60&&
        (p.variant===undefined||typeof p.variant==='boolean')));
};
// Balanço de desenvolvimento local separado dos contratos históricos do guia G06.2.
// Não acrescenta taxas/MapIDs ou equipes que não foram reexportados.
const unovaRecent={
  "UNOVA_STRIATON_CITY": "Lote 6L: travessias de Surf e itens revisados; ginásio inicial validado.",
  "UNOVA_NIMBASA_CITY": "Lote r2: campanha até Elesa integrada.",
  "UNOVA_DRIFTVEIL_CITY": "Lote 3B: Driftveil, Cold Storage e Clay integrados; 6L revisou travessias.",
  "UNOVA_MISTRALTON_CITY": "Centro Pokémon e retorno após derrota verificados no motor.",
  "UNOVA_ICIRRUS_CITY": "Chegada, centro e passagens verificadas no motor (4C).",
  "UNOVA_OPELUCID_CITY": "Oitavo ginásio integrado, com testes principais de Iris aprovados.",
  "UNOVA_WHITE_FOREST": "Lote do pós-jogo: White Forest, Rota 15 e Rota 14 aprovados.",
  "UNOVA_ROUTE_01": "Margem oeste passou nos testes de travessia.",
  "UNOVA_ROUTE_02": "Percurso e batalha de N verificados no piloto; campanha r2 integrada.",
  "UNOVA_ROUTE_03": "Lote 1C e revisão de Surf 6L integrados.",
  "UNOVA_ROUTE_04": "Lote r2 integrado, incluindo progressão até Nimbasa.",
  "UNOVA_ROUTE_05": "Lote 3B integrado, com batalha em dupla de Cheren.",
  "UNOVA_ROUTE_06": "6L revisou travessias; lote 4A passou no motor.",
  "UNOVA_ROUTE_07": "Lote 4B com Torre Celestial e Skyla integrado.",
  "UNOVA_ROUTE_10": "Lote da campanha até Victory Road integrado.",
  "UNOVA_ROUTE_11": "Waterfall, Crofton e Protector passaram em teste nativo.",
  "UNOVA_ROUTE_12": "Treinadores e itens passaram em teste nativo.",
  "UNOVA_ROUTE_13": "Treinadores e itens passaram em teste nativo.",
  "UNOVA_ROUTE_14": "Três cachoeiras e seis travessias nos dois sentidos passaram no motor.",
  "UNOVA_ROUTE_15": "Lote do pós-jogo integrado com White Forest.",
  "UNOVA_ROUTE_16": "Passagem de Nimbasa, Strength e seis batalhas passaram no motor.",
  "UNOVA_ROUTE_17": "Treinadores e itens passaram no motor.",
  "UNOVA_ROUTE_18": "Conexão aquática revisada no lote final instalado.",
  "UNOVA_DREAMYARD": "Correção 1B protege posições de saves antigos; instalada após testes.",
  "UNOVA_WELLSPRING_CAVE": "Acesso e revisão de Surf no escopo 6L.",
  "UNOVA_PINWHEEL_FOREST": "Itens, treinadores e portão da bicicleta incluídos nas correções.",
  "UNOVA_DESERT_RESORT": "Treinadores e itens passaram na validação do lote.",
  "UNOVA_RELIC_CASTLE": "Travessia integrada no lote de Deserto e Castelo Relíquia; eventos de Darmanitan no pós-jogo.",
  "UNOVA_LOSTLORN_FOREST": "Lote 6B integrado, com passagens de Cut, Surf e Waterfall.",
  "UNOVA_COLD_STORAGE": "Lote 3B integrado, incluindo piso de gelo.",
  "UNOVA_CHARGESTONE_CAVE": "Quatro cristais e passagem ao subsolo persistiram no Continue.",
  "UNOVA_CELESTIAL_TOWER": "Escadas, sino e eventos passaram no lote com Skyla.",
  "UNOVA_TWIST_MOUNTAIN": "Treinadores e passagens passaram no motor.",
  "UNOVA_DRAGONSPIRAL_TOWER": "Eventos Plasma integrados; 6L revisou Surf.",
  "UNOVA_VICTORY_ROAD": "Oito treinadores, 17 itens e travessias de Surf/Strength passaram nos testes por recorte.",
  "UNOVA_ELITE_FOUR": "Segunda Elite e Alder foram vencidos em testes controlados.",
  "UNOVA_POKEMON_LEAGUE": "Campanha, Hall da Fama e retorno a Nuvema testados por recortes.",
  "UNOVA_GIANT_CHASM": "Evento Kyurem no pacote de pós-jogo aprovado.",
  "UNOVA_VILLAGE_BRIDGE": "Batalhas, itens, minijogo, pescador e Surf nos dois sentidos aprovados.",
  "UNOVA_MARVELOUS_BRIDGE": "Lote 6B e correção de porta da ponte integrados.",
  "UNOVA_ABUNDANT_SHRINE": "Captura de Landorus com Tornadus e Thundurus no mesmo save aprovada.",
  "UNOVA_UNDELLA_BAY": "Seis batalhas aquáticas passaram no motor.",
  "UNOVA_STRIATON_GYM": "Um dos oito ginásios cujos testes principais foram aprovados no lote de campanha de 31/12; sem nova prova de jornada natural.",
  "UNOVA_NACRENE_GYM": "Um dos oito ginásios cujos testes principais foram aprovados no lote de campanha de 31/12; sem nova prova de jornada natural.",
  "UNOVA_CASTELIA_GYM": "Um dos oito ginásios cujos testes principais foram aprovados no lote de campanha de 31/12; sem nova prova de jornada natural.",
  "UNOVA_NIMBASA_GYM": "Um dos oito ginásios cujos testes principais foram aprovados no lote de campanha de 31/12; sem nova prova de jornada natural.",
  "UNOVA_DRIFTVEIL_GYM": "Um dos oito ginásios cujos testes principais foram aprovados no lote de campanha de 31/12; sem nova prova de jornada natural.",
  "UNOVA_MISTRALTON_GYM": "Um dos oito ginásios cujos testes principais foram aprovados no lote de campanha de 31/12; sem nova prova de jornada natural.",
  "UNOVA_ICIRRUS_GYM": "Um dos oito ginásios cujos testes principais foram aprovados no lote de campanha de 31/12; sem nova prova de jornada natural.",
  "UNOVA_OPELUCID_GYM": "Um dos oito ginásios cujos testes principais foram aprovados no lote de campanha de 31/12; sem nova prova de jornada natural."
};
const unovaRecentEvidence={label:'Balanço de desenvolvimento · 02/01',url:'https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/d9216ddb4131d0338f92ba7e08626b8416d2ca3c/docs/MAPID_BALANCO_REGIONAL_20270102.md'};
const pilotRows = data => data.locations.map(a => row(key(a.name), a.name, 'pilot', {
  methods:Object.entries(a.encounters??{}).map(([label,slots])=>({label,slots}))
}));

export function makeRegionalLocations({kanto,johto,johtoPreview,hoenn,sinnoh,unova,unovaGift,kalos,alola,galar,paldea,hisui,originals={schema:1,regions:{}},bluePreviews={schema:1,regions:{}},events={schema:1,regions:{}}}) {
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
    unova:unova.areas.map(a=>row(a.key,a.name,unovaRecent[a.key]?'qa':'planned',{
      gifts:a.key===gifts?.area_key ? starterChoices : [],
      ...(unovaRecent[a.key]?{note:unovaRecent[a.key],evidence:[unovaRecentEvidence]}:{})
    })),
    kalos:kalos.areas.map(a=>row(a.id,a.name,a.methods.length||a.diagram?'source':'planned',{
      methods:a.methods, diagram:a.diagram, sources:a.sources
    }))
  };
  if(events.schema!==1||!events.regions)throw new Error('Invalid regional events catalog');
  const allowedLink=url=>typeof url==='string'&&/^https:\/\/github\.com\/GabrielChavesAlencar\/Pokemon-Blue-Dessastre-Paradoxal\/(?:blob\/[a-f0-9]{40}\/|actions\/runs\/\d+)/.test(url);
  const atlases={alola,galar,paldea,hisui};
  if(originals.schema!==1||!originals.regions||Object.keys(originals.regions).some(r=>!Object.hasOwn(atlases,r)))
    throw new Error('Invalid original encounter catalog');
  if(bluePreviews.schema!==1||!bluePreviews.regions||
     Object.keys(bluePreviews.regions).some(r=>!Object.hasOwn(atlases,r)))
    throw new Error('Invalid Blue preview encounter catalog');
  const usedOriginals={};
  for(const [region,atlas] of Object.entries(atlases)){
    if(!atlas)continue;
    const title=names[region];
    const states=new Set(['device-preview','installed-preview','qa','source','design','planned','reference']);
    const seen=new Set();
    const references=originals.regions[region]??{};
    if(atlas.schema!==1||!Array.isArray(atlas.areas)||!Array.isArray(atlas.islands)||
       !Array.isArray(atlas.references)||!Number.isInteger(atlas.projectCount))
      throw new Error('Invalid '+title+' atlas');
    groups[region]=atlas.areas.map(a=>{
      if(!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(a.id)||seen.has(a.id)||!a.name||!a.note||
        !atlas.islands.includes(a.island)||!states.has(a.status)||
        !a.evidence.every(e=>e.label&&allowedLink(e.url))||
        (a.gifts!==undefined&&(!Array.isArray(a.gifts)||!a.gifts.every(g=>/^[A-Z0-9_]+$/.test(g))))||
        (!['planned','reference'].includes(a.status)&&!a.evidence.length))
        throw new Error('Invalid '+title+' atlas area: '+a.id);
      seen.add(a.id);
      const original=references[a.id];
      if(original!==undefined&&original!==null&&!validOriginal(original))
        throw new Error('Invalid original encounters: '+region+'/'+a.id);
      const blue=bluePreviews.regions[region]?.[a.id];
      if(blue&&(!blue.note||!Array.isArray(blue.sources)||!blue.sources.length||
        !blue.sources.every(x=>x.label&&allowedLink(x.url))||!Array.isArray(blue.methods)||
        !blue.methods.length||!blue.methods.every(m=>m.label&&Array.isArray(m.slots)&&m.slots.length&&
          m.slots.reduce((n,slot)=>n+slot[3],0)===100)))
        throw new Error('Invalid Blue preview encounters: '+region+'/'+a.id);
      return row(a.id,a.name,a.status,{...(blue?{
          methods:blue.methods,blueEncounterNote:blue.note,blueEncounterSources:blue.sources
        }:{}),island:a.island,note:a.note,evidence:a.evidence,parent:a.parent,gifts:a.gifts,
        originalEncounters:original?.groups?original:undefined,
        originalEncounterNote:original?.state?original.note:undefined,
        originalEncounterSources:original?.state?original.sources:undefined,
        originalEncounterState:original?.state??(original===null?'not-applicable':original?'reference':'unverified')});
    });
    usedOriginals[region]=seen;
    if(groups[region].some(a=>a.parent&&(!seen.has(a.parent)||a.id===a.parent)))
      throw new Error('Invalid '+title+' atlas parent');
  }
  for(const [region,entries] of Object.entries(events.regions)){
    if(!Object.hasOwn(names,region)||!Array.isArray(entries))throw new Error('Invalid regional events group');
    const areas=groups[region]??(groups[region]=[]);
    for(const entry of entries){
      const gifts=entry.gifts??[], list=entry.events??[], evidence=entry.evidence??[];
      if(!entry.id||!entry.name||
        !gifts.every(s=>/^[A-Z0-9_]+$/.test(s))||
        !list.every(x=>/^[A-Z0-9_]+$/.test(x.species)&&x.label&&allowedLink(x.url))||
        !evidence.every(x=>x.label&&allowedLink(x.url)))throw new Error('Invalid regional event location');
      let area=areas.find(a=>key(a.id)===key(entry.id)||key(a.name)===key(entry.name));
      if(!area){area=row(entry.id,entry.name,'planned');areas.push(area);}
      area.gifts=[...new Set([...(area.gifts??[]),...gifts])];
      area.events=[...(area.events??[]),...list];
      area.evidence=[...(area.evidence??[]),...evidence];
    }
  }
  for(const [region,original] of Object.entries(originals.regions)){
    if(Object.keys(original).some(id=>!usedOriginals[region]?.has(id)))
      throw new Error('Unknown original encounter location: '+region);
  }
  for(const [region,preview] of Object.entries(bluePreviews.regions))
    if(Object.keys(preview).some(id=>!usedOriginals[region]?.has(id)))
      throw new Error('Unknown Blue preview encounter location: '+region);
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
    const atlas=atlases[region];
    output[region]={name:names[region],areas,...(atlas?{
      edition:atlas.edition,islands:atlas.islands,projectCount:atlas.projectCount,scopeLabel:atlas.scopeLabel,planLabel:atlas.planLabel,
      references:atlas.references.filter(r=>r.label&&
        (allowedLink(r.url)||/^https:\/\/(?:www\.pokemon\.com|swordshield\.pokemon\.com|scarletviolet\.pokemon\.com|bulbapedia\.bulbagarden\.net)\//.test(r.url)))
    }:{})};
  }
  return {schema:1,kalosRevision:kalos.revision,regions:output};
}

export async function buildRegionalLocations(siteRoot,dist,sinnoh,unova) {
  const read=async name=>JSON.parse(await readFile(resolve(siteRoot,'public/data',name+'.json'),'utf8'));
  const [kanto,johto,johtoPreview,hoenn,kalos,unovaGift,events,alola,galar,paldea,hisui]=await Promise.all([
    read('kanto'), read('johto-pilot'), read('johto-preview'), read('hoenn-pilot'), read('kalos-locations-preview'),
    readFile(resolve(siteRoot,'../data/regions/unova-u07-nuvema-events.json'),'utf8').then(JSON.parse),
    read('regional-event-locations'), read('alola-atlas'), read('galar-atlas'), read('paldea-atlas'), read('hisui-atlas')
  ]);
  const regionNames=['alola','galar','paldea','hisui'];
  const originals={schema:1,regions:Object.fromEntries(await Promise.all(regionNames.map(async region=>[
    region,JSON.parse(await readFile(resolve(siteRoot,'data/original-encounters',region+'.json'),'utf8'))
  ])))};
  const bluePreviews=JSON.parse(await readFile(resolve(siteRoot,'data/blue-atlas-preview-encounters.json'),'utf8'));
  const data=makeRegionalLocations({kanto,johto,johtoPreview,hoenn,sinnoh,unova,unovaGift,kalos,events,alola,galar,paldea,hisui,originals,bluePreviews});
  await writeFile(resolve(dist,'data/regional-locations.json'),JSON.stringify(data));
  return Object.fromEntries(Object.entries(data.regions).map(([id,r])=>[id,r.areas.length]));
}


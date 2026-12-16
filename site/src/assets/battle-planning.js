import {categorizeEndgame,hasRegionalEndgame,isGymCupName} from './battle-endgame.js';
import {endgameReferenceSupplement} from './battle-endgame-data.js';
const supported=new Set(['KANTO','JOHTO','HOENN','SINNOH','UNOVA','KALOS','ALOLA','GALAR','HISUI','PALDEA']);
const roles=new Set(['trainer','gym','elite','champion','rival','story']);
const cache=new WeakMap();
// Retail HGSS rematch trainer IDs, not runtime MapIDs, first battles or story doubles.
const johtoFullPower=new Map([
  ['gym:Falkner',712],['gym:Bugsy',713],['gym:Whitney',714],['gym:Morty',715],
  ['gym:Chuck',718],['gym:Jasmine',717],['gym:Pryce',716],['gym:Clair',719],
  ['elite:Will',702],['elite:Koga',703],['elite:Bruno',704],['elite:Karen',705],['champion:Lance',701]
]);
export const johtoFullPowerLabel='2º time · Full Power';
const isLink=s=>typeof s==='string'&&/^https:\/\/[a-z0-9.-]+(?:[/?#]|$)/i.test(s);
export function decodeBattlePlanning(data,region){
  if(data?.schema!==1||data.region!==region||!Array.isArray(data.sources)||!Array.isArray(data.rows))
    throw Error('battle-references-invalid');
  const sources=data.sources.map(s=>{
    if(!Array.isArray(s)||typeof s[0]!=='string'||!isLink(s[1]))throw Error('battle-reference-source-invalid');
    return s;
  });
  const rows=[...data.rows];
  for(const {sourcePair,row} of endgameReferenceSupplement[region]??[]){
    const index=sources.length;sources.push(sourcePair);const ownRow=[...row];ownRow[3]=index;rows.push(ownRow);
  }
  const records=rows.map((r,i)=>{
    if(!Array.isArray(r)||typeof r[0]!=='string'||!r[0]||typeof r[1]!=='string'||!roles.has(r[2])||
       !Number.isInteger(r[3])||!sources[r[3]]||!Array.isArray(r[4]))
      throw Error('battle-reference-row-invalid');
    const [name,area,role,sourceId,slots,variant,roleLabel,note,match,proof,qa]=r;
    const qaUrl=typeof qa==='string'&&/^https:\/\/github\.com\/GabrielChavesAlencar\/Pokemon-Blue-Dessastre-Paradoxal\/actions\/runs\/\d+$/.test(qa)?qa:null;
    const [sourceGame,source]=sources[sourceId];
    const team=slots.map(p=>{
      if(!Array.isArray(p)||typeof p[0]!=='string'||!p[0]||
        !Number.isInteger(p[1])||p[1]<1||p[1]>100)throw Error('battle-reference-roster-invalid');
      return {species:p[0],level:p[1],formLabel:p[2]||'',dex:p[3]||null,reference:true};
    });
    const rematchId=region==='JOHTO'?johtoFullPower.get(role+':'+name):null;
    const fullPower=Boolean(rematchId&&team.length===6&&match==='Registro hgss-'+rematchId&&
      sourceGame==='Pokémon HeartGold / SoulSilver'&&
      /^https:\/\/github\.com\/pret\/pokeheartgold\/blob\/[0-9a-f]{40}\/files\/poketool\/trainer\/trainers\.json#L[1-9][0-9]*$/.test(source));
    const phase=categorizeEndgame({region,name,area,role,roleLabel,note,match,variant,sourceGame,source,team});
    const {role:phaseRole,roleLabel:phaseRoleLabel,...phaseVariant}=phase;
    return {id:'future-'+region.toLowerCase()+'-'+i,region,name,area,role:phaseRole??role,
      roleLabel:phaseRoleLabel??(roleLabel||''),origin:'official-game-reference',planning:true,source,sourceGame,
      note:note||'',match:match||'',qa:qaUrl,variants:team.length?[{label:fullPower?johtoFullPowerLabel:(phaseVariant.label||variant||'Equipe da edição de referência'),
      ...phaseVariant,
      ...(fullPower?{kind:'rematch',referenceTrainerId:rematchId}:{}),
      levelPolicy:'historical-reference',team,sourceGame,source,area,note:note||'',match:match||'',proof:isLink(proof)?proof:null,qa:qaUrl}]:[]};
  });
  return {records,error:false};
}
export async function loadBattlePlanning(region,fetcher=fetch){
  if(!supported.has(region))return {records:[],error:false};
  if(!cache.has(fetcher))cache.set(fetcher,new Map());
  const m=cache.get(fetcher);
  if(!m.has(region)){
    const request=(async()=>{
      const res=await fetcher('/data/planned-battles-'+region.toLowerCase()+'.json');
      if(!res.ok)throw Error('battle-reference-unavailable');
      return decodeBattlePlanning(await res.json(),region);
    })().catch(()=>{m.delete(region);return {records:[],error:true};});
    m.set(region,request);
  }
  return m.get(region);
}
const key=s=>String(s??'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toUpperCase().replace(/[^A-Z0-9]/g,'');
function nkey(p){
  return key(String(p).replace(/♀/g,'FE').replace(/♂/g,'MA'));
}
const teamKey=(v)=>v.team.map(p=>nkey(p.species)+':'+p.level).join(',');
const reportRole=(role,kind)=>kind==='trainer'?['trainer','postgame'].includes(role):
  kind==='boss'?['gym','rival','story','kahuna','postgame'].includes(role):
  ['elite','champion','cup','star-cup','title-finalist','title-defense'].includes(role);
const ownsReference=(k,v)=>v.regionalEndgame?k.regionalEndgame&&k.label===v.label&&k.source===v.source&&k.note===v.note&&teamKey(k)===teamKey(v):teamKey(k)===teamKey(v);
export const regionalPhaseList=row=>row.variants.filter(v=>v.regionalEndgame||v.referenceTrainerId);
export function plannedRowsFor(native,planning,kind,region){
  const nativeBy=new Map();
  for(const row of native.filter(r=>r.region===region)){
    const id=row.role+':'+key(row.name);
    if(!nativeBy.has(id))nativeBy.set(id,[]);
    nativeBy.get(id).push(row);
  }
  const choices=[...(planning?.records??[])];
  if(kind==='boss'&&region==='GALAR'){
    // Same documented Cup team can be found from the gym leader card. The battle remains in Wyndon.
    for(const row of planning?.records??[]){
      if(row.region===region&&['cup','star-cup'].includes(row.role)&&isGymCupName(row.name)&&row.variants.some(v=>v.regionalEndgame))
        choices.push({...row,id:row.id+'-cup',role:'gym',roleLabel:row.name==='Bede'?'Sucessor do ginásio de Ballonlea':'Líder de ginásio',variants:regionalPhaseList(row)});
    }
  }
  const eligible=choices.filter(row=>{
    if(row.region!==region||!reportRole(row.role,kind))return false;
    const hits=nativeBy.get(row.role+':'+key(row.name))??[];
    return !hits.some(n=>row.variants.some(v=>n.variants.some(k=>ownsReference(k,v)) &&
        (row.role!=='trainer'||key(n.area)===key(row.area)||!key(row.area)||/^Local n[aã]o identificado/i.test(row.area))));
  });
  const groups=new Map();
  // Base encounters precede additional versions even when the raw archive sorts by trainer ID.
  if(hasRegionalEndgame(region))eligible.sort((a,b)=>Number(Boolean(regionalPhaseList(a).length))-Number(Boolean(regionalPhaseList(b).length)));
  for(const row of eligible){
    // Named lead opponents can have many versions/encounters. Never combine
    // separate ordinary NPCs by the same display name without a verified area.
    const named=['gym','elite','champion','rival','kahuna','cup','star-cup','title-defense','title-finalist','postgame'].includes(row.role)||
      (row.role==='story'&&!/grunt|recruit|recruta|membro|member/i.test(row.name));
    const id=named?row.role+':'+key(row.name):row.id;
    const existing=groups.get(id);
    if(!existing){groups.set(id,{...row,variants:[...row.variants]});continue;}
    // Keep the first gym's location on the card; the Dojo belongs to the rematch variant.
    if(row.area!==existing.area&&!regionalPhaseList(row).length)existing.area='';
    existing.variants.push(...row.variants);
    existing.qa??=row.qa;
  }
  return [...groups.values()].sort((a,b)=>Number(Boolean(b.qa))-Number(Boolean(a.qa)));
}

import path from 'node:path';
import {readFile} from 'node:fs/promises';

const regionNames={DECADES:'Decades',KANTO:'Kanto',JOHTO:'Johto',HOENN:'Hoenn'};
const modes=['beginner','intermediate','advanced','master'];
const variant=(key,label,kind,levelPolicy,team,extra={})=>({key,label,kind,levelPolicy,team,...extra});
const scope=(region,id,data)=>({id:region.toLowerCase()+':'+id,region,...data});
const idPart=x=>String(x).normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');
const describeStarter=(species)=>'Inicial escolhido: '+species;
const teamOf=pack=>pack.map(p=>{
  const [species,level]=Array.isArray(p)?p:[p.species,p.level];
  if(typeof species!=='string'||!species||!Number.isInteger(level)||level<1||level>100)throw Error('battle-catalog: Pokémon ou nível inválido');
  return {species,level,...(Number.isInteger(p.form)&&p.form>0?{form:p.form}:{})};
});
function kantoRole(row){
  if(row.leader)return 'gym';
  if(row.role==='Elite Four')return 'elite';
  if(row.role==='Campeão')return 'champion';
  if(/rival/i.test(row.role))return 'rival';
  if(/rocket|chefe/i.test(row.role))return 'story';
  return 'trainer';
}
function pilotRole(row){
  if(row.leader)return 'gym';
  if(/elite four/i.test(row.area))return 'elite';
  if(/campe[aã]o/i.test(row.area))return 'champion';
  if(/^(brendan|may|silver|wally)(?:\s|$)/i.test(row.name))return 'rival';
  if(/rocket|magma|aqua/i.test(row.name))return 'story';
  return 'trainer';
}
const same=(a,b)=>a.length===b.length&&a.every((x,i)=>x===b[i]);
const allIds=new Set(modes);

export function normalizeBattleCatalog({regular,story,kanto,hoenn,johto,kantoPower}){
  if(kantoPower.region!=='KANTO'||kantoPower.full_power_offset!==100||!Array.isArray(kantoPower.teams))throw Error('battle-catalog: contrato Kanto Full Power inválido');
  const rows=[];
  for(const t of regular.trainers)rows.push(scope('DECADES',t.id,{
    name:t.name,area:t.location,role:'trainer',roleLabel:t.trainerClass,origin:'decades-pbs',href:'/treinadores/'+encodeURIComponent(t.id),
    variants:[variant('base','Equipe-base PBS','first','campaign',teamOf(t.team))]}));
  for(const t of story.masters){
    const levels=t.campaignVariants.filter(v=>v.origin==='blue-engine'&&allIds.has(v.id));
    if(new Set(levels.map(v=>v.id)).size!==modes.length||levels.length!==modes.length)throw Error('battle-catalog: perfil de mestre incompleto '+t.id);
    rows.push(scope('DECADES',t.id,{
      name:t.name,area:t.location,role:'master-trainer',roleLabel:'Mestre de tipo',origin:'blue-engine',href:'/chefes/'+encodeURIComponent(t.id),
      variants:levels.map(v=>{
        if(v.levelPercent!==(v.id==='master'?90:70))throw Error('battle-catalog: escala de mestre divergente '+t.id);
        return variant(v.id,v.label+' · Duplas','first','campaign',teamOf(v.team),{difficulty:[v.id]});
      })
    }));
  }
  for(const t of story.bosses){
    const confirmed=t.variants.filter(v=>v.origin==='blue-pbs');
    if(!confirmed.length)continue;
    rows.push(scope('DECADES',t.id,{
      name:t.name,area:t.location,role:'story',roleLabel:'Chefe da história',origin:'blue-pbs',href:'/chefes/'+encodeURIComponent(t.id),
      variants:confirmed.map(v=>variant(v.id,v.label,'configured','not-proven',teamOf(v.team)))
    }));
  }
  const areas=new Map(kanto.locations.map(a=>[a.id,a.name]));
  const matchedPower=new Set();
  for(const t of kanto.trainers){
    const role=kantoRole(t);
    const contractRoles={gym:'gym_leader',elite:'elite_four',champion:'champion'};
    const power=kantoPower.teams.filter(row=>row.name===t.name&&row.role_at_time===contractRoles[role]);
    rows.push(scope('KANTO',t.id,{
      name:t.name,area:areas.get(t.location)??'',role,roleLabel:t.role,origin:'kanto-pbs',
      href:(t.leader?'/chefes/':'/treinadores/')+encodeURIComponent(t.id),
      variants:t.variants.map((v,i)=>{
        const team=teamOf(v.team);
        const proof=power.find(x=>same(x.species,team.map(p=>p.species))&&same(x.levels,team.map(p=>p.level)));
        if(proof){
          const key=proof.kind+':'+proof.version;
          if(matchedPower.has(key))throw Error('battle-catalog: Full Power duplicado '+key);
          matchedPower.add(key);
          // The serialized PBS export groups these versions by challenger and
          // loses version/starter on the appended rows. The authored contract
          // identifies the roster, but not which starter those legacy IDs use.
          const qualifier=role==='champion'?' · variante '+proof.version:'';
          return variant('rematch-'+proof.version,'2º time · Full Power'+qualifier,'rematch','campaign',team,{sourceGame:proof.source_game});
        }
        if(power.length&&!v.starter&&t.variants.length>power.length+1)throw Error('battle-catalog: perfil adicional de chefe sem origem '+t.id);
        const label=v.starter?describeStarter(v.starter):t.variants.length-power.length>1?'Perfil '+(i+1)+' do PBS':'1º time · Equipe-base';
        return variant('base-'+(i+1),label,power.length||v.starter||t.variants.length===1?'first':'configured','campaign',team);
      })}));
  }
  if(matchedPower.size!==kantoPower.teams.length)throw Error('battle-catalog: equipe Full Power sem correspondência no catálogo PBS');
  for(const [region,pilot] of [['JOHTO',johto],['HOENN',hoenn]]){
    for(const [i,t] of pilot.trainers.entries()){
      const role=pilotRole(t);
      rows.push(scope(region,(i+1)+'-'+idPart(t.name),{
        name:t.name,area:t.area,role,roleLabel:({gym:'Líder de ginásio',elite:'Elite Four',champion:'Campeão',rival:'Rival',story:'Chefe da história'})[role]??'Treinador',
        origin:region==='JOHTO'?'johto-pilot':'hoenn-pilot',
        variants:t.teams.map((v,j)=>{
          const difficulty=region==='JOHTO'&&v.label==='Normal'?modes.slice(0,3):region==='JOHTO'&&v.label==='Master'?['master']:null;
          return variant('base-'+(j+1),v.label,'first','campaign',teamOf(v.pokemon),difficulty?{difficulty}:{});
        })
      }));
    }
  }
  if(new Set(rows.map(r=>r.id)).size!==rows.length||rows.some(r=>!r.variants.length||r.variants.some(v=>!v.team.length)))throw Error('battle-catalog: identidade duplicada ou time vazio');
  return {
    schema:1,
    regions:Object.entries(regionNames).map(([id,name])=>({id,name,count:rows.filter(row=>row.region===id).length})),
    notices:[
      {id:'SINNOH',name:'Sinnoh',href:'/sinnoh?aba=treinadores',reason:'Contratos e referências no guia; sem exportação completa de equipes nativas desta campanha.'},
      {id:'UNOVA',name:'Unova',href:'/unova',reason:'Contratos publicados; times e níveis de batalha do jogo ainda não confirmados no portal.'},
      {id:'KALOS',name:'Kalos',href:'/status-implementacao',reason:'Mapas e lutas em programação; sem catálogo integrado nesta versão.'},
      {id:'ALOLA',name:'Alola',href:'/status-implementacao',reason:'Sem exportação de equipes implementadas.'},
      {id:'GALAR',name:'Galar',href:'/status-implementacao#status-galar',reason:'Campanha base com módulos publicados; veja as equipes de fonte e QA abaixo. Sem exportação completa certificada da campanha integrada.'},
      {id:'PALDEA',name:'Paldea',href:'/status-implementacao',reason:'Sem exportação de equipes implementadas.'},
      {id:'HISUI',name:'Hisui',href:'/status-implementacao',reason:'Sem exportação de equipes implementadas.'}
    ],
    rows
  };
}

export async function generateBattleCatalog(siteRoot){
  const inputs={regular:'public/data/regular-trainers.json',story:'public/data/story-trainers.json',
    kanto:'public/data/kanto.json',hoenn:'public/data/hoenn-pilot.json',johto:'public/data/johto-pilot.json',
    kantoPower:'../data/kanto-full-power.json'};
  const source=Object.fromEntries(await Promise.all(Object.entries(inputs).map(async ([k,file])=>[k,
    JSON.parse(await readFile(path.join(siteRoot,file),'utf8'))])));
  const campaignEvidence=validateCampaignEvidence(JSON.parse(await readFile(path.join(siteRoot,'public/data/campaign-evidence.json'),'utf8')));
  return {...normalizeBattleCatalog(source),campaignEvidence};
}

export function validateCampaignEvidence(d) {
  const regions=new Set(['DECADES','KANTO','JOHTO','HOENN','SINNOH','UNOVA','KALOS','ALOLA','GALAR','PALDEA','HISUI']);
  const scopes=new Set(['map','trainer','boss','league']);
  const states=new Set(['qa-source','qa-mounted','qa-tested','android']);
  const safeText=s=>typeof s==='string'&&s.length>0&&s.length<=280;
  const mapId=id=>Number.isInteger(id)&&id>0&&id<=99999;
  const origin=s=>s&&/^[a-f0-9]{40}$/.test(s.ref)&&/^(?:scripts|qa|android|docs)\/[\w./-]+$/.test(s.path)&&s.path.split('/').every(x=>x&&x!=='.'&&x!=='..');
  const fails=()=>{throw new Error('campaign-evidence-invalid');};
  if(d?.schema!==1||!/^\d{4}-\d{2}-\d{2}$/.test(d.date)||![d.maps,d.teams,d.roadmap].every(Array.isArray))fails();
  const keys=new Set();
  for(const row of d.teams){
    if(!row||!regions.has(row.region)||!scopes.has(row.kind)||row.kind==='map'||!safeText(row.name)||!safeText(row.area)||
      !/^[a-z0-9-]+$/.test(row.id)||keys.has(row.id)||!states.has(row.status)||row.status==='android'||!origin(row.source)||
      (row.map!==null&&!mapId(row.map))||(row.note!==undefined&&!safeText(row.note))||
      !Array.isArray(row.team)||!row.team.length||row.team.length>6||row.team.some(p=>!p||!/^[A-Z0-9_]+$/.test(p.species)||
      !Number.isInteger(p.level)||p.level<1||p.level>100||(p.tera!==undefined&&!/^[A-Z]+$/.test(p.tera))||
      (p.form!==undefined&&(!Number.isInteger(p.form)||p.form<1))))fails();
    keys.add(row.id);
  }
  for(const row of d.maps)if(!row||!regions.has(row.region)||!safeText(row.name)||!safeText(row.note)||!states.has(row.status)||
    !origin(row.source)||!Array.isArray(row.ids)||!row.ids.length||row.ids.some(id=>!mapId(id)))fails();
  for(const row of d.roadmap)if(!row||!regions.has(row.region)||!scopes.has(row.scope)||!safeText(row.label)||!origin(row.source))fails();
  return d;
}

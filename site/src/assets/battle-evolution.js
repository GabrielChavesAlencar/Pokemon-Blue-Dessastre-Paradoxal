import {esc,pokemonPath,sprite} from './utils.js';

const levelMethod=new Set(['Level','LevelMale','LevelFemale','LevelDay','LevelNight','LevelMorning','LevelAfternoon','LevelEvening']);
const stoneMethod=new Set(['Item','ItemMale','ItemFemale','ItemDay','ItemNight']);
const tradeMethod=new Set(['Trade','TradeMale','TradeFemale','TradeDay','TradeNight','TradeItem']);
const friendshipMethod=new Set(['Happiness','HappinessMale','HappinessFemale','HappinessDay','HappinessNight']);
const excluded=new Set(['Legendary','Mythical','UltraBeast','Paradox','Pending','DessastreParadoxal','Regional','RegionalForm','Convergent','Mega','Gigantamax']);
const fixedTeamRoles=new Set(['gym','elite','champion']);
const scalableTeamRoles=new Set(['trainer','story','rival','master-trainer']);
// A narrative boss, Rocket admin, rival or type master is not a League
// opponent just because of a label on its trainer class.
const fixedTrainerType=/(?:^|_)(?:LEADER|GYMLEADER|GYM_LEADER|ELITE|ELITEFOUR|ELITE_FOUR|CHAMPION)(?:_|$)/;
export function isDynamicTrainer(row){
  const type=String(row.trainerType??row.typeId??row.trainerClass??'').toUpperCase();
  return !row.planning&&!fixedTeamRoles.has(row.role)&&scalableTeamRoles.has(row.role)&&!fixedTrainerType.test(type);
}
const conditions={Male:'macho',Female:'fêmea',Day:'de dia',Night:'à noite',Morning:'de manhã',Afternoon:'à tarde',Evening:'ao anoitecer'};
const condition=method=>Object.keys(conditions).find(suffix=>method.endsWith(suffix));
const dexId=value=>String(value??'').replace(/♀/g,'FE').replace(/♂/g,'MA').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toUpperCase().replace(/[^A-Z0-9_]/g,'');
const validLevel=value=>/^[0-9]{1,3}$/.test(String(value??''))&&Number(value)>=1&&Number(value)<=100;
const scaled=(value,percent)=>Math.max(1,Math.floor(Number(value)*percent/100));

export function evolutionThreshold(method,parameter){
  if(levelMethod.has(method)&&Number.isInteger(Number(parameter))&&Number(parameter)>0)return Number(parameter)+5;
  if(stoneMethod.has(method))return 30;
  if(tradeMethod.has(method))return 40;
  if(friendshipMethod.has(method))return 45;
  return null;
}
function speciesData(key,model,details){
  const data=details?.species?.[key],pokemon=model?.byId?.get(key);
  const protectedForm=/[,]/.test(key)||Boolean(data?.base||data?.form||pokemon?.future||pokemon?.form||data?.pending)||
    [...(data?.flags??[]),...(pokemon?.flags??[])].some(flag=>excluded.has(flag));
  return {data,pokemon,protectedForm};
}
function slotKey(slot,model,details){
  const byId=model?.byId;
  const own=byId?.get(slot.species)??byId?.get(dexId(slot.species));
  const fallback=slot.reference&&slot.dex?model?.catalog?.species?.find(p=>p.number===slot.dex):null;
  const base=own?.id??fallback?.id??dexId(slot.species);
  if(slot.formLabel)return null;
  if(!slot.form)return base;
  return [base+','+slot.form,base+'_'+slot.form].find(id=>details?.species?.[id])??null;
}
function direct(key,model,details){
  const {data,protectedForm}=speciesData(key,model,details);
  return (data?.evolutions??[]).filter(row=>Array.isArray(row)&&typeof row[0]==='string'&&typeof row[1]==='string'&&row[1]!=='None'&&row[0]!==key)
    .map(([target,method,param])=>{
      const to=speciesData(target,model,details);
      return {from:key,target,method,param,condition:condition(method),threshold:protectedForm||to.protectedForm||!to.data
        ?null:evolutionThreshold(method,param)};
    });
}
export function evolutionBranches(key,model,details){
  const steps=[];
  const follow=(id,from,depth)=>{
    if(depth===3)return;
    for(const edge of direct(id,model,details)){
      if(from.has(edge.target))continue;
      steps.push(edge);
      follow(edge.target,new Set([...from,edge.target]),depth+1);
    }
  };
  if(key)follow(key,new Set([key]),0);
  return steps.filter((edge,i)=>steps.findIndex(row=>row.from===edge.from&&row.target===edge.target&&row.method===edge.method&&row.param===edge.param)===i);
}
export function projectSpecies(key,atLevel,model,details){
  let current=key;
  for(let i=0;i<3;i++){
    const candidates=direct(current,model,details).filter(x=>x.threshold!==null&&x.threshold<=atLevel);
    const targets=new Set(candidates.map(x=>x.target));
    if(targets.size>1||candidates.length&&!candidates.some(x=>!x.condition))
      return {species:current,uncertain:true};
    if(targets.size!==1)break;
    current=candidates[0].target;
  }
  return {species:current,uncertain:false};
}
const specialLevelMethods={
  Silcoon:'depende da personalidade do Wurmple',
  Cascoon:'depende da personalidade do Wurmple (outro grupo)',
  Ninjask:'evolução principal',
  Shedinja:'bônus ao evoluir para Ninjask, com espaço no time e uma Poké Bola',
  AttackGreater:'Ataque maior que Defesa',
  DefenseGreater:'Defesa maior que Ataque',
  AtkDefEqual:'Ataque igual à Defesa'
};
function methodLabel(edge,details){
  const {method,param}=edge;
  const item=details?.items?.[param]??param;
  const extra=edge.condition?' · '+conditions[edge.condition]:'';
  if(levelMethod.has(method))return 'Nível natural '+param+extra;
  if(Object.hasOwn(specialLevelMethods,method))return 'Nível natural '+param+' · '+specialLevelMethods[method];
  if(stoneMethod.has(method))return 'Item: '+item+extra;
  if(tradeMethod.has(method))return 'Troca'+(method==='TradeItem'?' com '+item:'')+extra;
  if(friendshipMethod.has(method))return 'Amizade'+extra;
  if(method==='HappinessMoveType')return 'Amizade e golpe do tipo '+(param==='FAIRY'?'Fada':param);
  if(method==='LocationFlag')return 'Subir de nível perto de '+({MossRock:'uma Rocha Musgosa',IceRock:'uma Rocha de Gelo'}[param]??param);
  return method.replace(/([a-z])([A-Z])/g,'$1 $2')+(param?' · '+item:'');
}
// The campaign's automatic trainer rules and the Pokédex's branching
// methods are distinct. Never present a reference branch as a simulated change.
export function evolutionChoices(key,model,details){
  const steps=direct(key,model,details);
  const options=new Map();
  for(const edge of steps){
    if(!options.has(edge.target))options.set(edge.target,{species:edge.target,bonus:edge.method==='Shedinja',methods:[]});
    const choice=options.get(edge.target);
    choice.bonus&&=edge.method==='Shedinja';
    choice.methods.push(edge);
  }
  if(options.size<2)return [];
  return [...options.values()];
}
const name=(key,model)=>model?.byId?.get(key)?.name??key;
function spriteName(key,model,slot){
  const byId=model?.byId;
  const base=slot&&(byId?.get(slot.species)??byId?.get(dexId(slot.species))
    ??(slot.dex?model?.catalog?.species?.find(p=>p.number===Number(slot.dex)):null));
  const sourceForm=slot?.form||slot?.formLabel;
  const exact=sourceForm?(slot.formLabel?null:byId?.get(key)?.form?byId.get(key):null):
    byId?.get(key)??byId?.get(dexId(key));
  const entity=exact??base;
  const dex=Number(slot?.dex);
  const art=entity?sprite(entity):Number.isInteger(dex)&&dex>=1&&dex<=1025?sprite(dex):'/assets/fan-placeholder.svg';
  const unknownForm=!exact&&(slot?.formLabel||slot?.form);
  const label=(exact?.name??slot?.species??entity?.name??key)+(unknownForm?' · '+(slot.formLabel??('Forma '+slot.form)):'');
  const content='<img alt="" loading="lazy" width="40" height="40" src="'+esc(art)+'" data-fallback="/assets/fan-placeholder.svg"'+
    (unknownForm?' title="Imagem da espécie-base"':'')+'><strong>'+esc(label)+'</strong>';
  return entity?'<a class="battle-evolution-species" href="'+esc(pokemonPath(entity))+'">'+content+'</a>':
    '<span class="battle-evolution-species">'+content+'</span>';
}
function changeLabel(edge,modes){
  if(edge.threshold===null)return 'Sem mudança automática confirmada';
  const byRate=[...new Set(modes.map(m=>m.percent))].map(percent=>{
    const player=Math.ceil(edge.threshold*100/percent);
    return (percent===90?'Master':'Outros modos')+': '+(player<=100?'sua equipe ≥ '+player:'não atinge até o nível 100');
  });
  return 'Inimigo nv. '+edge.threshold+(edge.condition?' se '+conditions[edge.condition]:'')+(byRate.length?' · '+byRate.join(' / '):'');
}
const state=new Map();
const requests=new WeakMap();
function requestDetails(loadDetails){
  if(!requests.has(loadDetails)){
    const promise=Promise.resolve().then(loadDetails);
    requests.set(loadDetails,promise);
    promise.catch(()=>requests.delete(loadDetails));
  }
  return requests.get(loadDetails);
}
const panes=[['base','Equipe-base'],['nivel','Time por nível'],['evolucoes','Evoluções']];
let sequence=0;
export function clearBattleTeamTabs(){state.clear();}
export function battleTeamTabs(base,context,settings={}){
  const id='battle-team-tabs-'+(settings.position??('single-'+(++sequence)));
  state.set(id,{context,modes:settings.modes??[],dynamic:settings.dynamic===true&&(settings.modes??[]).length>0,reference:settings.reference===true,playerLevel:settings.playerLevel,details:settings.details});
  return '<div class="battle-team-tabs" data-team-tabs="'+id+'"><div role="tablist" aria-label="Informações da equipe">'+
    panes.map(([key,title],i)=>'<button type="button" role="tab" id="'+id+'-'+key+'" aria-controls="'+id+'-panel-'+key+'" aria-selected="'+!i+'" tabindex="'+(i?-1:0)+'" data-team-tab="'+key+'">'+title+'</button>').join('')+'</div>'+
    panes.map(([key],i)=>'<div role="tabpanel" id="'+id+'-panel-'+key+'" aria-labelledby="'+id+'-'+key+'"'+(i?' hidden':'')+' tabindex="0" data-team-panel="'+key+'">'+(i?'':base)+'</div>').join('')+'</div>';
}
function choiceList(x,model,details,modes){
  if(!x.choices?.length)return '';
  return '<div class="battle-choices"><strong>Opções de evolução</strong><ul>'+x.choices.map(choice=>{
    const next=evolutionBranches(choice.species,model,details).filter(step=>step.from===choice.species);
    return '<li>'+spriteName(choice.species,model)+(choice.bonus?' <b class="battle-choice-bonus">Bônus</b>':'')+
      '<small>'+choice.methods.map(edge=>esc(methodLabel(edge,details))+
        (edge.threshold!==null?' · '+esc(changeLabel(edge,modes)):'')).join(' / ')+'</small>'+
      (next.length?'<small>Depois: '+next.map(edge=>esc(name(edge.target,model))+' ('+esc(methodLabel(edge,details))+')').join(' / ')+'</small>':'')+'</li>';
  }).join('')+'</ul></div>';
}
const rosterList=(roster,model,details,modes=[])=>'<ol class="battle-evolution-roster">'+roster.map(x=>'<li>'+spriteName(x.species,model)+
    (x.level?' <span>Nv. '+esc(x.level)+'</span>':'')+(x.uncertain?' <small>O simulador não escolhe quando falta confirmar a condição ou há mais de um destino elegível.</small>':'')+
    (x.choices?.length&&!x.uncertain?' <small>O time previsto não muda automaticamente neste nível. Confira as condições abaixo.</small>':'')+
    choiceList(x,model,details,modes)+'</li>').join('')+'</ol>';
function referenceEvolutionSteps(key,model,details){
  const steps=evolutionBranches(key,model,details);
  if(!steps.length)return '<p class="data-note">'+(key&&details?.species?.[key]?'Nenhuma próxima evolução listada.':'Sem dados de evolução para esta espécie ou forma.')+'</p>';
  return '<div class="battle-choices"><strong>Evoluções de referência</strong><ul>'+steps.map(edge=>
    '<li><small>'+esc(name(edge.from,model))+' →</small>'+spriteName(edge.target,model)+
      (edge.method==='Shedinja'?' <b class="battle-choice-bonus">Bônus</b>':'')+
      '<small>'+esc(methodLabel(edge,details))+'</small></li>'
  ).join('')+'</ul></div>';
}
function referenceTeam(variant,model,details){
  return '<p class="data-note">Níveis da equipe na edição original. As evoluções vêm da Pokédex e não são uma previsão para este treinador no Blue.</p>'+
    '<ol class="battle-evolution-roster">'+variant.team.map(slot=>{
      const key=slotKey(slot,model,details);
      return '<li>'+spriteName(key??slot.species,model,slot)+' <span>Nv. '+esc(slot.level)+' na referência</span>'+
        (details?referenceEvolutionSteps(key,model,details):'')+'</li>';
    }).join('')+'</ol>';
}
function levelPanel(config,model,details,input){
  const {context:variant,modes,dynamic,reference}=config;
  if(reference)return referenceTeam(variant,model,details);
  if(!modes.length)return '<p class="data-note">Esta equipe não tem escala por nível confirmada no Blue.</p>'+rosterList(variant.team,model);
  const actual=input!==undefined?input:config.playerLevel;
  const highest=validLevel(actual)?Number(actual):null;
  const withExample=highest??50;
  return '<p class="data-note">'+(highest?'Maior nível informado: ':'Exemplo (informe seu maior nível na ficha): ')+withExample+
    '. '+(dynamic?'Prévia da evolução dos Pokémon do time-base. Horário e gênero podem mudar o resultado; reforços do Master e outros ajustes de batalha não são simulados aqui.':'O nível escala, mas o time autoral deste confronto não evolui automaticamente.')+'</p>'+
    [...new Set(modes.map(m=>m.percent))].map(percent=>{
      const lv=scaled(withExample,percent);
      const roster=variant.team.map(slot=>{
        const key=slotKey(slot,model,details);
        const result=dynamic&&key&&details&&!slot.preview&&!slot.shadow?projectSpecies(key,lv,model,details):null;
        const species=result?.species??key??slot.species;
        return {species,level:lv,uncertain:result?.uncertain,
          choices:dynamic&&key&&details&&!slot.preview&&!slot.shadow?evolutionChoices(species,model,details):[]};
      });
      return '<h4>'+esc(modes.filter(m=>m.percent===percent).map(m=>m.label).join(', '))+' · nv. '+lv+'</h4>'+rosterList(roster,model,details,modes);
    }).join('');
}
function evolutionsPanel(config,model,details){
  const {context:variant,modes,dynamic,reference}=config;
  if(reference)return referenceTeam(variant,model,details);
  return '<p class="data-note">'+(dynamic?'Os níveis abaixo são do Pokémon inimigo, após a escala. Com mais de um destino elegível, o jogo não escolhe nenhum.':
    'Evoluções naturais da Pokédex. Este time não tem evolução automática confirmada.')+'</p>'+
    '<ol class="battle-evolution-slots">'+variant.team.map(slot=>{
      const key=slotKey(slot,model,details);
      const species=key??slot.species,steps=evolutionBranches(key,model,details);
      return '<li>'+spriteName(species,model)+(steps.length?'<ul>'+steps.map(edge=>'<li><strong>'+esc(name(edge.from,model))+' → '+esc(name(edge.target,model))+(edge.method==='Shedinja'?' · bônus':'')+'</strong><small>'+
        esc(methodLabel(edge,details))+(dynamic&&!slot.preview&&!slot.shadow?' · '+esc(changeLabel(edge,modes)):'')+'</small></li>').join('')+'</ul>':
        '<p class="data-note">'+(key&&details?.species?.[key]?'Nenhuma próxima evolução listada.':'Sem dados de evolução para esta forma.')+'</p>')+'</li>';
    }).join('')+'</ol>';
}
function renderPanel(root,config,model){
  const active=root.querySelector('[data-team-tab][aria-selected="true"]');
  if(!active||active.dataset.teamTab!=='nivel'&&active.dataset.teamTab!=='evolucoes')return;
  if(!config.details&&active.dataset.teamTab==='evolucoes')return;
  const out=root.querySelector('#'+active.getAttribute('aria-controls'));
  const input=root.closest('.battle-catalog-card')?.querySelector('[data-battle-player]');
  out.innerHTML=active.dataset.teamTab==='nivel'
    ?levelPanel(config,model,config.details,input?.value):evolutionsPanel(config,model,config.details);
}
export async function selectBattleTeamTab(button,model,loadDetails){
  const root=button.closest('[data-team-tabs]'),config=state.get(root?.dataset.teamTabs);
  if(!config)return;
  for(const tab of root.querySelectorAll('[data-team-tab]')){
    const active=tab===button;
    tab.setAttribute('aria-selected',String(active));
    tab.tabIndex=active?0:-1;
    root.querySelector('#'+tab.getAttribute('aria-controls')).hidden=!active;
  }
  if(button.dataset.teamTab==='base')return;
  const panel=root.querySelector('#'+button.getAttribute('aria-controls'));
  if(!config.details&&(button.dataset.teamTab==='evolucoes'||config.dynamic||config.reference)){
    panel.textContent='Carregando evoluções…';
    try{
      config.request??=requestDetails(loadDetails);
      config.details=await config.request;
    }catch{
      config.request=null;
      if(config.reference&&button.dataset.teamTab==='nivel')
        panel.innerHTML=referenceTeam(config.context,model,null)+'<p class="data-note" role="status">Não foi possível carregar as evoluções. Selecione a aba novamente para tentar.</p>';
      else panel.textContent='Não foi possível carregar as evoluções. Selecione a aba novamente para tentar.';
      return;
    }
  }
  if(root.isConnected)renderPanel(root,config,model);
}
export function refreshBattleTeamLevel(card,model){
  for(const root of card.querySelectorAll('[data-team-tabs]')){
    const config=state.get(root.dataset.teamTabs);
    if(config&&(!config.dynamic||config.details)&&root.querySelector('[data-team-tab="nivel"][aria-selected="true"]'))
      renderPanel(root,config,model);
  }
}

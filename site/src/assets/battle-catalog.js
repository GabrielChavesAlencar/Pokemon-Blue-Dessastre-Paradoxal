import {esc,normalize} from './utils.js';

const difficultyLabels={beginner:'Inicial',intermediate:'Intermediário',advanced:'Avançado',master:'Master'};
const roles={trainer:'Treinador comum',gym:'Líder de ginásio',elite:'Elite Four',champion:'Campeão',rival:'Rival',story:'Chefe da história','master-trainer':'Mestre de tipo'};
const originLabels={
  'decades-pbs':'PBS-base Decades · várias localizações ainda não publicadas',
  'blue-engine':'Exportação da engine Blue · Decades', 'blue-pbs':'PBS Blue · Decades',
  'kanto-pbs':'Catálogo PBS de Kanto · disponibilidade no jogo varia por área',
  'johto-pilot':'Piloto de Johto · New Bark–Violet', 'hoenn-pilot':'Catálogo PBS do piloto de Hoenn · não certifica gameplay'
};
const paths={trainer:'/treinadores',boss:'/chefes',league:'/liga'};
const titles={trainer:'Treinadores',boss:'Líderes e chefes',league:'Elite Four e campeões'};
const teamModes={first:'1º time',rematch:'2º time / revanche',configured:'Outros perfis'};
const known=(o,k)=>typeof k==='string'&&Object.hasOwn(o,k);
const dbCache=new WeakMap();
export async function loadBattleCatalog(fetcher=fetch){
  if(!dbCache.has(fetcher)){
    const request=(async()=>{
      const response=await fetcher('/data/battle-catalog.json');
      if(!response.ok)throw Error('battle-catalog-unavailable');
      const data=await response.json();
      if(data?.schema!==1||!Array.isArray(data.rows)||!Array.isArray(data.regions)||!Array.isArray(data.notices))
        throw Error('battle-catalog-invalid');
      return data;
    })();
    dbCache.set(fetcher,request);
    request.catch(()=>dbCache.delete(fetcher));
  }
  return dbCache.get(fetcher);
}
const lv=value=>/^[0-9]{1,3}$/.test(String(value??''))&&Number(value)>=1&&Number(value)<=100?Number(value):null;
const params=url=>url instanceof URLSearchParams?url:new URL(url?.href??url??'/', 'https://portal.invalid').searchParams;

export function readBattleFilters(url){
  const q=params(url);
  const min=lv(q.get('min')),max=lv(q.get('max'));
  const region=(q.get('region')||q.get('regiao')||'').trim().toUpperCase();
  return {q:(q.get('q')||'').slice(0,120),region,min:min&&max?Math.min(min,max):min,max:min&&max?Math.max(min,max):max,
    role:known(roles,q.get('role'))?q.get('role'):'',
    team:known(teamModes,q.get('team'))?q.get('team'):'',
    difficulty:known(difficultyLabels,q.get('difficulty'))?q.get('difficulty'):'',
    player:lv(q.get('player')),
    page:/^[0-9]{1,5}$/.test(q.get('page')??'')?Math.max(1,Number(q.get('page'))):1};
}
const matchesKind=(role,kind)=>kind==='league'?['elite','champion'].includes(role):
  kind==='boss'?['gym','master-trainer','story'].includes(role):true;
const unique=values=>[...new Set(values)];
export function projectLevel(variant,member,difficulty,player){
  if(difficulty&&player&&variant.levelPolicy==='campaign'){
    const percent=difficulty==='master'?90:70;
    return Math.max(1,Math.floor(player*percent/100));
  }
  return null;
}
const variantMatches=(v,f)=>{
  if(f.team&&v.kind!==f.team)return false;
  if(f.difficulty&&(v.levelPolicy!=='campaign'||v.difficulty&&!v.difficulty.includes(f.difficulty)))return false;
  if(!f.min&&!f.max)return true;
  return v.team.some(p=>{
    const effective=projectLevel(v,p,f.difficulty,f.player);
    if(f.difficulty&&f.player&&effective===null)return false;
    const level=effective??p.level;
    return (!f.min||level>=f.min)&&(!f.max||level<=f.max);
  });
};
export function filterBattleCatalog(data,f,kind='trainer'){
  const terms=normalize(f.q).split(/\s+/).filter(Boolean);
  return data.rows.filter(r=>matchesKind(r.role,kind)&&(!f.region||f.region===r.region)&&(!f.role||f.role===r.role))
    .flatMap(r=>{
      const base=r.name+' '+r.area+' '+r.region+' '+r.roleLabel;
      const variants=r.variants.filter(v=>variantMatches(v,f)&&terms.every(word=>normalize(base+' '+v.label+' '+v.team.map(p=>p.species).join(' ')).includes(word)));
      return variants.length?[{...r,variants,hasRematch:r.variants.some(v=>v.kind==='rematch')}]:[];
    });
}
function opts(list,value){
  return list.map(([id,label])=>'<option value="'+esc(id)+'"'+(value===id?' selected':'')+'>'+esc(label)+'</option>').join('');
}
const field=(name,label,list,value)=>'<label class="select-field"><span>'+esc(label)+'</span><select name="'+name+'">'+opts(list,value)+'</select></label>';
const numberField=(name,label,value)=>'<label class="select-field"><span>'+esc(label)+'</span><input name="'+name+'" type="number" step="1" min="1" max="100" inputmode="numeric" value="'+esc(value??'')+'"></label>';
function card(row,f,regionNames,model){
  const label=row.roleLabel||roles[row.role];
  const title=row.href?'<a href="'+esc(row.href)+'">'+esc(row.name)+'</a>':esc(row.name);
  const terms=[regionNames.get(row.region)??row.region,label,row.area].filter(Boolean);
  const teams=row.variants.map((v,index)=>{
    const distinct=unique(v.team.map(p=>projectLevel(v,p,f.difficulty,f.player)??p.level));
    const range=Math.min(...distinct)===Math.max(...distinct)?String(distinct[0]):Math.min(...distinct)+'–'+Math.max(...distinct);
    const mode=v.difficulty?.map(id=>difficultyLabels[id]).filter(Boolean)?.join(' / ');
    const effective=projectLevel(v,v.team[0],f.difficulty,f.player);
    return '<details class="battle-team"'+(index===0?' open':'')+'><summary>'+esc(v.label)+
      '<span>'+esc(effective!==null?'Nível calculado '+range:'Nível-base '+range)+(v.sourceGame?' · '+esc(v.sourceGame):'')+'</span></summary>'+
      (mode?'<p class="data-note">'+esc(mode)+'</p>':'')+
      '<ul>'+v.team.map(p=>{
        const species=model?.byId?.get(p.species);
        const predicted=projectLevel(v,p,f.difficulty,f.player);
        return '<li><span>'+esc(species?.name??p.species)+(p.form?' · forma '+esc(p.form):'')+'</span>'+
          '<small>'+(predicted===null?'Base '+esc(p.level):'Nv. '+esc(predicted))+'</small></li>';
      }).join('')+'</ul></details>';
  }).join('');
  const rematch=['gym','elite'].includes(row.role)&&!row.hasRematch?'<p class="data-note">2º time de revanche: não confirmado nesta fonte.</p>':'';
  return '<article class="panel battle-catalog-card"><h2>'+title+'</h2><p>'+esc(terms.join(' · '))+'</p>'+
    '<p class="data-note">'+esc(originLabels[row.origin]??row.origin)+'</p>'+teams+rematch+'</article>';
}
const perPage=24;
function pageUrl(path,f,page){
  const query=new URLSearchParams();
  for(const key of ['q','region','role','difficulty','team','min','max','player'])if(f[key])query.set(key,f[key]);
  if(page>1)query.set('page',page);
  return path+(query.size?'?'+query:'');
}
export function battleCatalogPage(data,{url,kind='trainer',model}={}){
  if(!known(paths,kind))kind='trainer';
  const f=readBattleFilters(url),action=paths[kind];
  const fRoles=Object.entries(roles).filter(([role])=>matchesKind(role,kind));
  const regionNames=new Map(data.regions.map(x=>[x.id,x.name]));
  const byRegion=[...data.regions,...data.notices];
  const rows=filterBattleCatalog(data,f,kind);
  const pages=Math.max(1,Math.ceil(rows.length/perPage)),page=Math.min(f.page,pages);
  const noticeRows=data.notices.filter(n=>!f.region||f.region===n.id);
  const modeNote=f.difficulty&&f.player?'Nível calculado para seu maior Pokémon não-ovo: 70% nos modos Inicial, Intermediário e Avançado; 90% no Master. O jogo pode ajustar espécies, golpes e reforços conforme a batalha.':'O filtro de nível usa os níveis-base do PBS. Escolha a dificuldade e informe o maior nível da sua equipe para calcular o nível de campanha.';
  const filter='<form class="battle-filters" data-battle-filters method="get" action="'+action+'">'+
    '<label class="select-field"><span>Buscar treinador, local ou Pokémon</span><input name="q" type="search" value="'+esc(f.q)+'" maxlength="120"></label>'+
    field('region','Região',[['','Todas'],...byRegion.map(r=>[r.id,r.name])],f.region)+
    field('role','Categoria',[['','Todas'],...fRoles],f.role)+
    field('difficulty','Dificuldade',[['','Todas · nível-base'],...Object.entries(difficultyLabels)],f.difficulty)+
    field('team','Time',[['','Todos os times'],...Object.entries(teamModes)],f.team)+
    numberField('player','Maior nível da sua equipe',f.player)+numberField('min','Nível adversário mínimo',f.min)+
    numberField('max','Nível adversário máximo',f.max)+'<div class="battle-filter-actions"><button class="button button-primary" type="submit">Aplicar filtros</button>'+
    '<a class="text-link" href="'+action+'">Limpar</a></div></form>';
  const pagination=pages>1?'<nav aria-label="Páginas de treinadores" class="battle-pagination">'+
    (page>1?'<a class="button" href="'+esc(pageUrl(action,f,page-1))+'">← Anterior</a>':'')+
    '<span>Página '+page+' de '+pages+'</span>'+(page<pages?'<a class="button" href="'+esc(pageUrl(action,f,page+1))+'">Próxima →</a>':'')+'</nav>':'';
  const pending=noticeRows.length?'<aside class="section battle-catalog-notices"><h2>Outras regiões · equipes pendentes de catálogo</h2><ul>'+
    noticeRows.map(n=>'<li><a href="'+esc(n.href)+'">'+esc(n.name)+'</a> · '+esc(n.reason)+'</li>').join('')+'</ul></aside>':'';
  return '<div class="container story-container battle-catalog"><div class="section"><span class="eyebrow">Guia de batalhas</span><h1>'+titles[kind]+'</h1>'+
    '<p>Equipes documentadas no projeto. Um perfil Master ou uma opção de inicial não é um segundo time de revanche.</p>'+
    filter+'<p class="data-note">'+esc(modeNote)+'</p><p aria-live="polite">'+rows.length+' '+(rows.length===1?'adversário encontrado':'adversários encontrados')+'.</p></div>'+
    (rows.length?'<div class="battle-catalog-grid">'+rows.slice((page-1)*perPage,page*perPage).map(r=>card(r,f,regionNames,model)).join('')+'</div>':'<p class="data-note">Nenhuma equipe confirmada com esses filtros.</p>')+
    pagination+pending+'</div>';
}

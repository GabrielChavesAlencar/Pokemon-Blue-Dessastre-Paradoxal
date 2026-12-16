import {esc,icon} from './utils.js';
import {originalPokemon,originalSpecies} from './original-encounters.js';

const scopes={catalog:'Catálogo da fonte',pilot:'Dados do piloto',source:'Prévia em código',review:'Em revisão',scenario:'Somente cenário',planned:'Planejado'};
export function regionalPokemonLocations(atlas,model,base,form=0){
  const matches=id=>{
    if(typeof id!=='string')return false;
    const key=id.toUpperCase(), entry=model.byId.get(key);
    return entry ? entry.id===base && (entry.encounterForm??0)===form : form===0 && key===base;
  };
  const rows=[];
  for(const [region,group] of Object.entries(atlas?.regions??{})){
    if(!/^[a-z-]+$/.test(region)||!Array.isArray(group?.areas))continue;
    for(const a of group.areas){
      const methods=(a.methods??[]).flatMap(({label,slots})=>{
        const hit=slots.filter(s=>matches(s[0]));
        if(!hit.length)return [];
        const levels=hit.filter(s=>Number.isInteger(s[1])&&Number.isInteger(s[2]));
        return [{label,min:levels.length?Math.min(...levels.map(s=>s[1])):null,max:levels.length?Math.max(...levels.map(s=>s[2])):null}];
      });
      const reference=(a.references??[]).some(matches),gift=(a.gifts??[]).some(matches);
      const event=(a.events??[]).find(e=>matches(e?.species));
      const original=originalSpecies(a).some(p=>{
        const hit=originalPokemon(model,p);
        return hit?.id===base&&hit.form===form;
      });
      if(!methods.length&&!reference&&!gift&&!event&&!original)continue;
      rows.push({region,regionName:group.name,area:a.name,scope:scopes[a.status]??'Referência',
        href:'/localizacoes?'+new URLSearchParams({regiao:region,area:a.id}).toString(),
        methods,reference,gift,original,event:event?.label??null});
    }
  }
  return rows;
}

export function regionalPokemonPanel(atlas,model,base,form=0,unavailable=false){
  if(unavailable)return '<p class="panel-note">Não foi possível carregar as localizações regionais nesta visita.</p>';
  const rows=regionalPokemonLocations(atlas,model,base,form);
  if(!rows.length)return '';
  const groups=new Map();
  for(const row of rows){
    if(!groups.has(row.region))groups.set(row.region,[]);
    groups.get(row.region).push(row);
  }
  const range=m=>m.min===null?'':m.min===m.max?' · Nv. '+m.min:' · Nv. '+m.min+'–'+m.max;
  return '<div class="where-regional"><h3>Outras regiões</h3>'+
    '<p class="panel-note">Dados regionais de fonte, piloto ou prévia. Não confirmam captura na versão instalada.</p>'+
    [...groups.values()].map(group=>'<details class="panel"><summary>'+esc(group[0].regionName)+
      ' · '+group.length+' '+(group.length===1?'local':'locais')+'</summary><ul>'+
      group.map(row=>{
        const lines=row.methods.map(m=>m.label+range(m));
        if(row.gift)lines.push('Presente planejado · não é encontro selvagem');
        if(row.original)lines.push('No jogo original · não confirmado no Blue');
        if(row.reference)lines.push('Referência de espécie · não confirmada no Blue');
        if(row.event)lines.push('Evento · '+row.event);
        return '<li><a class="text-link" href="'+esc(row.href)+'">'+esc(row.area)+' '+icon('arrow')+
          '</a><br><small>'+esc(row.scope+' · '+lines.join(' / '))+'</small></li>';
      }).join('')+'</ul></details>').join('')+'</div>';
}

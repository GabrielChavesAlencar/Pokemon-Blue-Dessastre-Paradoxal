import {normalize} from './utils.js';

const byDex = new WeakMap();
const labelKey = str => normalize(str).replace(/[^a-z0-9 ]/g,' ')
  .split(/\s+/).filter(x=>x && !['form','forme','style'].includes(x)).sort().join(' ');

// Original data is deliberately independent of the Blue PBS identifiers.
// Do not link a regional/alternate form to the ordinary species as a fallback.
export function originalPokemon(model,{number,name,variant=false}) {
  let index=byDex.get(model);
  if(!index){
    index=new Map();
    for(const p of model.catalog?.species??model.byId.values())
      if(p.number&&!p.encounterForm&&!p.base&&!index.has(p.number))index.set(p.number,p);
    byDex.set(model,index);
  }
  const base=index.get(number);
  if(!base)return null;
  if(!variant)return {id:base.id,form:0,pokemon:base};
  const key=labelKey(name);
  for(const [id,entry] of Object.entries(model.catalog?.encounterForms??{})){
    if(entry.base!==base.id||labelKey(base.name+' '+entry.name)!==key)continue;
    return {id:base.id,form:entry.form,pokemon:model.byId.get(id)??base};
  }
  return null;
}

export const originalSpecies = area => [...new Map(
  (area.originalEncounters?.groups??[]).flatMap(group=>group.species).map(p=>[p.number+'-'+p.name,p])
).values()];

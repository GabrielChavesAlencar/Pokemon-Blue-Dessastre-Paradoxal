import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {legendaryRounds,legendaryRound,homeLegendaryShowcase} from '../src/assets/home-legendaries.js';

const catalog=JSON.parse(readFileSync(new URL('../public/data/catalog.json',import.meta.url),'utf8'));
test('restricted showcase spans Kanto to Paldea, uses species once, and excludes myths and regular legendaries',()=>{
  const expected=[150,249,250,382,383,384,483,484,487,643,644,646,716,717,718,789,790,791,792,800,888,889,890,898,1007,1008,1024];
  const all=legendaryRounds.flatMap(r=>r.species);
  assert.deepEqual(all.map(([number])=>number).sort((a,b)=>a-b),expected);
  assert.deepEqual([...new Set(legendaryRounds.map(r=>r.region))],['Kanto','Johto','Hoenn','Sinnoh','Unova','Kalos','Alola','Galar','Paldea']);
  for(const [number,id,name] of all){
    assert.ok(catalog.species.some(p=>p.id===id&&p.number===number&&p.name===name&&p.flags.includes('Legendary')),id);
  }
  assert.ok(legendaryRounds.every(r=>r.species.length>=1&&r.species.length<=2));
});

test('rounds place Mewtwo solo, Ho-Oh and Lugia together, then Kyogre and Groudon followed by Rayquaza solo',()=>{
  for (const [index,names] of [[0,['Mewtwo']],[1,['Ho-Oh','Lugia']],[2,['Kyogre','Groudon']],[3,['Rayquaza']]]){
    assert.deepEqual(legendaryRounds[index].species.map(p=>p[2]),names);
    for (const name of names)assert.ok(legendaryRound(index).includes(name));
  }
});

test('the showcase renders images only, with accessible Pokédex links and no carousel controls',()=>{
  const html=homeLegendaryShowcase();
  assert.match(html,/<img .*official-artwork\/150\.png/);
  assert.match(html,/aria-label="Ver Mewtwo na Pokédex"/);
  assert.doesNotMatch(html,/<(?:button|header|p|strong|b|span)\b|data-legend-count|data-legend-status/);
  assert.equal(html.replace(/<[^>]+>/g,'').trim(),'');
});

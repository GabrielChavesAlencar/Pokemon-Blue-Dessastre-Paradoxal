import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {home} from '../src/assets/views.js';
import {homeRegions} from '../src/assets/home-regions.js';
import {regionalLocationIds} from '../src/assets/regional-locations.js';

const catalog=JSON.parse(readFileSync(new URL('../public/data/catalog.json',import.meta.url),'utf8'));
const html=home({guides:[],updates:[]});

test('the homepage shows precisely the nine official regions before the separate fangame section',()=>{
  assert.deepEqual([...html.matchAll(/data-home-region="([^"]+)"/g)].map(match=>match[1]),
    ['kanto','johto','hoenn','sinnoh','unova','kalos','alola','galar','paldea']);
  assert.match(html,/<h1[^>]*>Nove regiões\./);
  assert.match(html,/href="#nove-regioes"/);
  assert.match(html,/id="nove-regioes"/);
  assert.ok(html.indexOf('data-home-region="paldea"')<html.indexOf('id="home-original-title"'));
  assert.match(html,/disponibilidade no jogo varia/);
  assert.doesNotMatch(html,/Miraidon|hero-specimen|spotlight-grid/);
  assert.equal([...html.matchAll(/class="home-region-emblem"/g)].length,9);
  assert.match(html, /<section class="quick-links" aria-label="Explore o portal"/);
  assert.match(html, /<section class="section home-guides">/);
});

test('regional links use existing atlas or generation routes without treating all regions as playable',()=>{
  for (const [index,region] of homeRegions.entries()){
    assert.equal(region.atlas===true,regionalLocationIds.includes(region.id));
    assert.ok(catalog.generations.some(g=>g.id===String(index+1)));
    assert.ok(html.includes('href="'+(region.atlas?'/localizacoes?regiao='+region.id:'/pokedex?geracao='+(index+1))+'"'));
  }
  for (const route of ['/apresentacao','/downloads','/status-implementacao','/pokedex?geracao=dessastre-paradoxal']){
    assert.ok(html.includes('href="'+route+'"'),route);
  }
});

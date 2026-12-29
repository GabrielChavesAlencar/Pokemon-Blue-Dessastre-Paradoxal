import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {test} from 'node:test';
import {validateCampaignEvidence} from '../scripts/battle-catalog.mjs';
import {campaignEvidencePanel} from '../src/assets/campaign-evidence.js';
const data=JSON.parse(await readFile(new URL('../public/data/campaign-evidence.json',import.meta.url)));
test('candidate teams are documented without promoting them to the native roster',()=>{
  assert.equal(validateCampaignEvidence(data),data);
  const catalog={rows:[],campaignEvidence:data};
  const gyms=campaignEvidencePanel(catalog,'PALDEA','boss');
  assert.match(gyms,/Kofu/);assert.match(gyms,/Crabominable/);assert.match(gyms,/sem time de revanche confirmado/);
  assert.match(gyms,/não entram na contagem/);
  assert.match(campaignEvidencePanel(catalog,'PALDEA','league'),/Rika[\s\S]+Hassel[\s\S]+Roadmap/);
  assert.match(campaignEvidencePanel(catalog,'PALDEA','map'),/8018/);
  assert.match(campaignEvidencePanel(catalog,'KANTO','map'),/653, 654, 655/);
  assert.match(campaignEvidencePanel(catalog,'KALOS','trainer'),/Austin/);
  assert.equal(catalog.rows.length,0);
});
test('real rematches are scoped by region and role, not counted from QA',()=>{
  const catalog={campaignEvidence:data,rows:[{region:'KANTO',role:'gym',variants:[{kind:'rematch'}]},{region:'JOHTO',role:'gym',variants:[{kind:'rematch'}]}]};
  assert.match(campaignEvidencePanel(catalog,'KANTO','boss'),/1 time de revanche documentado/);
  assert.doesNotMatch(campaignEvidencePanel(catalog,'KANTO','league'),/1 time de revanche/);
});
test('refuses unknown status, unsafe path and invalid levels',()=>{
  for(const mutate of [x=>x.teams[0].status='live',x=>x.teams[0].source.path='qa/../anything',x=>x.teams[0].team[0].level=0]){
    const x=structuredClone(data);mutate(x);assert.throws(()=>validateCampaignEvidence(x),/campaign-evidence-invalid/);
  }
});

test('Galar published source rosters remain distinct from native release teams',()=>{
  const catalog={rows:[],campaignEvidence:data};
  const gyms=campaignEvidencePanel(catalog,'GALAR','boss');
  for(const boss of ['Milo','Nessa','Kabu','Bea','Allister','Opal','Gordie','Melony','Piers','Raihan'])assert.match(gyms,new RegExp(boss));
  assert.match(campaignEvidencePanel(catalog,'GALAR','trainer'),/Marvin/);
  assert.match(gyms,/Nv. de referência/);
  assert.match(gyms,/não entram na contagem/);
  assert.equal(catalog.rows.length,0);
});

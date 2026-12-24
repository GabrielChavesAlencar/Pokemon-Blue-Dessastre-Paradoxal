import test from 'node:test';
import assert from 'node:assert/strict';
import {androidUpdateGuide,downloadsPage} from '../src/assets/downloads.js';

test('MapID explica a instalação e a preservação das partidas no Android',()=>{
  const guide=androidUpdateGuide();
  const rendered=downloadsPage();
  assert.ok(rendered.includes(guide));
  assert.equal((rendered.match(/id="android-updates"/g)||[]).length,1);
  assert.equal((guide.match(/<li>/g)||[]).length,5);
  assert.equal((guide.match(/<[/]li>/g)||[]).length,5);
  for(const term of ['UserData','File A–H','Auto 1–3','backup','JoiPlay','RPG Maker Plugin','Game.exe','Google Drive','Download/BlueMapID-','/guias/android-saves-e-menus'])assert.ok(guide.includes(term),term);
  assert.doesNotMatch(guide,/Termux|ATUALIZAR-ANDROID|Pokemon-Blue-Android/);
});

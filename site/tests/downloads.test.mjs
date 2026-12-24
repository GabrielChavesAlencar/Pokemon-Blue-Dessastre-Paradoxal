import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {gameDownload,hubDownload,androidDownload,joiplayDownload,downloadStrip,downloadsPage} from '../src/assets/downloads.js';
test('Windows oferece o MapID portátil do Drive e mantém o Hub separado',()=>{
  assert.equal(gameDownload,'https://drive.google.com/file/d/15AUwo8en32cev2-k38KxeyZ79bj7_dYd/view?usp=sharing');
  assert.ok(hubDownload.endsWith('/releases/latest/download/Blue-Battle-Hub.exe'));
  for(const html of [downloadStrip(),downloadsPage()]){
    assert.equal(html.split('href="'+gameDownload+'"').length,2);
    assert.ok(html.includes('href="'+hubDownload+'"'));
    assert.doesNotMatch(html,/Blue-Story[.]exe|História · EXE|Baixar História · [.]exe/);
  }
  assert.match(downloadStrip(),/Windows · ZIP/);
  const html=downloadsPage();
  assert.doesNotMatch(html,/\.bat|RUN\.bat|archive\/refs\/heads/);
  assert.ok(html.includes(androidDownload));
  assert.match(html,/Novo Jogo/);assert.match(html,/Kanto/);
  assert.match(html,/Baixar MapID · Windows \(\.zip\)/);
  assert.match(html,/Pokemon Blue - MapID Windows Portatil[.]zip/);
  assert.match(html,/sem instalador/);
  assert.match(html,/Extrair Tudo/);
  assert.match(html,/Abra Game[.]exe/);
  assert.match(html,/UserData/);
  assert.match(html,/id="hub-windows"/);
  assert.match(html,/href="#hub-windows"/);
  assert.match(html,/MapID para Android/);
  assert.equal(joiplayDownload,'https://www.joiplay.net/');
  assert.ok(html.includes(`href="${joiplayDownload}"`));
  assert.ok(html.includes('Baixar JoiPlay · site oficial'));
  assert.ok(html.includes('android-download-actions'));
  assert.equal(androidDownload,'https://drive.google.com/file/d/1rgW5hDdq0R3LzlHv26kHaiOACM65nMLL/view?usp=sharing');
  assert.equal(html.split('href="'+androidDownload+'"').length,2);
  assert.match(html,/BlueMapID-Android[.]zip/);
  assert.doesNotMatch(html,/data-android-(release|pilots|multiregion)|Blue-Android-|Termux/);
  assert.match(html,/data-windows-pilots/);
  assert.doesNotMatch(html,/href="[^"]*Blue-Android-(Kanto|Johto)-Piloto[.]zip"/);

  assert.ok(html.includes('RPG Maker Plugin'));
  assert.equal((html.match(/<ol(?:\s[^>]*)?>/g)||[]).length,2);
  assert.ok(html.includes('130 times prontos'));
  assert.match(html,/Configurações → Teclas → Editar/);
  assert.match(html,/Enter ou C para confirmar e Esc ou X para voltar/);
});
test('downloads ficam acessíveis pela navegação e pela página inicial',()=>{
  const read=path=>readFileSync(new URL(path,import.meta.url),'utf8');
  assert.ok(read('../src/index.html').includes('href="/downloads"'));
  assert.ok(read('../src/assets/views.js').includes('${downloadStrip()}'));
  assert.ok(read('../src/assets/app.js').includes("route==='downloads'"));
});

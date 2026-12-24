import {icon} from './utils.js';
const release='https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/releases/latest/download/';
export const gameDownload='https://drive.google.com/file/d/15AUwo8en32cev2-k38KxeyZ79bj7_dYd/view?usp=sharing';
export const hubDownload=release+'Blue-Battle-Hub.exe';
export const androidDownload='https://drive.google.com/file/d/1rgW5hDdq0R3LzlHv26kHaiOACM65nMLL/view?usp=sharing';
export const joiplayDownload='https://www.joiplay.net/';
const downloadButton=(href,label,secondary=false)=>`<a class="button ${secondary?'button-secondary':'button-primary'}" href="${href}" target="_blank" rel="noopener noreferrer">${icon('download')} ${label}</a>`;
export function androidUpdateGuide(){
  return `<section class="android-update-guide" id="android-updates" aria-labelledby="android-update-title">
    <span class="eyebrow">INSTALAÇÃO E ATUALIZAÇÃO</span>
    <h3 id="android-update-title">Como abrir o MapID no JoiPlay</h3>
    <ol class="android-update-steps">
      <li><strong>Guarde a sua partida.</strong> Se já joga no Android, feche o jogo e copie a pasta <code>UserData</code> para outro local. Preserve os arquivos File A–H, Auto 1–3 e os backups existentes. <a href="/guias/android-saves-e-menus">Veja o guia de saves e menus.</a></li>
      <li><strong>Prepare o JoiPlay.</strong> Instale o aplicativo e o RPG Maker Plugin. Baixe o ZIP completo pelo Google Drive e aguarde o fim da transferência.</li>
      <li><strong>Extraia o ZIP no armazenamento interno.</strong> A versão testada usa a pasta <code>Download/BlueMapID-Paldea-OFFLINE-QA-westroad00a1</code>. Mantenha o nome original e confira se <code>Game.exe</code> e <code>Data</code> estão juntos, sem uma segunda pasta com o mesmo nome. Se o destino já existir, guarde uma cópia completa antes de substituí-lo. Evite misturar versões.</li>
      <li><strong>Adicione o jogo.</strong> No JoiPlay, toque em +, escolha Add Game e selecione o <code>Game.exe</code> da pasta extraída. A primeira abertura pode demorar. Confira o menu e os controles.</li>
      <li><strong>Confira os arquivos de jogo.</strong> O perfil do MapID oferece oito espaços manuais e três automáticos. Ao migrar, mantenha o backup separado até confirmar que sua partida abre normalmente. A compatibilidade de saves de outras edições ainda precisa ser verificada.</li>
    </ol>
  </section>`;
}

export function downloadStrip(){return `<section class="download-strip" aria-label="Baixar e jogar"><div><span class="eyebrow">PRONTO PARA JOGAR?</span><strong>Sua jornada começa aqui.</strong></div><div class="download-strip-actions">${downloadButton(gameDownload,'Windows · ZIP')}${downloadButton(hubDownload,'Hub · EXE',true)}<a class="text-link" href="/downloads">Windows e Android ${icon('arrow')}</a></div></section>`;}
export function downloadsPage(){return `<div class="container downloads-container">
<header class="page-heading"><div>
  <span class="eyebrow">POKÉMON BLUE · WINDOWS E ANDROID</span>
  <h1>Escolha como<br><em>quer jogar.</em></h1>
  <p>No Windows, baixe o MapID portátil ou o Hub de Batalha. O MapID para Android usa JoiPlay e RPG Maker Plugin. <a class="text-link" href="#android">Ir para o download Android</a>.</p>
</div></header>
<div class="download-cards">
  <section class="download-card">
    <span class="download-card-icon">${icon('compass')}</span>
    <span class="eyebrow">WINDOWS 64 BITS · PORTÁTIL</span>
    <h2>MapID · Modo História</h2>
    <p>Explore a campanha e escolha sua região em Novo Jogo. A versão portátil inclui as atualizações de Paldea e as melhorias de Kanto. Basta extrair o ZIP e abrir <strong>Game.exe</strong>.</p>
    ${downloadButton(gameDownload,'Baixar MapID · Windows (.zip)')}
    <a class="text-link" href="#windows">Como começar ${icon('arrow')}</a>
  </section>
  <section class="download-card">
    <span class="download-card-icon">${icon('shield')}</span>
    <span class="eyebrow">DIRETO PARA A ARENA</span>
    <h2>Hub de Batalha</h2>
    <p>Monte seu time, importe PokéPastes ou escolha entre 130 times prontos por jogo e regulamento. Jogue contra a IA ou use o multiplayer.</p>
    ${downloadButton(hubDownload,'Baixar Hub · .exe',true)}
    <a class="text-link" href="#hub-windows">Como começar ${icon('arrow')}</a>
  </section>
</div>
<section id="windows" class="download-requirements">
  <h2>Como jogar o MapID no Windows</h2>
  <p><strong>Pokemon Blue - MapID Windows Portatil.zip</strong> · Google Drive · Windows 10 ou 11 de 64 bits. O jogo roda direto da pasta, sem instalador.</p>
  <ol>
    <li><strong>Baixe o ZIP completo.</strong> No Google Drive, escolha Baixar e aguarde o fim da transferência.</li>
    <li><strong>Extraia a pasta inteira.</strong> Clique com o botão direito no ZIP e escolha Extrair Tudo. Mantenha os arquivos e as subpastas juntos.</li>
    <li><strong>Abra Game.exe</strong> na pasta extraída. Aguarde a tela inicial e selecione Novo Jogo (New Game) para escolher a região.</li>
  </ol>
  <p><strong>Controles.</strong> Use as setas para andar, Enter ou C para confirmar e Esc ou X para voltar. Para mudar os comandos, abra <strong>Configurações → Teclas → Editar</strong>.</p>
  <p><strong>Partidas.</strong> Os saves ficam em <code>UserData</code>. Antes de trocar de versão, feche o jogo e faça uma cópia dessa subpasta. Para mudar de computador, copie a pasta inteira do MapID.</p>
  <section class="android-pilot-section" id="hub-windows">
    <h3>Hub de Batalha no Windows</h3>
    <p>O Hub tem um download separado. Abra <strong>Blue-Battle-Hub.exe</strong> e mantenha a internet conectada durante a preparação inicial.</p>
  </section>
  <section class="android-pilot-section" id="pilotos-windows"><h3>Baixar pilotos · Windows</h3><p>Kanto tem ZIP independente. Para Johto e Hoenn, baixe o guia e as ferramentas de montagem local enquanto os pacotes completos não são publicados.</p><div class="android-pilot-grid" data-windows-pilots aria-live="polite"><p>Consultando os pacotes regionais…</p></div></section></section>
<section id="android" class="download-card android-download">
  <span class="eyebrow">ANDROID · MAPID · EM TESTE</span>
  <h2>Pokémon Blue no JoiPlay</h2>
  <p>O MapID para Android reúne as mudanças de Paldea da versão Porto Medali. <a class="text-link" href="/paldea">Confira o progresso e os testes de Paldea.</a></p>
  <div class="android-download-actions">
    ${downloadButton(androidDownload,'Baixar MapID · Android (.zip)')}
    ${downloadButton(joiplayDownload,'Baixar JoiPlay · site oficial',true)}
  </div>
  <p><strong>BlueMapID-Android.zip</strong> · 2,01 GB · Google Drive. Reserve espaço para o arquivo e também para a pasta extraída.</p>
  ${androidUpdateGuide()}
</section><aside class="download-help"><h2>As mesmas músicas para todos</h2><p>As listas do projeto acompanham a instalação: 12 músicas de treinador, 8 de encontros selvagens e 9 de líderes. Cada batalha sorteia uma faixa da sua categoria.</p><a class="text-link" href="https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/main/docs/INSTALACAO.md" target="_blank" rel="noopener noreferrer">Manual completo ${icon('arrow')}</a></aside></div>`;}

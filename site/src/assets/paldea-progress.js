import {androidDownload} from './downloads.js';
import {icon} from './utils.js';
import {regionalImplementationNote} from './implementation-status.js';

const notes='https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/main/docs/PALDEA_MAPID_ANDROID_20261224.md';
const download=()=>`<a class="button button-primary" href="${androidDownload}" target="_blank" rel="noopener noreferrer">${icon('download')} Baixar MapID para Android</a>`;
const stats=`<dl class="paldea-stats">
  <div><dt>mapas percorridos em testes</dt><dd>55+</dd></div>
  <div><dt>zonas de encontros</dt><dd>32</dd></div>
  <div><dt>pontos de coleta na V15</dt><dd>188</dd></div>
</dl>`;

export function paldeaSpotlight(){
  return `<section class="paldea-banner" aria-labelledby="paldea-highlight">
    <div><span class="eyebrow">MAPID · DESENVOLVIMENTO · 02 DE JANEIRO</span>
    <h2 id="paldea-highlight">Paldea: campanha base e coletas em desenvolvimento</h2>
    <p>273 treinadores instalados, 2.271 pontos de coleta programados e correções de Artazon e Fly. Acompanhe o trabalho no Windows e Android.</p>
    <div class="paldea-actions"><a class="button button-primary" href="/paldea">Ver o progresso de Paldea ${icon('arrow')}</a>
    <a class="text-link" href="/downloads#android">Como instalar ${icon('download')}</a></div></div>
    ${stats}
  </section>`;
}

export function paldeaProgressPage(status){
  return `<div class="container paldea-page">
  <header class="paldea-banner">
    <div><span class="eyebrow">DESENVOLVIMENTO · MAPID · <time datetime="2027-01-02">02/01/2027</time></span>
    <h1>Paldea no MapID</h1>
    <p>A versão de desenvolvimento do MapID reúne a campanha base, 273 treinadores e 2.271 coletas programadas. As estatísticas abaixo da V15 são históricas, não o estado atual. O lote mais recente foi aplicado no Windows e Android; não é uma nova versão pública para download.</p>
    <div class="paldea-actions">${download()}<a class="text-link" href="/downloads#android">Instalação e saves ${icon('arrow')}</a></div></div>
    ${stats}
  </header>
  ${regionalImplementationNote(status,"paldea")}
  <section class="paldea-field" aria-labelledby="paldea-changes">
    <h2 id="paldea-changes">O que mudou na região</h2>
    <div class="paldea-grid">
      <article><span class="eyebrow">01 / EXPLORAÇÃO</span><h3>Ruas, pontes e interiores</h3>
        <p>A revisão de 12 mapas abriu 977 espaços de passagem. Na casa do mapa 8027, a equipe corrigiu a passagem em 64 posições do quarto e 230 do térreo. Na ponte da Província Norte, Área 3, a equipe liberou 15 dos 21 espaços revisados.</p>
        <p>Os testes no Android registraram passos em pelo menos 55 mapas. Ainda falta validar as conexões entre eles ao longo da campanha.</p></article>
      <article><span class="eyebrow">02 / SERVIÇOS</span><h3>Centros Pokémon</h3>
        <p>O conjunto de 13 Centros inclui o trabalho de cura e registro em Glaseado. Em Porto Marinada, a enfermeira mudou de lugar para permitir a conversa de frente, mantendo a placa do Centro.</p>
        <p>Em Porto, a verificação de terreno passou em 90 de 90 pontos da amostra. O limite do cais sul e um trecho urbano ainda precisam de revisão.</p></article>
      <article><span class="eyebrow">03 / ENCONTROS</span><h3>Da neve à Área Zero</h3>
        <p>Os primeiros testes em Glaseado e na Área 3 do Norte cresceram para 32 zonas, incluindo áreas urbanas. A revisão também contemplou 12 espaços de Surf.</p>
        <p>A expansão de grama acrescentou 179 espaços na Área Zero e 252 em Dalizapa. Dos 431 novos espaços, 348 têm conexão confirmada pela análise do mapa. Falta verificar o acesso aos outros 83.</p></article>
      <article><span class="eyebrow">04 / BATALHAS</span><h3>Treinadores e ginásios</h3>
        <p>O balanceamento abrangeu 273 treinadores e cinco guardas. A revisão de ginásios reuniu dez assistentes. O trabalho visual incluiu 184 arquivos de cenários de batalha.</p>
        <p>No POCO, as vitórias contra Jordi e Stefan renderam ₽ 1.350 cada. São duas batalhas verificadas no aparelho, dentro de um conjunto maior em teste.</p></article>
    </div>
  </section>
  <section class="paldea-field" aria-labelledby="paldea-stories">
    <h2 id="paldea-stories">Os caminhos da campanha</h2>
    <div class="paldea-grid">
      <article><span class="eyebrow">VITÓRIA</span><h3>Ginásios e Liga</h3>
        <p>Os scripts cobrem os oito ginásios, de Katy a Grusha. Em Medali, o desafio envolve descobrir o prato secreto. Em Glaseado, o percurso passa por pontos de controle na neve.</p>
        <p>Os registros da Liga mostram vitórias contra Rika, Poppy, Larry, Hassel, Geeta e Nemona ao longo de várias sessões de teste.</p></article>
      <article><span class="eyebrow">TEAM STAR</span><h3>Cinco bases e a batalha final</h3>
        <p>O jogo registrou a entrega de uma TM em cada base. Segin concedeu Foul Play, Schedar concedeu Flame Charge, Navi concedeu Gunk Shot, Ruchbah concedeu Dazzling Gleam e Caph concedeu Close Combat.</p>
        <p>A recompensa final foi Draco Meteor. Essas seis TMs vêm da história e ficam fora da contagem dos itens de campo.</p></article>
      <article><span class="eyebrow">LENDAS</span><h3>Arven, os Titãs e a Área Zero</h3>
        <p>O código inclui encontros com os Titãs, a progressão com Arven e a liberação de movimentos de exploração, como correr após o desafio de Klawf e planar após o Titã do Deserto de Asado.</p>
        <p>Na Área Zero, a implementação inclui a aproximação e as batalhas nas estações de pesquisa. A sequência completa ainda precisa de validação em uma partida contínua.</p></article>
      <article><span class="eyebrow">EXPANSÕES</span><h3>Kitakami e Academia Blueberry</h3>
        <p>Kitakami tem módulos para a chegada, as placas e o festival. A Academia Blueberry tem código para a admissão, a área costeira e a Liga. Há também código para as profundezas da Área Zero. As expansões são referências de desenvolvimento histórico e não fazem parte do lote base atual.</p>
        <p>O atlas reúne 164 entradas de arte e 35 locais complementares. Esse inventário inclui as expansões e não mede quantos mapas já podem ser percorridos.</p></article>
    </div>
  </section>
  <section class="paldea-items" aria-labelledby="paldea-pickups">
    <div><span class="eyebrow">HISTÓRICO DE 24/12 · COLETAS V15 DA BASE</span>
    <h2 id="paldea-pickups">188 de 2.914 pontos</h2>
    <progress aria-labelledby="paldea-pickups" value="188" max="2914">6,45%</progress>
    <p>6,45% era a cobertura da tabela V15 em 24/12. A barra atual de programação aparece acima; não confundir com coletas observadas.</p>
    <a class="text-link" href="/localizacoes?regiao=paldea">Explorar o atlas de Paldea ${icon('map')}</a></div>
    <div><h3>243 unidades em 25 mapas</h3>
    <p>As primeiras coletas foram um Dire Hit e três Fresh Water. A tabela cresceu de 130 para 188 pontos únicos e inclui 25 pontos de TM, com 23 códigos diferentes. Dos 29 identificadores de consumíveis adaptados para Paldea, dez aparecem em 12 pontos.</p>
    <p>A documentação anterior registra 131 pontos. Dois também estão na V15. Ao contar cada ponto uma vez, há 317 referências distintas e 2.597 pontos fora desse conjunto.</p>
    <p>Os testes registraram a preservação de coletas anteriores. Em Porto, o jogo recuperou um item disponível e preservou outros dois eventos de coleta. Ainda falta conferir cada coleta, quantidade e repetição após salvar e reabrir a partida.</p></div>
  </section>
  <section class="paldea-field"><h2>Próximos testes</h2>
    <p>A equipe ainda precisa validar coletas, travessias e a campanha de ponta a ponta. As 600 posições retidas do Lote 6 aguardam comprovação; a correção de Artazon passou no motor. Os registros históricos desta página dizem respeito aos testes no Android; a barra atual distingue programação e observação de gameplay. Windows, Kitakami e Academia Blueberry têm validações próprias.</p>
    <div class="paldea-actions"><a class="text-link" href="/status-implementacao#status-paldea">Comparar regiões ${icon('arrow')}</a>
    <a class="text-link" href="${notes}">Consultar o relatório técnico ${icon('arrow')}</a></div>
  </section></div>`;
}

# Portal Pokémon Blue

Site público estático do projeto: Pokédex com formas, atributos, habilidades, evoluções e golpes; áreas de encontro; guias; histórico real de commits. Os dados vêm dos PBS locais exportados, sem executáveis, mapas binários, saves ou assets do fangame.

## Executar

Com Node.js 24 e Git, na pasta `site`:

```sh
npm run dev
```

Abra `http://127.0.0.1:4173`. O servidor serve `dist`; após editar arquivos, execute novamente `npm run build` e recarregue a página. `npm test` valida histórico, dados e regras de herança das formas. Não há dependências npm de produção.

## Vercel

Importe este mesmo repositório na Vercel. Escolha **Root Directory: `site`**, **Framework Preset: Other**, **Node.js: 24.x**, **Production Branch: main**. O `vercel.json` fornece `npm run build`, saída `dist` e rotas para os links da Pokédex. Nenhuma variável secreta é necessária.

Os deploys automáticos por Git estão desativados no `vercel.json`. Para publicar, valide o site e solicite uma implantação de produção apontando para a revisão aprovada; um push não é confirmação de publicação.

Veja [o procedimento completo e a rotina de atualizações](../docs/SITE_E_VERCEL.md).

A geração autoral **Dessastre Paradoxal** acrescenta 59 espécies e 12 Megas. O build extrai os sprites de `assets/fan-pokemon.tar.gz`, verificando seu SHA-256. O pacote contém somente os sprites autorais normalizados. [Cadastro, pendências e importação no jogo](../docs/GERACAO_DESSASTRE_PARADOXAL.md).

## Treinadores da campanha

As rotas `/treinadores`, `/chefes` e `/liga` reúnem os times documentados e têm filtros compartilháveis de região, categoria, dificuldade, intervalo de níveis e time. A busca usa os níveis-base do PBS por padrão. Para perfis com regra de campanha comprovada, escolha a dificuldade e informe o maior nível da equipe para ver a projeção de nível; o site não lê o seu save. As fichas anteriores continuam acessíveis, inclusive as prévias de reforço do Master e o guia de times de referência fora da campanha.

O build gera `dist/data/battle-catalog.json` pelo script `scripts/battle-catalog.mjs`. O segundo time só entra no catálogo com prova de revanche na fonte: um perfil Master ou uma variante por inicial não é uma revanche. Catálogos de piloto ficam identificados e regiões sem dados suficientes levam ao guia ou ao status, sem times e níveis fictícios.

`site/public/data/regular-trainers.json` é a referência estática extraída dos dados públicos do Decades. Ao executar `python scripts/export_story_teams.py` após editar os treinadores locais, o script sincroniza também os times comuns encontrados no PBS instalado, mantendo os registros originais quando não há correspondente. Os perfis que dependem de ajustes realizados dentro da engine não são tratados como uma exportação nativa confirmada.

## Status de implementação

A aba `/status-implementacao` usa `public/data/implementation-status.json`. Há visões separadas de Programação, Mapas jogáveis e Testes. Atualize a data, contagens e links de evidência ao fechar uma etapa. Conte em Programação as etapas integralmente escritas do recorte, mesmo se estiverem em ramo separado; deixe o código parcial e a integração em notas. Conte em Mapas as áreas acessíveis e utilizáveis no recorte documentado, não apenas listas, IDs reservados, terreno isolado ou arquivos instalados. Uma prévia jogável deve ser identificada como prévia. Não é necessário que a fase tenha passado em todos os testes. Marque `minimum: true` se só uma cobertura mínima estiver comprovada e mantenha `total: null` se não houver um denominador compatível. Testado continua exigindo o registro de validação no jogo.

## Eevee e oito Eeveelutions regionais futuras

A Pokédex tem nove formas regionais propostas na geração **Dessastre Paradoxal**, sem substituição das formas oficiais nem compilação no jogo. Acesse `/pokedex?geracao=dessastre-paradoxal&grupo=future` ou abra cada espécie original e selecione **regional · [tipo]**.

As fichas trazem os stats, habilidades, golpes por nível e compatibilidade de MTs do estudo `Estudo_Formas_Regionais_Eevee_Base_Stats_Learnsets_Completos_Gen9(1).md` fornecido pelo autor, exibidos como **proposta**. Os sprites do ZIP fornecido estão preservados nas sete vistas de cada forma em um único atlas PNG de 896×1152 pixels, em `site/public/assets/future-eevee/sprites-atlas.png`. A extração de imagens para 128 px foi feita apenas para o portal; os PNGs originais não foram alterados.

**Oito métodos evolutivos inéditos** estão documentados em `site/public/data/future-eevee.json` e nas fichas regionais. São especificações para futura implementação: requerem eventos customizados e não existem ainda no Game.exe. A versão original de Eevee e suas oito evoluções permanece com os métodos já existentes.

### Atlas de localizações

`/localizacoes?regiao=...` reúne os seis catálogos no mesmo layout da aba
Decades, que não é alterada. As seis imagens de referência foram fornecidas
pelo responsável pelo projeto e estão em `public/assets/regional-atlas/`.
O portal recorta a imagem usando os pontos editoriais de
`src/assets/regional-atlas-positions.js`, não IDs ou coordenadas do motor.
É uma aproximação no mapa regional, não uma captura da rota no jogo. Sem
posição revisada para uma área (por exemplo, certos interiores), mostra-se
o mapa completo sem marcador. A ficha também abre o arquivo regional completo.

Kanto/Johto/Hoenn usam os catálogos publicados; Sinnoh distingue as espécies
de referência e Unova só inclui iniciais planejados onde documentados.
Kalos mostra uma prévia auditável, sem afirmar que está instalada:
`python site/scripts/export-kalos-location-preview.py` recria o snapshot
de uma revisão fixada, se o commit estiver no clone. Os dados consolidados
são gerados no build. Nenhuma alteração desta aba instala ou testa conteúdo
no jogo.

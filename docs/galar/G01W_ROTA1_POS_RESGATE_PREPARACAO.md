# G01W · Rota 1 após o resgate: preparação separada

**Sem montagem no jogo.** Base do preparatório: o G01V em `6fe69a3ab5853f4a096ed94f9ebb4e69d327a9bc` provou o resgate e uma entrega nativa de cinco Poké Bolas, com recusa da repetição, no mesmo jogador/inicial. Aquele teste exigiu a pasta de saves vazia: **não** comprovou Menu → Continuar depois da recompensa.

## Sequência e ligações

1. Antes do resgate/Mãe, conservar intactos os dois sentidos da passagem Postwick ↔ Rota 1 ↔ Wedgehurst. Não usar itens, encontros ou Wooloo como trava nessa visita.
2. O resgate e a entrega da Mãe são duas provas distintas, ambas do mesmo jogador e do mesmo PID inicial. O guardião novo consome **somente leitura**, exigindo os dois recibos e devolvendo o do resgate para o controlador G01H. Não persiste um segundo recibo artificial nem usa quantidade atual de Poké Bolas.
3. Depois de receber as cinco bolas, três Wooloo ocupam a estrada; o percurso leste fica livre e passa pelas gramíneas clássicas. Não exigir pegar um item ou capturar Pokémon para o desbloqueio.
4. Hop orienta nessa visita; Sonia encontra o jogador **no laboratório**, não em Route 1. A ida a Wedgehurst ou um Pokédex genérico já existente não libera o rebanho. A liberação exige o registro de Sonia no G01I **e** o Pokédex regional Galar vivo e validado. A futura API devolve verdadeiro somente a partir de `current` e `dex_registered_live?` no controlador G01I já autenticado; o método `stage` isolado não basta. Por ora não há tal API nem roupa válida de Sonia no snapshot fixado.
5. Após Sonia registrar o Pokédex Galar, retira apenas o bloqueio temporário. Os itens, se já pegos, permanecem pegos. Rota 2/centro/tutoriais são outras fases.

[Vídeo-capturas estáticas da saída leste e dos itens no detonado](https://www.gamerguides.com/pokemon-sword-and-shield/guide/story-walkthrough/galar-beginnings/route-1-revisited) e [quadra, cronologia do rebanho, quantidades e habitats](https://bulbapedia.bulbagarden.net/wiki/Galar_Route_1#Role). [Localizações dos itens](https://www.serebii.net/pokearth/galar/route1.shtml). Os identificadores abaixo são coordenadas **da adaptação** sobre a geometria aprovada; não se apresentam como coordenadas do cartucho 3D.

| Cena | Objeto | De onde apertar A |
| --- | --- | --- |
| 7011, Poção ×1 | candidato e7261, (21,20), nicho seco sul | (21,19), sul; 12 passos desde (14,24) |
| 7011, Antiparalisia ×2 | candidato e7262, (25,12), clareira seca perto da rocha leste | (26,12), oeste; 24 passos |
| 7011, Wooloo | candidatos e7263–65, (13,16), (14,16), (15,16) | o central é abordável de (14,17) norte ou (14,15) sul |
| 7024, Sonia futura | (15,8), reservada no comprovante G02 | (15,9), norte; não instanciar até validar ativo e Pokédex |

O mapa 7011 autentica 30×26, RGSS slot 2, `6b1aea56d138cc79dc30d2e4f5e50639ca12bc5fa1f247a45eac01e4c0144e07`, papel nativo `fdca4ef667c4db9cec85ea57a815d530b3404a1f44a34eee81f451d7c0f3360c`. Com tile-nav autenticado e caixas de props verificadas, o trecho seco original tem 26 passos em cada direção; o desvio leste tem 42, ou 44 com ambos os itens ainda sólidos. Foi suficiente mesmo excluindo quatro centros com sombra/props na terceira camada. Sem grama, o rebanho bloqueia de fato o atalho. Ambas as bordas vizinhas ficam como no G01V. Arte de e7261/2: `Object ball`, blob nativo Decades `75bea291f75b6ce2ba9c03fd93cc9c060a9b9e7b`; e7263–65: `Followers/WOOLOO`, blob `a84305320f8b42240387b7cb2b1a2a10d86ea58f`. Não foi vendida como arte nova nem copiada para a branch.

## Vinculação que falta para a execução nativa

- Nos eventos de itens use Action real, lista original do interpretador, posição/orientação e mapa/arte serializados. A tabela de pin de G01H continua vazia até o hash do mapa **com** as novas páginas, as coordenadas e o digest serem aferidos em montagem isolada. Não reutilizar o hash base vazio como se autenticado o mapa montado.
- Exposição visual apenas após o gate duplo e enquanto o item não foi ganho. Uma página escondida ou self-switch deve ser espelho do recibo validado na entrada e no Continue, nunca autorização. Ocultar **depois** de `:granted`; se `:bag_refused`, nenhum delta, página visível, retry. Se helper inserir uma fração ou falhar depois de inserir, G01H reverte até o total anterior, sem emitir recibo.
- No teste real com save descartável, observar visita pré-Mãe, entrega e gasto eventual de balls, ambos os desbloqueios/contatos e bolsa cheia/retry. Salvar Poção separadamente, sair a frio e usar Continue real: Poção não duplica e Antiparalisia ainda pode ser pega; salvar novamente, repetir com os dois ganhos, e confirmar que outro slot não herdou a coleta ou liberação. Testar contagem 0/1/2, nenhuma alteração no save antes de recusa; extra opcional nunca bloqueia o desvio e o rebanho só some no evento de Sonia.
- G01D identifica 42 células em quatro gramíneas e candidatos por método/edição; G01G prova os pesos dentro de cada método, não uma taxa de passos. Não fundir tabela de encontro oculto com spawn visível, não usar NPC Wooloo do bloqueio como captura, não habilitar durante G01W só com dados de referência. Antes de ativar taxa/método, recorrer à validação dedicada.

# K11 · brief autoral da Câmara da Arma Final

**Status:** desenho de fonte: um recorte conceitual novo, não um mapa RPG Maker, não reservado, não montado. Sem número MapID, evento executável, tiles novos, áudio, sprites, transferência ou nova entrada na R18. Não usar em nenhum instalador.

## O que vem de onde

| Fonte | Orienta | Não autoriza |
| --- | --- | --- |
| [Retrospectiva de Kalos da The Pokémon Company](https://www.pokemon.com/es/noticias/celebra-25-anos-de-pokemon-con-los-mejores-momentos-de-la-region-de-kalos) | Função narrativa da Flare e de Xerneas/Yveltal no clímax de X/Y. | Não fornece sala editável, passabilidade, coordenadas ou licença. |
| [Pokémon Evoluções: O visionário](https://www.youtube.com/watch?v=IzThQ5MS1i4) e [Pokémon Gerações: A Beleza Eterna](https://www.youtube.com/watch?v=rEN-4Dl66sI), canal oficial em português; [release da Pokémon](https://press.pokemon.com/pt-BR/POKEMON-EVOLUTIONS-ANIMATED-SERIES-REVEALED-FOR-POKEMONS-25TH-ANNIVERSARY) | Direção visual comparativa para o recinto Flare e o foco em um lendário. São animações oficiais, não planta do jogo nem autorização para reutilizar quadros. | Não extrair imagens, falas, áudio ou arquivos. Não deduzir medidas das cenas, nem importar posições de personagens. |
| [Atlas visual KD05 do Blue](../KALOS_KD05_ATLAS_VISUAL_E_TILES_KANTO.md) | O atlas já referencia Geosenge e o QG. Registra o padrão de adaptação 2D em tiles Kanto. | A imagem de referência do QG não prova todo o interior da sala, medidas ou direito de importar. Não confundir com Chamber of Emptiness. |
| [Gerador próprio de terreno](../../scripts/regions/kalos_opening_terrain.py) e [receita K01 auditada](K01_INVENTARIO_FONTE_AUDITADO.md) | Papel interno Kanto `7`, folha `Interior general`, papéis já usados no projeto para piso, parede e moldura; rota existente doado/baixado na origem, sem mídia no Git. | `7` é papel de paleta, não MapID da câmara. Confirmar no alvo exato os slots e a passabilidade antes da montagem. Material novo: próprio ou com licença por arquivo. |

**Hoje:** o [gerador do QG](../../scripts/regions/kalos_flare_hq.py) termina no `HQ_FLARE_PERIMETRO`, com o selo #4303 em (12,4) e a fronteira selada em (12,3). A nova sala deve ficar **depois** dessa fronteira, sem reaproveitar o mapa, os números nem a arte do selo. A escolha e o reencontro no mesmo ponto após a própria Liga de Kalos são regra do Blue, não algo deduzido das animações.

## Traçado 2D independente, sem dados de jogo

Sequência: **perímetro existente (intocado) → limiar separado → corredor estreito → piso amplo → foco lendário e cenário inerte atrás**. A entrada e a saída propostas usam o mesmo limiar, com a chegada já fora do gatilho. Assim, fuga, KO e falta de espaço podem voltar ao limiar normalmente, sem atalho para a campanha. O desenho não copia a planta de X/Y nem congela dimensões de entrega; só serve de base à próxima autoria.

```text
#################
#################
#####..MMM..#####
####.........####
####....L....####
####....A....####
####.........####
#####.......#####
######.....######
#######...#######
#######...#######
#######...#######
#######.S.#######
########P########
```

- `#`: parede/moldura; `.`: piso livre. Candidatos são os papéis internos já usados; não introduzir uma folha nova para esses três itens.
- `P`: única soleira proposta, (8,13); `S`: chegada segura, (8,12); `A`: posição de interação, (8,5), ao sul de `L`. Coordenadas **locais do desenho**, base zero, não do mapa instalado.
- `L`: um único foco físico do encontro em (8,4), o mesmo no clímax e no retorno. Não é piso atravessável nem gatilho automático.
- `M`: silhueta cenográfica imóvel, não interativa e sem função de jogo. Arte própria ou licença explícita; não colocar sprite genérico de outro personagem, captura de tela ou pixels extraídos no lugar.

**Checagem de geometria, não de jogo:** matriz inteira 17 × 14. Busca ortogonal desde `S` alcança 64 células do piso conceitual, a interação em 7 passos e a soleira em 1, sem alcançar `L` ou `M` como piso. Isso não significa nenhum mapa pronto ou passagem demonstrada no executável.

## Portões seguintes, por ordem

1. Revisar o recorte de autoria e identificar autor/licença dos sprites e da silhueta (ou desenhar arte própria); aprovar a composição de paleta e um MapID exclusivo via [registro central](../MAPIDS_REGISTRO_CENTRAL.md), nunca a partir deste desenho.
2. Montar separadamente: reproduzir origem da paleta Kanto e binários do pai em ambiente descartável; medir piso, prioridade, bloqueios e dois sentidos da soleira; registrar as coordenadas definitivas do único evento lendário. Antes das provas, o perímetro original continua com o selo.
3. Somente após fonte e montagem legítimas: ligar ao [estado da campanha](K11_LENDA_ESCOLHA_E_RETORNO_FONTE.md) e provar captura, fuga e KO e testemunha real após Journey. Provar saída a pé e retorno após o Hall da Liga de Kalos; nenhuma troca de escolha, presente duplicado ou dependência de outras Ligas.
4. Tratar R18 como mudança separada: contato e saída físicos de Anistar e conclusão legítima da trama, sem usar `perimeter_clear?` ou visitante do Hall como prova de clímax. Não abrir R18 pelo rascunho.

**Bloqueio restante:** as fontes dão referência visual/narrativa, não autorizam arte externa nem fornecem o mapa XP, a porta e o evento final já aprovados. O recorte resolve o começo da autoria; nenhum requisito pendente foi baixado de nível.

## Verificação destacada da geometria

A [malha simbólica](../../qa/kalos_campaign/k11_chamber_design.json) e o [verificador read-only](../../qa/kalos_campaign/k11_chamber_draft.py) produzem apenas prova em memória, sem arquivos de jogo. O Actions leve verifica a correspondência com este esquema e testa máscaras **simuladas**. Os slots, origem e licença de cada arte nova continuam pendentes.

Com pasta **já extraída da fonte autorizada e disponível dentro do ambiente descartável**, o verificador também aceita `python3 qa/kalos_campaign/k11_chamber_draft.py --approved-members-dir /fonte/frlg`. Ele rejeita bytes não pinados e valida os slots exatos de `Data/Map007.rxdata`, `Data/Tilesets.rxdata` e `Graphics/Tilesets/Interior general.png`; nenhuma imagem/arquivo doador é redistribuído. Sem essa pasta, o estado correto é `conceptual_only`; mesmo um futuro PASS das tabelas não significa montagem ou jogo validado.

## Auditoria com as tabelas originais, sem montar o jogo

Foi possível verificar as versões inteiras e exatas no ambiente descartável: arquivo FRLG de **155.411.292 bytes**, SHA-256 `48883c8217bcd9e7fa1b9446bddaa9db5f9715a7ba73ac02785b6660769e2683`. Os três arquivos da receita pinada foram lidos apenas em memória, com tamanho e SHA-256 confirmados em cada caso. O doador `Map007` aponta para `Interior general`, índice original **3** dentro da tabela do autor (não é um MapID novo nem o papel 7). Slots: piso **760**, máscara **0**, prioridade **0**; parede **542** e moldura **416**, máscara **15**, prioridade **0**. O verificador da revisão `9050a4df06d2db0f2a8e02ae99004ddad01a994e` encontrou exatamente **64** células de piso e nenhuma divergência com a malha por esses três slots. Resultado em [dados, sem imagens ou binários](../../qa/kalos_campaign/k11_chamber_role7_observation.json).

Esse resultado comprova os **três slots do doador e a colisão estática**. O Actions só verifica os controles sintéticos e a consistência do registro, não baixa a fonte nem reexecuta a autenticação. Ainda faltam arte própria/autorizada, montagem do recinto e da soleira no perfil exato, evento final e prova física. Nenhum mapa/ID/portal foi criado, e o selo da R18 continua fechado.

[Inventário de arte e proveniência](K11_INVENTARIO_ARTE_FONTE.md): sprites de batalha e seguidores identificados no Decades pinado; evento estático e dispositivo seguem sem fonte exata aprovada.

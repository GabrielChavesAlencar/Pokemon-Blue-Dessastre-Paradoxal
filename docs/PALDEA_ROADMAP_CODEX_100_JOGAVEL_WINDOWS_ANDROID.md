# Paldea — roadmap para 100% jogável, Windows e Android

Plano futuro, **não** autorização de execução. Começar pelo
[planejamento PD00–PD05](PALDEA_PESQUISA_E_PLANEJAMENTO.md),
[atlas de Scarlet/Violet](PALDEA_PD05_ATLAS_VISUAL_E_TILES_KANTO.md) e
[contrato regional](PLANO_REGIOES_DESSASTRE_V2.md). Uma jornada, três
histórias, um save; DLC opcional. Ao dividir o mundo em recortes de
implementação, não transforme a história final em trilho.

| Fase | Recorte futuro | Evidência necessária |
|---|---|---|
| PL00 | Baseline, fontes e IDs | Inventário real de mapas e efetivo limite de motor/Windows/Android, sem renumerar. |
| PL01 | Cabo Poco, Mesagoza e oeste inicial | Recorte [PD03](PALDEA_PD03_DESENHO_E_PRIMEIRO_RECORTE.md), retorno, Treasure Hunt e Katy. |
| PL02 | Conexões iniciais das províncias | Abrir setores leste/oeste qualificados, caminhos alternativos, centros, primeiros ginásios/Titãs/bases sem impor ordem artificial. |
| PL03 | Corredores de costa e planície | Cidade portuária, desertos, cavernas, passagem de província, água e habilidades locais no terreno certo. |
| PL04 | Norte, montanha e acessos altos | Florestas, neve e Glaseado, Ginásios restantes, Surf/High Jump/Glide/Climb, trilhas que retornam sem softlock. |
| PL05 | Encerramento dos três caminhos | Oito ginásios/Elite/Geeta/Nemona, desfechos com Arven e Equipe Star, validação de cada final separadamente. |
| PL06 | The Way Home e pós-jogo de base | Zero Gate, estações, laboratório, final de versão e retorno; torneio/rematches conforme estado e sem prêmios duplicados. |
| PL07 | The Teal Mask | Kitakami, festival, marcos, Ogerpon e Loyal Three; retorno à base e estado persistente. |
| PL08 | The Indigo Disk e epílogo | Blueberry, quatro biomas, BB League e Kieran, profundezas de Area Zero, Terapagos e epílogo separado após seus pré-requisitos. |
| PL09 | Fechar cobertura e paridade | Inventário por cidade/setor e variante, rotas acessíveis, instalação/atualização nas duas plataformas e QA física identificada. |

Onde faltar mapa aprovado, reconstruir com tiles de Kanto, mantendo
topologia e marcos de Paldea. Scarlet/Violet compartilham terreno quando
só muda aparência, elenco, espécie ou professor. A escolha de variante
e os encontros finais devem ser resolvidos explicitamente, não gerar
duas campanhas ou dois registros de progresso.

## Desbloqueios que não se misturam

- **Ginásios**: oito vagas únicas e uma esmeralda de primeira vitória.
  Elite Four de Paldea e Geeta são da avaliação original; Blueberry
  Elite Four é capítulo extra. Nemona e Kieran não duplicam a Liga.
- **Titãs**: cinco ações de campo da montaria local. Montar não
  libera a espécie para batalha antes da regra de oito ginásios.
  **Equipe Star**: cinco bases e encerramento próprio, sem esmeraldas
  de ginásio. Os três finais antecedem The Way Home.
- **Transportes**: montaria, deslocamento até ponto local visitado e
  viagem entre regiões instaladas são três regras. Em DLC,
  [The Indigo Disk exige fim da campanha base e de The Teal Mask](https://www.nintendo.com/us/whatsnew/take-on-new-challenges-in-the-hidden-treasure-of-area-zero-part-2-the-indigo-disk-for-pokemon-scarlet-or-pokemon-violet/).
  Eventos online ou de licença do jogo comercial não viram
  requisito técnico do Blue; equivalentes requerem revisão separada.

O [handoff PD04](PALDEA_PD04_VALIDACAO_E_HANDOFF.md) define aceitação;
um lote exige Windows e Android pela fonte do mesmo produto antes do
próximo. Nada de PL00–PL09 foi implementado. Tudo `planned`/`NOT_RUN`.

## Polimento visual depois do percurso jogável

Começar por Poco Path (8028), corredor inicial de Cabo Poco. Depois de validar o percurso e as conexões no motor, seguir o [roadmap de polimento de mapas regionais](POLIMENTO_VISUAL_MAPAS_REGIONAIS.md). Revisar composição e legibilidade com os tiles de Kanto sem alterar IDs, passabilidade, passagens ou eventos. Esta etapa é futura e não bloqueia o desenvolvimento atual.

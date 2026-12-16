# HS41 — Serialização nativa do terreno

A preparação dos mapas de Hisui já tem um gravador para gerar bytes de `RPG::Map` a partir das três camadas aprovadas e da paleta revisada da cópia-alvo. Usa o formato de terreno que o conversor de Sinnoh já emprega, mantendo largura, altura e ordem dos tiles. O pacote continua separado do jogo: cada resultado é um arquivo simbólico `.unbound.rxdata`, sem portas, eventos, música e encontros.

Primeiro lote: Jubilife (128 × 135), alojamento (20 × 15), Galaxy Hall térreo (37 × 28). Só após censo validado, reservas centrais e tradução real da paleta o código pode gerar a geometria destacada desses três, sem mexer em MapInfos, Tilesets, Scripts ou saves. Água não ganha passabilidade por estar desenhada; será revisada na base.

Nenhum mapa gerado ou instalado nesta rodada. Não houve execução do gravador, testes, workflow, atribuição de IDs ou alteração da main.

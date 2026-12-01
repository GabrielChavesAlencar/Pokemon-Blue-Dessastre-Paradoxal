# Blue-Story: censo da campanha preparada no Windows

**Prova:** [GitHub Actions 46568351717](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46568351717), revisão `e407a38691a448b823317a590acc2d8295837ce8`. O arquivo de evidência contém apenas JSON; SHA-256 do ZIP: `e6d18d5641a8e0aace2ce949a5695f4e7593501fe3ea9eed73c6c0518beda892`.

O runner reproduziu a receita compartilhada do Blue-Story no Windows partindo de uma pasta vazia e das fontes oficiais. **600 mapas** indexados e físicos: 207 de Decades (todos os arquivos de mapa byte a byte preservados) e 393 adições. O log confirmou a montagem de Kanto e Hoenn. O recibo de Kanto bateu nos 182 arquivos, incluindo todos os 18 IDs de 604 a 621. A abertura normal do jogo não foi executada para certificar jogabilidade. Os dados compilados não foram tratados como atualizados só porque a preparação terminou.

Nesta montagem sem arquivos privados, Johto e Sinnoh ficaram indisponíveis. Não é o mesmo que o perfil do usuário que já tinha o mapa 604 fisicamente de Johto. Em novas instalações preservam-se 604 a 621 de Kanto; em perfis antigos não se move o mapa do jogador e não se migram saves sem prova específica.

## Capacidade observada, não reserva

| Faixa | Ausentes nesta cópia | Condição |
| --- | ---: | --- |
| 1–275 | 68 | 19 desses já têm referência tipada; os demais não são automaticamente utilizáveis. |
| 276–441 | 20 | Ausência entre 280 e 299; não converter IDs de QA de Unova/Kalos em reserva. |
| 442–595 | 144 | Ocupação potencial de Sinnoh; faixa protegida mesmo sem ZIP. |
| 596–699 | 78 | Ausência física e de referência tipada entre 622 e 699. Região para investigar primeiro para o recorte de Johto de 77 mapas. |
| 700–999 | 89 | Faixa formalmente protegida de Hoenn, mesmo sem arquivo. |

**622–699 não está reservado nem liberado.** O scanner contou 1.892 transferências diretas e achou 19 destinos ausentes já referidos em outras faixas. Ainda faltam a triagem de comandos de script, variáveis, condicionais e arquivos de plugins e, em perfis anteriores, dados persistidos do save. O recorte de 77 mapas e a prévia privada de 100 não são intercambiáveis; não extrapolar o espaço calculado para a região inteira. Não há atribuição mapa → ID nesta nota, e o gate continua a recusar integração com referências opacas.

A segunda rodada adiciona triagem léxica, sem execução, de blocos 355/655 e condicionais 111/12 em páginas e eventos comuns. Combina continuações antes de ler, desduplica por hash, conta incidências, e registra referências reconhecidas e pistas decimais dos números 622–699 separadamente. A saída contém só contagens, posições e hashes; não contém texto de scripts ou saves. Na base nua verificada o coletor leu 33.554 blocos (3.555 distintos), apontou o ID literal 4 e não encontrou pista decimal no intervalo 622–699. O resultado ainda não cobre comandos dinâmicos, scripts externos, referências indiretas nem saves.

# Pokémon Blue — Dessastre Paradoxal: revisão de código (29/12/2026)

**Material de desenvolvimento, não instalador.** Esta árvore registra alterações de código verificadas na versão local MapID para Windows; não contém o jogo, nem certifica uma instalação no Android ou uma campanha concluída. O snapshot anterior [`android_20261224`](../android_20261224/) permanece intacto. As expansões não fazem parte deste recorte.

## Conteúdo e estado da integração

| Região/módulo | Evidência desta revisão | Limite |
| --- | --- | --- |
| Galar | 908 tabelas de encontros integradas, mais 2 encontros fixos. O código inclui os lotes Ground20 e Ground38 (58 tabelas novas), evolução da campanha e associações reais de treinadores. | Restam tabelas e cenários a validar; testes nativos não equivalem a uma jornada jogada do início ao fim. |
| Paldea (base) | 2.264/2.914 pontos programados (2.202 linhas no módulo de campo e 62 pontos anteriores externos); 607 pendentes, 43 com outras disposições. | Não há alegação de coleta física de todos os pontos; sem DLC. |
| Galar, apresentação | Dynamax/Gigantamax 2× no contexto certo; 34 faixas locais (31 vinculadas, 3 preparadas sem evento), 9 retratos principais de batalha, 10 classes de batalha, 24 charsets de overworld (22 vinculados; 2 nadadores em reserva para preservar os quatro atores submersos). | Os recursos de áudio/arte não são distribuídos. As associações são código e dependem dos ativos locais compatíveis. |
| Hoenn | Transição Littleroot/Route 101 corrigida: 17 verificações nativas, 2 travessias recíprocas reais e 3 observações visuais limpas no renderizador. No resgate do Professor Birch, os contatos reais do evento de entrada e da Poké Bola chegaram ao `WildBattle.start` e à seleção da faixa local de Hoenn. | A batalha não foi reencenada até a vitória; não há alegação de teste físico no Android. |

A contabilização de 2.202 linhas e dos 58 novos IDs de Galar é verificada no código desta árvore. As contagens agregadas (908/2.264) vêm da integração local verificada, com dependências anteriores compatíveis; o verificador não executa o motor nem comprova equivalência com uma distribuição de jogo.

## Estrutura

- `src/`: código-fonte autoral/catálogos de integração em texto, nos caminhos relativos esperados por uma base MapID compatível, sem alterações nos arquivos selecionados que puderam ser publicados integralmente. Os selos técnicos de dependências por caminhos relativos foram mantidos quando não identificam evidências particulares.
- `reference/`: versão **não executável** de fontes que continham provas, impressões digitais ou caminhos de trabalho locais. O conteúdo sensível foi omitido; a extensão `.txt` evita confusão com scripts carregáveis. Não renomeie nem carregue esses arquivos no jogo. Inclui uma referência sanitizada do preload; não é um atualizador e não substitui o preload da instalação.
- `source-index.json`: inventário de fontes, classificação, relação com 24/12 e ordem relativa dos loaders observados; também indica dependências que precisam permanecer na base local.
- `sha256.json` e `verify.py`: integridade somente dos arquivos de fonte publicados, sem hashes de saves ou evidências privadas.

Na comparação de 443 arquivos Ruby de escopo regional, 199 tinham os mesmos bytes da publicação de 24/12, 56 estavam modificados e 188 eram novos. Desta mudança selecionada, foram incluídas 224 fontes integrais (incluindo as duas correções de Hoenn aprovadas depois) e 26 referências sanitizadas (incluindo seis contratos JSON da campanha), além da referência do preload. Dois arquivos de perfil/preservação de teste local foram excluídos. A lista integral de mudanças e omissões está no `source-index.json`.

## Verificar, não instalar

```sh
python qa/mapid_lab/source_20261229/verify.py
```

O verificador lê apenas esta árvore de texto: confere caminhos, extensões, manifesto de integridade, ausência de marcadores privados conhecidos, unicidade dos pontos de Paldea e IDs dos dois lotes de Galar. Não baixa, abre ou modifica o jogo.

Para desenvolvimento local, é necessária uma base autorizada e compatível do projeto, com o motor original, o registro de MapIDs e os mapas/roles/atlas/recursos já validados, além de áudio e arte locais fornecidos com autorização. Os módulos de prova e os selos originais devem permanecer no ambiente local; esta publicação não enfraquece nem substitui essas validações. O inventário de loaders é referência de integração, **não** um script para executar automaticamente. O fragmento `src/integration/MapIDHoennLittlerootSeam.rb` foi integrado inline no preload local; não é um segundo loader e não deve ser aplicado novamente sem conferir a base.

Não há executáveis, mapas binários, mídia, arquivos de terceiros redistribuídos, saves, backups, logs, credenciais, caminhos absolutos de instalações ou comprovantes privados. Nenhum pacote Windows ou Android é publicado por esta revisão de código.

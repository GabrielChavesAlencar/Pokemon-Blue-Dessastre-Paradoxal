# MapID Android — atualizações verificadas no POCO, 13/12/2026

Esta branch registra **o delta local do MapID/JoiPlay com mkxp-z**, não um novo instalador. O pacote `mapid-poco-20261213.tar.gz` tem 98 arquivos e o índice resultante tem 996 MapIDs. Veja `manifest.json` para tamanho, SHA-256 e procedência de cada arquivo. O pacote não inclui jogo-base, APK, saves, backup pessoal, capturas, gravações de áudio, configuração do JoiPlay, logs do aparelho, instalador Windows nem instrumentos de teste USB.

| Área | Conteúdo registrado | O que foi observado no POCO |
| --- | --- | --- |
| Kanto | Reconstituição das duas entradas de música para os mapas 347 e 348, usando a faixa já existente na base; não redistribui a música. | Rota 9 e Rota 10 renderizaram e a captura de saída bateu com a faixa esperada. O salvamento antigo abriu em Cerulean numa cópia descartável; o trabalho anterior de HM Flash permanece na base, ver execução [48209395478](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/48209395478). |
| Hoenn | Atlas exterior compacto, 34 mapas associados e verificação da inicialização Android. | Novo Jogo, relógio, conversa com a mãe e saída para Littleroot renderizada. Não é validação da região inteira. |
| Kalos | Carregamento do áudio de campo; quatro lotes da integração: serviços, habitats X/Y, extensão da Rota 20 e Rock Smash/TM94. Inclui a dependência do tipo de treinador de Laverre e preserva o atlas de Hoenn. | Novo Jogo até Vaniville, áudio de Vaniville e ida/volta pelo Agente Regional. Os quatro lotes foram carregados; balcões, encontros e Rock Smash da campanha não foram todos testados jogando. A escala de Kalos foi deixada como estava. |
| Galar | Prévia de Postwick, Rota 1 e Wedgehurst, seletor e excursão pelo Agente Regional com volta ao ponto de origem. | Novo Jogo abriu Postwick e ida/volta pelo NPC em cenário de teste. A visita bloqueia gravações. Não é a campanha de Galar. |
| Alola | Prévia da casa e Rota 1 de Melemele, porta, inicial e excursão pelo Agente Regional, na mesma instalação. | Novo Jogo, duas transferências de porta, escolha do Rowlet e ida/volta por NPC, com regressões de Kalos e Galar. Não é a campanha de Alola. |

## Conferir no GitHub ou localmente

Com Python 3.11+, a partir da raiz do repositório:

```sh
python android/poco-20261213/verify_delta.py
```

A verificação confere o arquivo comprimido e cada entrada por tamanho e SHA-256, bloqueia caminhos fora da lista e nunca executa código do jogo nem cria ou modifica saves. O diretório `sources/` permite revisar diretamente os principais adaptadores, enquanto o pacote preserva os arquivos binários necessários para reproduzir o delta.

## Para preparar um candidato futuro

Use uma **cópia sem saves** da mesma base Android. Não sobreponha o pacote ao Windows nem a um Android com outra revisão. Os arquivos compartilhados `MapInfos.rxdata`, `Tilesets.rxdata` e conexões pertencem ao conjunto exato descrito no manifesto. Compare as pré-imagens e regenere os selos e a raiz de instalação para o destino: os guardas originais desta versão ainda esperam o caminho da instalação de teste no Android. Também não substitua o `mkxp.json` de uma instalação estável às cegas. Confirme abertura e viagens com uma cópia de teste antes de promover. O GitHub Actions desta branch verifica o material publicado e não instala o jogo em nenhum aparelho.

# Alola no Android: prévia isolada v01

Prévia de **Casa inicial de Melemele (6027) e Rota 1A/1B (6010)**. Usa os mapas aprovados, escolha do inicial, itens e a tabela de selvagens do começo. Não inclui a campanha até Lanakila. Nenhum arquivo da instalação normal, dos saves pessoais, do instalador ou do canal oficial de atualizações é alterado. Não existe ZIP a baixar. A primeira abertura no JoiPlay ainda precisa ser feita em um aparelho real.

## Preparar no Termux

1. Feche o JoiPlay. No Termux, vá até a pasta Android atual, a que contém `Game.exe` e `Game.ini`. Se ainda não tiver liberação de armazenamento, rode `termux-setup-storage`. O comando usa Git e Python (se faltarem: `pkg install git python`).
2. Cole este bloco no Termux. Ele busca apenas os arquivos de preparação e a documentação. A verificação não faz alterações. A cópia só começa se os arquivos e MapIDs conferirem:

```bash
(
  set -eu
  base="$PWD"
  kit="$(mktemp -d "$HOME/alola-qa.XXXXXXXX")"
  git clone --depth 1 --filter=blob:none --sparse --single-branch \
    --branch qa/alola-mapas-principais-v01 \
    https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal.git "$kit/kit"
  git -C "$kit/kit" sparse-checkout set qa/regions/alola_campaign scripts/regions scripts/official_rules server
  piloto="$kit/kit/qa/regions/alola_campaign/alola_android_preview.py"
  saida="$(dirname "$base")/Blue-Alola-QA-Android"
  python3 "$piloto" --base "$base" --saida "$saida" --verificar
  python3 "$piloto" --base "$base" --saida "$saida"
  printf '\nPrévia pronta para adicionar separadamente ao JoiPlay: %s/Game.exe\n' "$saida"
)
```

A pasta `Blue-Alola-QA-Android` deve ser nova. A ferramenta se recusa a sobrescrever outra cópia, misturar MapIDs, copiar saves ou partir de paletas incompatíveis. Ela copia os arquivos de jogo necessários de sua instalação, então confira se há espaço livre. Para Ultra Moon, coloque `--edicao ULTRA_MOON` nos dois comandos `python3`, com um destino diferente.

## Um teste manual no JoiPlay

- Sem remover o jogo atual, adicione o `Game.exe` da pasta **Blue-Alola-QA-Android** como outro jogo. Não abra o `Game.exe` da pasta anterior por engano.
- Comece **Novo jogo**. Confirme que abriu na casa inicial de Melemele; saia, volte para a casa, percorra a Rota 1 e escolha só um inicial. Teste um item no chão ou um encontro na grama.
- Salve num slot novo dentro da prévia, feche o JoiPlay e reabra **a mesma entrada**. Confirme que o inicial e a posição permanecem. O diretório do teste é `Alola-QA-Saves`, separado dos seus saves normais.
- Se o Termux indicar incompatibilidade, não tente copiar na mão. Envie o erro completo; se for erro no jogo, diga em qual dos três passos aconteceu.

O pré-check testou a montagem e o isolamento de arquivos, não o motor do JoiPlay. Os dados de 86 áreas existentes permanecem no ramo de QA; eles não foram convertidos em um pacote de Android aqui.

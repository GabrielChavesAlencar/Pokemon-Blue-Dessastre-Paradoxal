# KA14: manifesto simbólico para preparar as reservas

`scripts/regions/kalos_ka14_source_manifest.py` descreve o recorte da
Chegada a Geosenge até Shalour, Torre Mestra e início da Rota 12, incluindo
as dependências anteriores do corredor. O comando abaixo é para quando
se quiser exportar o inventário; ele não precisa de instalação do jogo:

```sh
PYTHONPATH=. python scripts/regions/kalos_ka14_source_manifest.py
```

O JSON sai apenas no terminal. Não há argumento para receber MapIDs,
gerar arquivos `.rxdata`, alterar saves ou escrever na instalação. O
inventário prevê **52 mapas / 102 passagens dirigidas**, ou **54 / 106**
com `--r07-services`. O opcional `--coastal-dex` não acrescenta mapas.
Números de eventos locais preservam a identidade dos portais dentro do
mapa e **não são MapIDs**.

## Uso do inventário

1. Use `required_official_map_keys` para preparar a exportação controlada do
   [Registro Central](../MAPIDS_REGISTRO_CENTRAL.md). O manifesto nunca
   emite uma reserva e não pode ser aceito como uma.
2. Uma preparação futura pode adaptar a reserva oficial pelo contrato
   [de composição de Kalos e Johto](../KALOS_JOHTO_COMPOSICAO_MAPAS.md).
   O hash exigido é o do índice real de cada instalação/plataforma;
   os símbolos precisam preservar os mesmos MapIDs nas duas versões.
3. Em um ambiente e momento autorizados, o montador pode consumir a
   reserva preparada e os arquivos nativos necessários. O runtime continua
   separado e desativado até a integração explícita. O manifesto não
   altera o indicador de fase concluída nem é evidência no jogo.

Os marcos encadeados são Rota 10/Flare, primeira vitória contra Korrina,
rival na Torre, quatro patinadores, Insígnia Rumble, duelo nativo com
Mega Evolução e entrega local de Surf. Rotas de retorno e portas
existentes mantêm as regras do montador. A Rota 12 só cobre a enseada;
restante de rota, Coumarine, Baía Azure e o catálogo/animações
multi-espécie do KA15 estão fora deste recorte.

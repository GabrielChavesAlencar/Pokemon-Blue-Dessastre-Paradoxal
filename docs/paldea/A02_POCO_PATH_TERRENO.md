# Paldea A02a: terreno autoral de Poco Path

Poco Path é o terreno reservado `paldea:sv:poco_path` (8028).
A [captura de Scarlet/Violet](https://archives.bulbagarden.net/wiki/File:Poco_Path_SV.png),
o [atlas PD05](../PALDEA_PD05_ATLAS_VISUAL_E_TILES_KANTO.md) e o
[percurso original](https://bulbapedia.bulbagarden.net/wiki/Poco_Path) orientam
a saída de Cabo Poco pelo sul, gramado e curva, o mirante alto sobre a
costa, o farol mais ao norte/leste e a ligação terrestre a Área Sul 1
ao norte. A silhueta do farol é um marco 2D, não um interior nem modelo
copiado. O desnível da cena de Inlet Grotto não é uma passagem livre.
As proporções da planta são novas, não um recorte de mapas de Kanto
nem uma exportação de Scarlet/Violet.

A geometria autoral em 42×32 tiles está em
[`paldea_poco_path_layout.json`](../../qa/mapid_lab/paldea_poco_path_layout.json).
Partida (15,30), curva (20,16), chegada ao farol (30,10) e mirante
(33,18) são alvos em espaço transitável. Bloqueios: Cabo Poco (15,31),
Área Sul 1 (22,0), descida de história para a gruta (34,18). São só
limites físicos: zero transferências, NPCs, encontros ou estado de
história neste lote. A Área Sul 1 aguarda A04; a gruta aguarda A03.

O gerador usa o mesmo `Outside` de Pallet que Cabo Poco e valida os
hashes da paleta original. Não inclui mídias ou arquivos de Kanto no
repositório. Em cópia descartável MapID, sem Map8028:

```sh
python qa/mapid_lab/paldea_poco_path.py --mode installed \
  --kanto-root /tmp/mapid-qa --out /tmp/poco-path-stage
```

O teste padrão usa um modelo estático de colisão: exige 856 células e
sete marcos conectados em ida e volta, três limites selados e Map8000
preservado no cadastro. O teste adicional com a extração autorizada
`BLUE_PALDEA_FRLG_ROOT` usa os bytes oficiais de Kanto; não atribuir
resultado a ele quando não foi executado.

**Próximo lote, A02b:** validar os bytes da paleta, montar 8028 junto ao
Cabo Poco de QA, parear exclusivamente as duas pontas pela coordenada e
andar a junção nos dois sentidos sem touch fora da saída. Manter Área
Sul 1 e gruta seladas e comprovar no Game.exe sem mudar estado ou saves
reais. Só então A02 fecha. Esta planta não está montada no instalador.

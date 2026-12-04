# A02b: candidato descartável Cabo Poco ↔ Poco Path

Neste ramo isolado, a planta validada de Cabo Poco (8000) e a de Poco Path
(8028) geram, em separado, uma receita de teste. **Nenhuma passagem foi
ativada no jogo instalado.** O registro, instalador, `main`, outros
mapas, conexões de terceiros, saves e Android não são alterados.

| Origem | Passo que toca o evento | Chegada, sem novo gatilho |
| --- | --- | --- |
| Cabo Poco (18,2) | Norte até (18,1) | Poco Path (15,30), voltado ao norte |
| Poco Path (15,30) | Sul até (15,31) | Cabo Poco (18,2), voltado ao sul |

É um único evento Player Touch por mapa, com transferência direta
`201` e término. Sem condições/switches, scripts, inicial ou teleporte
por NPC. Cada candidato difere em somente um tile ocupando o cap mais
um evento. As pontas da Área Sul 1 e da descida de Inlet Grotto,
bem como a borda norte de Cabo Poco além do cap, não são transitáveis.
A chegada nunca coincide com o evento de volta.

[CP02](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47251389067)
e [PP/IG](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47309161412)
provaram as aproximações separadas. Na fonte autorizada de Kanto, com as
mesmas fingerprints de arte/paleta, a composição estática preservou as
221 entradas originais e gerou:
- Map8000: `151a96beaa3533d20e3428c1f824dcde493668e63aa736276ef1b58ea39884e2`
- Map8028: `ba7cf9b5538ee405328c98a460f97eb835d128b35d5419a79368d8b9b4a20aab`

Reproduzir em uma **pasta nova e separada**, sem usar a saída como
patch de instalação:

```sh
python qa/mapid_lab/paldea_poco_seam.py --mode source \
  --kanto-root /caminho/FRLG-autorizado --out /tmp/paldea-seam-qa
```

O teste estático rejeita destino de outro slot ou volta que cairia no
gatilho. O Game.exe andou até as duas pontas no mesmo exemplar, disparou os dois
eventos com passos reais, confirmou chegada e orientação e voltou sem
save. **A02 aprovada no ambiente de QA.**


O workflow nativo foi ativado no ramo de QA após a liberação do slot. Depois de
compilar Kanto sem os dois mapas e proteger os 385 arquivos anteriores,
o runner fez 15 passos até a saída de Cabo Poco, 94 em Poco Path
com duas tentativas negadas (Área Sul 1 e a descida), duas travessias
reais Player Touch e 15 passos de volta ao ponto inicial. O roteiro foi
recalculado com a máscara exata de Kanto, e confirmado depois no Game.exe.
Nenhuma partida real vai receber essa receita.

A [rodada A02b 47311187789](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47311187789), no commit `6e55d75def51977e28dd7b7f0a2f91c90299873d`, emitiu `MAPID_PALDEA_A02B_NATIVE_CABO_POCO_POCO_PATH_RETURN_OK 15,94,15,2,2`. Isso confirma 124 passos de chão, 2 travessias, 2 bloqueios e preservação de todos os 385 mapas precompilados. Não habilita a ligação no instalador.

# Paldea: prova da paleta exata e composição de terreno separada

Os três terrenos criados do zero (Cabo Poco 8000, Poco Path 8028 e Inlet
Grotto 8029) foram compostos **somente em memória**, no modo fonte.
Foi lida a cópia legítima/autorizada do FRLG já usada pelo projeto,
arquivo de SHA-256
`48883c8217bcd9e7fa1b9446bddaa9db5f9715a7ba73ac02785b6660769e2683`.
Verificaram-se o PNG `Outside`, o autotile necessário e as tabelas
reais de passagem, prioridade e terreno. A tabela nativa
`Data/Tilesets.rxdata` do exemplar tem SHA-256
`580cf7c888cd318c7e87e595fd215ba09923306ecbf3abe103660c32e1d66c14`.

| Mapa | Prova estática com os bits de passagem do Kanto real | SHA-256 do RXDATA gerado (paleta fonte em slot 1) |
| --- | --- | --- |
| Cabo Poco 8000 | 854 células alcançáveis e retorno aos marcos | `8c8f81cda80ab6dd6745c2317bc314873ecc0cacbf7725da2c7926f58a6f79ed` |
| Poco Path 8028 | 856 células, 7 marcos, três pontas continuam fechadas | `0948dacc84e045c51882b0f94f3f0d81807618384e7b90d64276de7774ea8484` |
| Inlet Grotto 8029 | 109 / 138 / 69 células nas três câmaras seladas | `a2c49fcd0fa63fc18ac2bd9a021966b569efb035eb66edb2ae578b7e47cce45c` |

O índice candidato em memória tem 224 entradas: 221 registros originais
preservados e 3 acréscimos em seus slots reservados. SHA-256 do índice
candidato no exemplar fonte:
`9c412d9580cd453165c5f79d2eb6899512d1c054c679c08d1dfc24edb86cdf95`.
A prova falha com PNG adulterado ou slot já presente. Não copia mapas,
atalhos, tilesets ou saves e não grava RXDATA no disco. O catálogo
completo de 88 reservas é verificado, em separado, nos workflows leves.

Para reproduzir sobre a extração autorizada:

```sh
python qa/mapid_lab/paldea_terrain_static_compose.py --mode source --kanto-root /caminho/Essentials-FRLG
```

O marcador é `MAPID_PALDEA_STATIC_THREE_AUTHORED_MAPS_EXACT_KANTO_OK`.
Isto é complementar ao [piloto Windows de Cabo Poco](../PALDEA_PD06_CABO_POCO_PILOTO_TILESET_KANTO.md).
Não é um teste do motor para Poco Path ou a gruta. A aproximação sul de
Poco Path (15,30) e sua barreira (15,31) agora têm prova estática exata;
não há travessia em nenhum sentido na [junção A02b](A02B_CABO_POCO_SEAM_NAO_ATIVADA.md).
Somente os testes nativos do corredor e da volta podem fechar A02.

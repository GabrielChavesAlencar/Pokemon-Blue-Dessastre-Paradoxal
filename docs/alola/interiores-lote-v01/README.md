# Alola — lote dos interiores principais, v01 USUM

Aprovação visual em 11/12/2026 (BRT). Este arquivo registra as 25 prévias entregues após a Casa inicial. São 55 setores de arte, não 55 novos MapIDs. A primeira visita ao Photo Club é parte da saída de Melemele; as duas visitas a Centros Pokémon foram agrupadas.

| Área | MapID de referência | Setores | Matriz |
|---|---|---:|---|
| Laboratório de Kukui | 6031 | 1 | [JSON](02-kukui-lab.json) |
| Centros Pokémon do roteiro de Melemele | Sem ID próprio confirmado | 2 | [JSON](03-centro-tutorial.json) |
| Escola de Treinadores | 6030 | 2 | [JSON](04-escola.json) |
| Centro de Informações Turísticas de Hau’oli | Sem ID próprio confirmado | 1 | [JSON](05-centro-turistico.json) |
| Verdant Cavern | 6032 | 2 | [JSON](06-verdant-cavern.json) |
| Seaward Cave | 6037 | 1 | [JSON](07-seaward-cave.json) |
| Battle Royal Dome | 6056 | 2 | [JSON](08-battle-royal.json) |
| Dividing Peak Tunnel | 6047 | 1 | [JSON](09-dividing-peak.json) |
| Laboratório de Pesquisa Dimensional | Sem ID próprio confirmado | 2 | [JSON](10-lab-dimensional.json) |
| Diglett’s Tunnel | 6050 | 1 | [JSON](11-diglett-tunnel.json) |
| Joalheria de Olivia | Sem ID próprio confirmado | 1 | [JSON](12-joalheria-olivia.json) |
| Hano Grand Resort | 6054 | 1 | [JSON](13-hano-resort.json) |
| Biblioteca de Malie | Sem ID próprio confirmado | 2 | [JSON](14-biblioteca-malie.json) |
| Observatório Hokulani | 6060 | 4 | [JSON](15-hokulani-observatorio.json) |
| Thrifty Megamart abandonado | 6066 | 2 | [JSON](16-megamart-interior.json) |
| Aether House (interior) | 6067 | 2 | [JSON](17-aether-house.json) |
| Shady House | 6070 | 3 | [JSON](18-shady-house.json) |
| Interior de Mount Lanakila | 6071 | 2 | [JSON](19-lanakila-cavernas.json) |
| Liga Pokémon: interiores | 6072 | 6 | [JSON](20-liga-pokemon.json) |
| Ruins of Hope (interior) | 6077 | 2 | [JSON](21-ruins-of-hope.json) |
| Vast Poni Canyon (interiores) | 6079 | 3 | [JSON](22-vast-poni-interior.json) |
| Casa-barco de Mina | Sem ID próprio confirmado | 1 | [JSON](23-casa-barco-mina.json) |
| Aether Paradise: interiores da campanha | 6088 / 6089 / 6090 / 6091 | 8 | [JSON](24-aether-paradise.json) |
| Megalo Tower | 6093 | 2 | [JSON](25-megalo-tower.json) |
| Alola Photo Club de Hau’oli | Sem ID próprio confirmado | 1 | [JSON](26-alola-photo-club.json) |

As capturas e diagramas de referência não estão embutidos. As fontes de USUM, âncoras visuais, tilesets FRLG, dimensões e hashes dos PNGs estão nas matrizes. [Manifesto das matrizes](manifest.json).

## Reproduzir

Com Python, Pillow e os PNGs auditados dos tilesets Kanto/FRLG:

```sh
python render_approved.py 02-kukui-lab.json /caminho/para/tilesets ./previas/kukui
```

**Estado:** a aprovação visual não torna os mapas jogáveis. Nenhuma porta, colisão, batalha, evento de história, instalação ou save foi alterado neste ramo. MapIDs nulos não são reservas. Para integrar, vincular cada setor ao dono correto no registro, validar colisões e o fluxo no motor e preservar as transições e o progresso existentes.

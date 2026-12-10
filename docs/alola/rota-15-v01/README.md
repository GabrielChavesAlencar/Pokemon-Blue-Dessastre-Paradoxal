# Rota 15 de Ula’ula — MapID 6024 — prévia v01 USUM

Origem: qa/mapid-alola-campaign-unified@85ae3016c4f80797b4cc1ab4b0c9b02a0e3ee9a4. Rota 15 (6024), Rota 16 (6025), Tapu Village (6007) e Aether House (6067) estão no catálogo e no registro. A Associação de Surf é apenas uma fachada visual nesta matriz, sem MapID novo. O tamanho de 48 × 48 tiles é da proposta, não de um mapa nativo comprovado.

Fontes: [mapa esquemático USUM](https://pente.koro-pokemon.com/usum/map-route-15.shtml) e [descrição do canal e comparação SM/USUM](https://bulbapedia.bulbagarden.net/wiki/Alola_Route_15). SM tem um canteiro na ilha central; USUM usa o mesmo local para a Associação de Surf. Foi desenhada só a versão USUM. A costa oriental é rochosa e não cria atalho a pé entre as praias.

| Âncora visual | Destino | Estado |
|---|---|---|
| Sudeste (38,39) | Tapu Village (6007) | Entrada do original; sem transfer. |
| Norte (14,0) | Rota 16 (6025) | Saída depois do desembarque; sem transfer. |
| Leste (43,29) | Aether House (6067) | Escadaria e fachada somente. |
| Ilha central (19,25) | Associação de Surf | Exterior USUM; sem porta ativa. |
| Praia sudeste (34,31) | Embarque | Referência para Sharpedo Jet no original; não programado. |
| Praia norte (17,7) | Desembarque | Liga visualmente à Rota 16; sem conexão executável. |

Verificação local: três camadas de 2.304 células, costa sul acessível de Tapu e praia norte ligada à saída para a Rota 16. Canal conecta as duas praias na geometria; não há conexão seca entre elas nem com a ilha central. Isto não testa colisão, quebra de rochas, obtenção de Sharpedo, nem progressão no motor. Fonte apenas no comparativo. PNG limpo 1.536 × 1.536, 32 px/tile.

SHA-256 matriz: d9cd72af35bef4c772e0e0d51179b66a22ca4783c39f676b338682a6bd771719.
SHA-256 PNG limpo: 1f2a5e31caffd2abb7d10ef35fca2cbba8551866c5aa21394a40fee678063b61.

Gabriel aprovou a v01 em 10/12/2026. PNG regenerado idêntico à prévia. Somente revisão visual; sem teste do motor nem integração.

Reprodução: `python render_approved.py map6024_usum_v01.json OUTSIDE.png SEA.png rota15.png`.

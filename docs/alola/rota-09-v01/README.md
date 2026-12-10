# Rota 9 de Akala — MapID 6018 — v01 USUM aprovada

Base qa/mapid-alola-campaign-unified@85ae3016c4f80797b4cc1ab4b0c9b02a0e3ee9a4. O 6018 é o ID reservado à rota no registro e catálogo. 36 × 28 é a dimensão desta prévia, não de um mapa instalado. O estudo anterior com Hoenn fica como histórico.
Referências: [esquema de Ultra Sun/Ultra Moon](https://pente.koro-pokemon.com/usum/map-route-9.shtml), [descrição e conexões](https://bulbapedia.bulbagarden.net/wiki/Alola_Route_9) e [caminho saindo do túnel em USUM](https://www.thonky.com/pokemon-ultra-sun-ultra-moon/digletts-tunnel). Pixels das referências só no painel de comparação, não na matriz. O encontro de Ditto no posto é específico de USUM; nenhum evento foi desenhado como funcional.

O túnel desemboca no caminho costeiro, o posto fica próximo, a curva separa Konikoni de Memorial Hill, e o ramal de pesca chega à orla sul. As bordas usam peças autênticas de Kanto em curvas e quinas da areia. Não há capim de encontros nem nova costa do lado do túnel.

| Marco visual | Alvo | Estado |
|---|---|---|
| Nordeste (35,3) | Diglett's Tunnel 6050 | Original; não foi montado nesta revisão. |
| Oeste (4,10) | Konikoni City 6005 | Original; sem transfer implementado. |
| Sudeste (23,25) | Memorial Hill 6051 | Original; sem transfer implementado. |
| Posto (24,7) | Fachada do posto | Visual; nenhum MapID novo, interior, Ditto ou prêmio. |
| Orla sul (11,24) | Mesmo mapa / pesca | Visual; sem ativar pesca, Surf, item ou encontro. |

PNG limpo 1152 × 896; SHA-256 `f201ef8a163ddd091f6c4b27e3d1d433c278f61b05a3538d4d8e68ece9be0ed9`. Matriz SHA-256 `105c535506d604295ca077e0e94b2b65d8455401498807f5c2561a9db3ce6cb3`. Checagem local: 1.008 tiles em cada camada, trilha visual unindo os três acessos, posto e orla sem atravessar água. Não é teste de motor ou campanha.
Gabriel aprovou esta v01 exata em 10/12/2026. O [renderizador](./render_approved.py) reproduz o PNG aprovado byte a byte com a [matriz](./map6018_usum_v01.json) e as folhas Kanto já existentes. Sem arquivo de jogo alterado, teste de motor ou integração na campanha.

Reprodução: `python render_approved.py map6018_usum_v01.json /caminho/Outside.png /caminho/Sea.png rota09.png`.

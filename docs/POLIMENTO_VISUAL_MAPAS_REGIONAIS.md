# Roadmap: polimento visual de mapas regionais

Registrado em 05/12/2026. **Status: planejado, para depois do percurso jogável.** Esta etapa não atrasa a programação atual nem conta como mapa jogável por si só. Liberar o polimento por lote assim que o percurso, as passagens e os eventos daquele lote estiverem validados no motor.

## Primeiro lote: as quatro rotas das prévias

| Região | Mapa | Foco do polimento |
| --- | --- | --- |
| Kalos | Rota 1 (5003), Vaniville–Aquacorde | Traçado curto e legível, bordas de bosque menos repetitivas, acessos reconhecíveis; manter a escala pequena se couber no fluxo. |
| Alola | Rota 1 (6010), subida para Iki | Suavizar a divisão entre encosta e costa, variar a vegetação e dar clareza à escada sem alterar a passagem. |
| Galar | Rota 1 (7011), Postwick–Wedgehurst | Variar sebes e cercas, destacar o caminho e os campos de grama sem confundir passabilidade ou alterar encontros. |
| Paldea | Poco Path (8028), corredor inicial de Cabo Poco | Polir o recorte costeiro, os desníveis e a leitura do farol; distinguir os caminhos abertos das bordas fechadas. |

Os IDs acima identificam os desenhos que já existem; não são novas reservas. Em seguida, ampliar por região às rotas e cidades do caminho principal que já estiverem estáveis. Priorizar os trechos mais vistos e as transições em que a direção não fica clara.

## O que muda, e o que não muda

- Manter a identidade visual de Kanto e a geografia reconhecível de cada região. Revisar variação de vegetação, bordas, enquadramento, marcos e continuidade visual entre mapas. Usar como referência o jogo de origem, sem importar geometria nem redistribuir pacotes de terceiros.
- Não mudar IDs, colisões, conexões, coordenadas de transferências, encontros ou eventos numa rodada apenas visual. Se o desenho exigir mudança de jogabilidade, abrir uma etapa separada e testá-la antes.
- Não inventar novos interiores ou casas de NPCs sem função narrativa, item ou evento.

## Critério para fechar a etapa

1. Guardar uma prévia de antes e outra de depois no mesmo enquadramento; conferir escala, contraste, repetição, camadas e leitura das entradas.
2. Comparar IDs, colisões, eventos, encontros e transferências com o mapa validado. Repetir um percurso de ida e volta no Windows descartável em teste agendado, sem saves pessoais nem Codex. Não reabrir trabalho de Android nesta etapa.
3. Registrar revisão, mapa e teste. Manter **polimento visual** separado de **programação**, **mapas jogáveis** e **validação no jogo**.

## Roadmaps regionais

- [Kalos](KALOS_ROADMAP_CODEX_100_JOGAVEL_WINDOWS_ANDROID.md)
- [Alola](ALOLA_ROADMAP_CODEX_100_JOGAVEL_WINDOWS_ANDROID.md)
- [Galar](GALAR_ROADMAP_CODEX_100_JOGAVEL_WINDOWS_ANDROID.md)
- [Paldea](PALDEA_ROADMAP_CODEX_100_JOGAVEL_WINDOWS_ANDROID.md)

## Johto: revisão estrutural e visual separada

A revisão de Johto é mais ampla que polir uma rota: passar por toda a região,
com prioridade para interiores funcionais. O [roadmap de Johto](JOHTO_ROADMAP_CODEX_100_JOGAVEL_WINDOWS_ANDROID.md#revisão-dos-mapas-de-johto-interiores-primeiro)
lista o inventário, o piloto, os lotes de interiores e exteriores, e a medição
separada. Não iniciar redesenho em massa nem contabilizar esta documentação
como mapas revisados.

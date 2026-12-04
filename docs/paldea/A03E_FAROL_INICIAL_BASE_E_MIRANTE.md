# A03e · Farol inicial: base e mirante em desenho original

O Farol inicial de Poco Path tem a reserva **8030**. O recorte materializa em memória um mapa do **exterior** de 30 × 28 células, não um interior ou teleporte. A faixa de caminho, o prédio em relevo, a escada até o mirante e a saída para a estrada de Los Platos são preservados como relações espaciais, não como coordenadas copiadas do 3D. A [captura direta do roteiro](https://www.youtube.com/watch?v=xFi5NwtSSwM) e a [captura da fachada](https://daynglsgameguides.com/wp-content/uploads/2022/11/poco-1.png) orientam a aproximação ao farol. O [registro da sequência](https://marriland.com/scarlet-violet/walkthrough/the-academy/inlet-grotto/) distingue a cena de Arven aos pés do farol e a conversa com Nemona no alto. O [registro do mirante](https://www.gamerguides.com/pokemon-scarlet-and-violet/guide/beginning-walkthrough/walkthrough/inlet-grotto-and-poco-path-lighthouse) confirma a vista para o norte e que se volta pela escada à trilha. Nada dessas imagens é incorporado ao projeto.

Usa os tiles existentes de Kanto, incluindo as pedras, o piso e o motivo já revisado na paleta do projeto. O compilador de QA só aceita a identidade e as tabelas autenticadas da paleta Kanto; não fixa por suposição o número do tileset. A base tem trilha, laje costeira, fachada selada, pose frontal para uma cena futura e volta por trás do prédio. O mirante é um segundo componente isolado no mesmo mapa, com piso próprio e pose de olhar para o norte; a diferença de altura não vira uma rampa jogável inexistente. A porta da gruta continua tratada no seu próprio recorte em Poco Path: **não** há entrada direta Grotto→Farol.

| Posição funcional | Aproximação proposta | Limiar selado |
| --- | --- | --- |
| Volta à trilha de Poco Path (8028) | (8,26) | (8,27) |
| Futuro caminho para Área Sul 1 (8012) | (8,12) | (8,11) |
| Fachada/laboratório | (19,21) | (19,20) |
| Pé da escada | (23,20) | (23,19) |
| Topo da escada | (16,6) | (16,7) |

As negativas verificam intrusão em outra reserva, conexão falsa com a gruta, remoção de cada barreira, atalho para o mirante e camada gráfica que pareça abrir um limiar. O único payload é `Map8030` e uma cópia do índice em memória, preservando as linhas já montadas de A04r. **Zero eventos, diálogos, batalhas, voos, warps, equipamentos, recompensa ou escrita**. O teste padrão usa máscaras sintéticas; a prova com a paleta Kanto autenticada pode ser repetida com `BLUE_PALDEA_FRLG_ROOT` apontando para a extração autorizada. Não é Game.exe e não instala nem muda a métrica de portões até prova real.

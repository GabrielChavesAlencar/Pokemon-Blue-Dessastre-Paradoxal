# Paldea MapID — ponto de integração QA (15/12/2026)

Este é um inventário de integração, não um instalador. Cada prova refere-se ao seu próprio candidato descartável. O verde do GitHub Actions não prova que as duas plataformas executam a campanha inteira.

## O que já está comprovado por recorte

| Recorte | Programação e montagem de teste | Em jogo |
|---|---|---|
| Ginásios | 8 de 8 provas e líderes implementados em fontes QA; seus mapas e condições passaram separados. | Windows: 1/8 (Katy). Android: 0/8. |
| Liga e final da campanha-base | [Liga e estrada oeste](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49624441458); [atores reunidos em Mesagoza](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49622239782); [fim da Área Zero e retorno](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49620810537). Cada fechamento requer os eventos próprios. | Nenhuma campanha completa comprovada. |
| Titãs e Equipe Star | 5 Titãs programados e 5 de 5 acampamentos locais montados. Partes da malha de acesso ainda estão fechadas; montagem local não equivale a acesso contínuo. | Nenhum novo teste cruzando a campanha. |
| Kitakami | [Cinco ligações locais do final](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49622923066), sem dispensar as batalhas ou a captura real. | Não comprovado de ponta a ponta. |
| Blueberry e Profundezas | [Costa/quiz/duelo da Lacey](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49626521443) fisicamente vinculados; duelo depende de quatro arquivos originais verificados. [Elevador](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49630057626) e [Câmara de Terapagos](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49631593629) montados em partes distintas; não há trajeto completo entre eles. [Kieran e Terapagos](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49626320262) passam em código. | Não comprovado de ponta a ponta. |
| Encontros por caminhada | [Savana, Cânions e Polar](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49631761360): 108 pontos de recortes certificados; [Asado e Província Sul 2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49634113954): 73. Não representam todos os espaços nem toda a distribuição original. | Zero testes de encontros nesses recortes no Windows/Android. |

## Ordem de integração

1. Usar os bytes exatos, antes e depois de cada recorte, e não simplesmente copiar todos os arquivos da última pasta. Verificar IDs MapID, tamanho e ordem das tabelas, dependências de scripts, pisos e condições de ida e volta.
2. Resolver acessos ainda fechados (especialmente corredores entre setores da DLC e acessos de campanha a pontos locais), com caminho contínuo autêntico, piso permitido pelo terreno e capacidade conquistada. Não criar teleporte substituto para um acesso inexistente, nem fingir vitória/captura.
3. Ativar música/vitória e gráficos originais apenas após comprovar os arquivos respectivos. Proteger escolhas de silêncio/sons próprios e não recorrer a outra região.
4. Compor todas as frentes num candidato único. As entradas de Novo Jogo e a ida e volta pelo Agente Regional devem funcionar sem substituição de Kanto ou das outras regiões. Validar preservação de itens, insígnias, estado de missão e dados de save em cópia descartável.
5. Só depois da montagem, testar regiões, Pokémon iniciais, Liga, Titãs, Star, as duas DLCs e o epílogo separado no Windows e no JoiPlay. Preparação Android dos 11 mapas iniciais não significa campanha completa ou instalação. Não promover instalador que ainda tenha dependências ou caminhos fechados.

## Ações exatas

- [Liga e estrada oeste](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49624441458)
- [Montagem reunida de Mesagoza](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49622239782)
- [Fim de Kitakami](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49622923066)
- [Liga Blueberry e Terapagos em código](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49626320262)
- [Entrada das Profundezas](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49630057626)
- [Câmara local de Terapagos](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49631593629)
- [Recortes de Savana, Cânions e Polar](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49631761360)
- [Recortes de Asado e Província Sul 2](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/49634113954)

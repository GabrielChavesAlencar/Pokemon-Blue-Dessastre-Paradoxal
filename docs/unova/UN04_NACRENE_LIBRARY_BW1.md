# UN04: Nacrene, N e Lenora (Black/White 1)
 
## Base verificável
- [Roteiro de Black/White em Nacrene](https://bulbapedia.bulbagarden.net/wiki/Appendix:Black_and_White_walkthrough/Section_3): Cheren introduz a cidade; N confronta o jogador em frente ao museu; Hawes apresenta o museu; o ginásio funciona como biblioteca. A escada revelada pela última estante leva à sala de Lenora. Não aloque MapID de porão antes de consultar o registro.
- [Treinadores localizados em Nacrene](https://www.serebii.net/pokearth/unova/nacrenecity.shtml): N usa Pidove, Tympole e Timburr, todos machos, Lv.13, sem item (Big Pecks, Swift Swim e Guts). Não misturar com o N de Accumula. [Valores de Lenora no segundo ginásio](https://www.serebii.net/blackwhite/gyms.shtml): Herdier fêmea Lv.18/Intimidate e Watchog fêmea Lv.20/Illuminate, sem item; Basic Badge e TM67 Retaliate. Não converter para o sistema moderno de TMs sem verificar o catálogo do projeto.
- As pistas seguem livro introdutório à esquerda, biologia de Patrat, locomotiva, doces/poffin e biologia de Tepig. Os pontos e a redação são adaptações novas; preserve a lógica da estante móvel/escada, não trate a geometria de teste como estante funcionando. Carter Patrat 17, Satomi Herdier 17 e Lydia três Lillipup 15; ataques e decisões ficam em gate próprio.
- O roubo da caveira acontece depois da vitória de Lenora, na fachada. O trecho inicial de Pinwheel pode existir antes em BW1; não confundir a área externa com o acesso do episódio de perseguição. A saída de Pinwheel continua fechada apenas nos cenários descartáveis atuais.
- A conferência de fonte bloqueia pular etapas e avançar após derrota. Não monta NPCs, portas, batalha, puzzle, porão ou recompensas; nada instalado na campanha.

## Resultados de QA
- [Windows 47697767636](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47697767636), job 146234593051, `2a29bf9`: quatro travessias reais, fachada ↔ museu ↔ biblioteca/replica do ginásio e retorno; 20 passos em cada sentido dentro do ginásio, 207 mapas originais intactos e nenhum save. Rota 3 e Pinwheel não abrem neste recorte; nenhuma batalha ou estante programada.
- [Ubuntu 47697908405](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47697908405), job 146235040736, `5d2f234`: cinco pistas e 13 passos ordenados em fonte, nenhum dado de jogo montado.
- Próximo ensaio testa o N da fachada em Nacrene separadamente. A prova de vitória não implica liberar o museu na campanha.

- [Windows 47698040080](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47698040080), job 146235450760, `3db83cf`: N da fachada com os três Pokémon BW1 verificados, derrota/revanche efetivas, três bloqueios, marca sem repetição após serialização em memória, sem abrir museu, Rota 3 ou Pinwheel nesse ensaio. A cadeia anterior foi preparada somente no perfil descartável.

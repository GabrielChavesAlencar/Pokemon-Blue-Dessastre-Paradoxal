# K06 · Torre, Ginásio e Insígnia Rumble: prova de fonte

[GitHub Actions 47312518514](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47312518514) · [revisão testada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/4e9304de565a5c81b679d4dd9439a930da8b45b3)

- **Torre:** conversar com Gurkinn ou Korrina não abre o Ginásio. A vitória contra o rival vai para o registro local e é necessária para entrar. O teste verificou oito combinações (três iniciais ou equipe visitante, combinados com Calem/Serena); nenhum substituiu a equipe de origem.
- **Ginásio:** os quatro patinadores são distintos, valem uma vez e são necessários para abrir a arena. Vitória contra a líder concede RUMBLE só em Kalos, sem alterar as insígnias nativas. Derrota não avança.
- **Correção:** a TM98 só sai com Power-Up Punch, insígnia local e recibo da vitória, em contato com a Korrina da arena (**evento 1501 em 9,4**). A recompensa exige aumento exato de uma unidade na bolsa. Uma tentativa falsa, cheia, longe do evento ou reentrante não duplica nem registra o item. O vínculo é confrontado com o gerador de eventos de Shalour.

Resultado de batalha, bolsa, interface e posições são modelados; funções reais de progressão e registro foram usadas. Este recorte não valida Mega Evolução, troca/devolução da equipe temporária, o terraço, novo save, montagem integrada ou liberação de Surf. Nenhum mapa passa a ser contado como jogável por este teste.

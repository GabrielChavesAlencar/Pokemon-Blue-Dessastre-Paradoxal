# Laverre: Praça da Árvore e Centro Pokémon (QA nativo Windows)

A sonda local descartável usa `kalos_laverre_services.py`
(`f3fc07a84f39bc0cabecaa6498db06549b424e5a`) e `KalosLaverreServices.rb`
(`29416925f5261e69ac4967ab5ee8d48683004ce0`). Começa no ponto de chegada
da [praça sul já comprovada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46814769024),
sem reproduzir lutas, recompensas ou recibos facultativos. Usa três mapas:
praça sul original adaptada pelo autor, Praça da Árvore e Centro Pokémon.
Nenhuma porta é inventada. Não monta o Clube ou outros bairros.

O jogador de teste carrega um Chespin com HP e PP reduzidos e paralisia.
Anda pela passagem norte, atravessa o distrito e entra pelo portão
original do Centro. A enfermeira 3201 usa o callback autoral protegido
pela prontidão local. A recusa conserva HP, status e PP; a confirmação
aciona `$player.heal_party` original, recuperando HP e PP ao máximo e
limpando o status, sem alterar o restante do progresso, a bolsa ou o
dinheiro. A volta usa as portas originais. Loja, PC e outros NPCs
não são acionados; sem Gengarite, Clube, ginásio, fábrica ou publicação.

Marcador:
`KALOS_WINDOWS_LAVERRE_CENTER_NATIVE_OK:PLAZA_DISTRICT_CLINIC_DECLINE_REAL_FULL_HEAL_RETURN`.

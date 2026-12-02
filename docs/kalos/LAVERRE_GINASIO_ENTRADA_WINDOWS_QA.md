# Laverre: entrada original do ginásio (QA nativo Windows)

Teste descartável de dois mapas autorais: Praça da Árvore e vestíbulo.
Fontes `kalos_laverre_gym.py` (`2504f81943220368c2b4d71683156f4df958fe5d`)
e `KalosLaverreGym.rb` (`7139bba376e9165a4a231237863d99bf0814c45f`).
Parte do ponto de chegada à Praça da Árvore da
[prova do Centro](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46817133285).
Os eventos de serviço presentes no mapa têm seus próprios requisitos;
não são acionados.

O jogador chega à porta 4 em `(17,5)`. Mesmo com a transmissão e os
quatro resultados anteriores do quiz, a porta deve negar sem Clemont.
A sonda só então restaura os dois valores exatos do [duelo anterior](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46807361904):
vitória de Clemont e a Insígnia Voltage regional, sem batalha, item ou
pagamento. A mesma porta transfere para o vestíbulo `(10,14)`. O
guia 3301 original explica as duas alas, os dois selos e a porta de
Valerie. Volta pela porta original. As alas, os selos e a arena não
são montados, nenhum treinador é enfrentado e nenhuma insígnia nova é
concedida. Sem fábrica, produção ou publicação.

Marcador:
`KALOS_WINDOWS_LAVERRE_GYM_ENTRY_NATIVE_OK:POWER_ONLY_DENIED_VOLTAGE_RECEIPT_NATIVE_GUIDE_RETURN`.

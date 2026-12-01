# Viola: antes e depois da política de ginásio no motor

No [teste do produto atual](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46596117213),
Viola carregou o time correto dos PBS, mas a equipe efetiva foi Masquerain
e Vivillon (ambos nível 70). A luta verdadeira derrotou ambos, concedeu Bug
uma vez e recusou a TM83 de Bulldoze. Esse teste continua sendo executado
sem os fontes novos.

O passo A/B reutiliza o mapa/PBS do primeiro ensaio, os hashes da mesma
receita oficial e a compilação inicial. Em outra cópia Windows, só os
arquivos instalados `Story.rb` e `Campaign.rb` recebem as versões autorais
de [classificação de ginásio](./GINASIOS_CLASSIFICACAO_IDS_AUTORAIS.md),
com hashes anterior e novo obrigatórios. Confere que os outros arquivos
Ruby e metadados de plugins continuam iguais. Invalida apenas o cache da
cópia para que o PluginManager nativo realmente recompile esses fontes.
A prova lê o cache reconstruído, compara os dois fontes descomprimidos
e exige os métodos carregados pelo plugin real, não um mock.

A mesma ação de Viola deve agora carregar Surskit e Vivillon, manter
o escalonamento nativo de nível 70, derrotar ambos com dano do motor,
conceder Bug só uma vez e manter a recusa da TM83 de Bulldoze. Full Power
continua sem isenção do primeiro combate. O teste Ruby separado confirma
os oito tipos autorais, rivais/treinadores e outras regiões.
Aceite do motor: `KALOS_VIOLA_GYM_POLICY_NATIVE_OK:AUTHORED_SPECIES_BUG_ONCE_TM83_UNCHANGED`.
A automação da interface, os níveis altos do Pikachu de teste e o mapa
descartável não são prova de equilíbrio nem de campanha instalável.

Seguem sem alterações o instalador, a equipe em PBS, a TM83 compartilhada,
IDs, publicação, Android e saves. O [plano de identidade de Infestation](./VIOLA_ESCALA_E_TM_INFESTATION_PROPOSTA.md)
continua sem atribuir ou cadastrar um item.

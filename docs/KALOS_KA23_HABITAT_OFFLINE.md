# Kalos KA23.5 — conferência offline de paridade para Habitat

Este adaptador **não** lê o jogo, instala dados, altera mapas/saves, injeta PBS,
atualiza o site nem é carregado por Habitat. Consome exatamente as referências
KA23.1, as rotas/métodos de KA23.3 e as identidades de KA23.4. A saída é JSON
em stdout com estado **por área + método**, sem inventar pesos ou divulgar a
fauna em uma tela. Sem evidência local fornecida, todo caso fica em espera.

O mapeamento de nomes de métodos nativos referencia somente
[`BlueHabitat::METHODS`](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/713de260b47ce666ed5ea999a8c64139c583dd0d/scripts/battle_polish/Habitat.rb)
(blob `3c4d76c8b517ff97567983c460444dae542f7743`): Water, OldRod, GoodRod,
SuperRod, RockSmash. Ter um método na lista não comprova que uma área específica
o suporta. Andar, cores de flores, areia, cavernas sem subárea definida,
presentes, estáticos e demais especiais não entram nessa equivalência.

## Entrada separada, ainda não disponível

O operador precisa fornecer os CSVs de referência já fixados no catálogo
KA23.1. Para uma comparação local, também precisa de dois PBS **locais,
autorizados e da mesma base**, e de uma captura separada de dados tabelados com:

- `schema: 1`; `region: "KALOS"`; `purpose: "DETACHED_KALOS_ENCOUNTER_SNAPSHOT"`;
  `catalog_commit` como no KA23.1; `authorized_base_sha256` com hash da base;
  `species_pbs_sha256` com hashes de `pokemon` e `pokemon_forms`. O adaptador
  compara os dois hashes dos PBS lidos. O hash da base e os anexos fornecidos
  descrevem evidências externas: seu conteúdo não é lido ou autenticado aqui.
- `tables` com no máximo uma linha para cada
  `source_location, source_area_id, source_method`, e também no máximo uma para
  cada `map_symbol, native_method`; `source_area_id` é a chave textual do
  catálogo externo, **não** MapID. Uma tabela tem `edition` explicitamente
  `"x"` ou `"y"`, revisão `terrain_and_trigger_evidence:
  "REVIEWED_EXACT_ON_THIS_BASE"`, `terrain_attachment_sha256` e `slots`.
  Cada slot traz `symbol, form, min_level, max_level, native_weight` dos dados
  reais, antes dos modificadores dinâmicos. Use apenas símbolos já confirmados.
- `species_bindings`: associações revisadas para espécies ordinárias sem
  FormName nem formas alternativas, com `symbol, form: 0, expected_name` e
  Name local exatamente correspondente; por desenho, `expected_name.casefold()`
  tem de coincidir com a identidade no catálogo. Sem associação explícita,
  nomes ambíguos, nomes localizados ou qualquer forma não comprovada ficam
  pendentes. Variantes e aliases excepcionais exigem a equivalência pinada
  KA23.4 e o mesmo símbolo, índice e rótulo exatos no PBS autorizado.

A conferência só compara uma edição, por proporções exatas, slots com
espécie/forma/faixa e soma original da edição. Não usa taxas da prévia e não
instala a união 50:50 do catálogo. Não infere taxa geral de geração, alterações
de nível, efeitos de itens, iscas ou outros modificadores dinâmicos.

O estado máximo do adaptador é `DETACHED_PARITY_ONLY`. Ele não habilita uma
entrada no Habitat: o jogo precisa decidir região/método ativos, mapa visitado,
versão ativa, visto/capturado e scaling nativo. O site não deve expor esta saída
como distribuição do Blue. Não há captura de dados da base nem prova em jogo
neste lote.

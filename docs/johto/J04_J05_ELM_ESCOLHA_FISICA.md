# J04/J05 · Laboratório de Elm e escolha física do inicial

O menu Novo Jogo deve escolher **só a região**. O inicial de Johto é escolhido no
laboratório Blue-autoral de New Bark: conversar com Elm, interagir com uma das
três Poké Bolas e receber Chikorita/Cyndaquil/Totodile uma vez. Nada de conceder
um inicial no menu, disparar os callbacks sem ator, abrir porta falsa ou marcar
a história como concluída.

## O que existe

- [Gerador autoral fixado](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/5e2618daf3cdaf729ef1b6666cb4ee3d01c15fdf/qa/unified_campaign/johto_author_new_bark.py)
  reproduz os interiores de New Bark a partir da fonte Aenaon e de Decades
  `ff6091b23603b3298ad72a7584b02a51e1d01c0e`. Usa o objeto do mapa 032 de
  Decades só como molde: todas as células e eventos internos são substituídos
  pelo projeto Blue-autoral. O laboratório 20×16 não é o aeroporto doador
  nem um mapa defeituoso a se adivinhar. O gerador antigo 676 documenta o
  hash da cópia privada. O mesmo projeto pode ser regenerado sem pedir envio
  ao usuário, mas o hash do **novo** resultado deve ser aprovado separadamente.
- [Portas e atores autorais](../../data/regions/johto-stage07-warps.json):
  New Bark `(5,21)` → laboratório `(10,11)`, retorno de `(9,12)`
  → New Bark `(5,22)`. [Eventos de história](../../data/regions/johto-stage08-story.json):
  Elm `(10,4)`, sprite `NPC_HGSS_Professor_Elm`; bolas `(7,7),(10,7),(13,7)`
  com `Object_Ball`, callbacks definidos. Os sprites/posições têm de ser
  conferidos no resultado. A ferramenta existente `johto_native_overlay.py`
  valida **apenas warps 201** na abertura; ela não instala esses scripts de
  interação nem comprova os iniciais. Ela usa IDs privados de QA, não IDs
  públicos da faixa 1000–1999.
- [Conferência no GitHub Actions](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47394245138/job/145255400235):
  74 papéis auditados, 0 Elm Lab registrado. No binário real de New Bark
  (1002, 22×48), `(5,21)` e `(5,22)` têm piso seco passável pelo critério
  estático. Isso não identifica a fachada/entrada física no binário composto
  nem garante que a saída não fique obstruída por um ator. Provados 2 contratos
  de porta, 1 Elm e 3 callbacks das bolas; nenhum evento instalado.

## Bloqueios e sequência

1. Revisar no registro central a identidade estável independente do laboratório
   existente Blue-autoral (sem copiar 676 nem inventar um ID neste ramo).
2. Rodar a geração pinada apenas em staging isolado e atestar bytes/arte/sprites,
   ambas as portas verificadas no mapa composto, chegadas sem ativar outra saída
   e circulação da porta a Elm e às três bolas. Usar o hash externo da revisão,
   não um hash autoaprovado no arquivo.
3. Montar, então, Elm e as três interações de ação no laboratório real via o
   contrato J05; o conjunto não concede Pokémon em viagens, após cancelar,
   duas vezes, fora do laboratório ou por simples escolha de região. A guarda
   local de R29 deve impedir sair sem inicial sem bloquear a ida/volta ao laboratório.
4. Só depois testar nativamente no Windows autorizado em sessão descartável
   (nenhum teste iniciado neste lote). Continuar precisa reabrir a mesma escolha,
   sem editar saves preexistentes. Não contar este recibo como jogo pronto.

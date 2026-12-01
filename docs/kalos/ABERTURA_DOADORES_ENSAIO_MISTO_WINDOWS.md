# Doador de Kalos no ensaio misto Windows: verificação somente leitura

O ensaio [46585071706](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46585071706)
reconstruiu a base real Windows (600 mapas, censo 15456447600), uma cópia
mista (677 mapas) e o teste compilador A/B (15456068741). Esses JSONs são
evidência, não contêm os bytes do jogo. O contrato de composição fixado
para identificar a cópia é o recibo 15452362997 de
[46575080308](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46575080308)
e o censo original referenciado por ele, 46569589869. Ambos os hashes
dos JSONs internos estão fixados; não usar o censo posterior como
substituto apenas por ter o mesmo número de mapas.

O leitor `qa/kalos_opening/mixed_donor_compat.py` verifica o MapInfos e
os 677 hashes físicos (600 existentes e os 77 do ensaio), o recibo
e os 182 mapas Kanto, depois usa somente as roles Kanto 5/7
realmente instaladas no candidato. Confere os dois PNGs exteriores/interiores,
os oito PNGs de autotile e as tabelas de passagem, terreno, prioridade
contra os bytes do autor FRLG. Confere em memória os 11 mapas autorais
e seus 20 portais simbólicos com as funções do construtor. Verifica a
presença de um marcador de evento já instalado (placa ou Object ball);
esse marcador não é um contrato de integração de história ou arte final.

## Próxima execução autorizada

O código é do ramo Kalos, e o produtor da cópia é do ramo de campanha
única. Use os fontes Kalos revisados (inclui o ajuste de spawn) na mesma
rodada descartável com estes insumos, sem instalar o pacote.
No teste misto, chamar o leitor **depois** de `apply_attested` e
`same_geometry`, antes de `engine.configure` ou de apagar a pasta
`mixed-native-game`. Se fizer checkout separado do ramo Kalos, execute
o caminho completo do leitor no checkout Kalos que contém seu construtor.
A ferramenta só permite a pasta do runner hosted, e só escreve em stdout:

```powershell
python -B qa/kalos_opening/mixed_donor_compat.py `
  --game $MixedNativeGame `
  --census $PinnedOriginalCensusJson `
  --structural-proof $PinnedStructuralReceiptJson
```

Resultado esperado: `KALOS_OPENING_MIXED_DONOR_COMPATIBILITY_ONLY`.
A verificação local passou com **bytes oficiais dos dois doadores**, 11 mapas,
20 portais, dois tilesets e oito autotiles; um gráfico adulterado foi
recusado. Os SHA dos recibos reais foram confirmados e o leitor recusou
a fonte FRLG isolada como se fosse o mundo misto. Não houve acesso local
aos bytes da instalação mista Windows completa. A aprovação nesta última
depende da rodada hospedada; não representa alocação, instalação,
publicação, runtime, save, menu ou jogabilidade.

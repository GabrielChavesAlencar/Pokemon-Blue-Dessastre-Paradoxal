# Correção de BGM no começo de Sinnoh (MapID Lab Windows)

O estágio geométrico de Sinnoh zerava o nome do áudio e desativava
`autoplay_bgm`. O motor não tinha o que tocar. O adaptador altera apenas o
autoplay e a referência BGM dos mapas listados. Não substitui o BlueMusic
nem muda sons de batalha, ambiência BGS, IDs, eventos, colisão ou saves.

| MapIDs montados | Área | BGM |
| --- | --- | --- |
| 3000–3003 | Quarto, casa, Twinleaf e casa do Barry | Twinleaf Town, dia/noite |
| 3004, 3008, 3009 | Rota 201, Rota 202 e Verity Lakefront | Route 201, dia/noite |
| 3005 | Lake Verity | Lake, uma versão |
| 3006–3007 | Sandgem e laboratório do Professor Rowan | Sandgem Town, dia/noite |

São **10 de 144 mapas montados de Sinnoh**, não uma declaração de que estão
todos conectados ou jogáveis. Os outros 134 mapas, BGS e trilhas de batalha
não foram alterados. A escolha de área segue o piloto privado de Sinnoh
(`scripts/regions/sinnoh_private_visual.py`), sem atribuir temas de outras
cidades para esconder lacunas.

### Origem e limite

- [Pacote oferecido pelo autor dos mapas, PhantomFae](https://eeveeexpo.com/resources/1661/).
  O pacote declara áudio já preparado com loop e credita a biblioteca de ENLS.
- [ENLS's Pre-Looped Music Library](https://www.enls.eu/prelooped/) para os loops;
  créditos de música original a Game Freak/Nintendo. A disponibilização
  do pacote não é, por si só, licença de redistribuição da gravação Nintendo.
- Usa o ZIP já obtido diretamente no fluxo original, em
  `scratch/mapid-sinnoh-sr02/Sinnoh Maps.zip`, SHA-256
  `79a7a4e4d176039daa9d3a2866540ced4daad4c9043a9a82378dae45a60e9e26`.
  Não usa espelhos, Sound Library, download feito pelo adaptador ou
  redistribuição de ZIP/OGG. Só sete membros auditados são extraídos
  localmente na montagem. O patch não contém áudio.
- O `Game_Map` da base Decades 3.0.8 fixada (`Scripts.rxdata`, blob 
  `0b86c9e18e2cfbda692d6d1ce3c3e5bf178f6c35`) resolve as variantes `_n`
  pela verificação nativa de horário/arquivo, inclusive no autoplay e cue.
  Essa inspeção comprova o suporte no código, não a reprodução no PC.

### Integração e prova pendente

No runtime de montagem, depois de preparar as propostas de mapas dos
iniciais e antes de compilar:

```python
delta, receipt = proposal(game, tmp / "mapid-sinnoh-sr02" / "Sinnoh Maps.zip",
                          overlays=physical_overrides)
# Aplicar delta no mesmo commit de montagem descartável.
verify_compiled(runtime, receipt)
```

Os dez RXDATA mantêm a composição anterior, incluindo os eventos físicos;
sete OGG usam prefixo reservado em `Audio/BGM`. A verificação estrutural
pós-compilação confere esses sete arquivos e o autoplay dos dez mapas.

Para marcar reproduzido no Windows, use runtime descartável e partida
sintética: testemunhar o BGM do quarto (3000), a mesma faixa na casa e em
Twinleaf, a troca para Route201 ao caminhar até 3004/3009, e Lake em 3005.
No mínimo registrar a faixa nativa solicitada/resolvida e andamento do
stream; teste de áudio audível fica separado se o runner usar backend
nulo ou não expuser o áudio. Não marcar Android ou as demais áreas como
validadas com esta prova.

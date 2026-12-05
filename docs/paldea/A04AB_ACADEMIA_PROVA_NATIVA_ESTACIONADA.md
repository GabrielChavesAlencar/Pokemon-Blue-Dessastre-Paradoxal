# A04ab · Mesagoza ↔ Academia, prova Windows estacionada

Somente o ramo fechado `qa/mapid-paldea-a04ab-academy-native`; nenhum fluxo Windows ativo.
O ramo mantém o A04z [já aprovado](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47487691178)
como cadeia de entrada e o [itinerário estático A04aa](A04AA_MESAGOZA_ACADEMIA_ITINERARIO_FECHADO.md)
como verificação. A porta só é armada temporariamente no mesmo perfil descartável
depois do confronto de Nemona e da chegada real de A04z. Ambos os resultados
(volta da vitória e perda verdadeira sem blackout) seguem idênticos ao teste anterior.

| Lado | Aproximação e passo real | Recepção orientada para longe do próprio acionador |
| --- | --- | --- |
| Cidade | 8002 (26,9) → (26,8) ao norte | 8031 (15,22), norte |
| Saguão | 8031 (15,22) → (15,23) ao sul | 8002 (26,9), sul |

A geometria e as posições são as do A04y/A04aa; a posição na execução do motor
ainda **não** foi testada. Evento 302, sem sprite, com página fria inerte e
Player Touch nativo protegido; o comando de transferência só vale na pose
dona da porta e derruba apenas a barreira em memória. Recoloca parede e
remove o interruptor D antes de transferir. Sem comprimentos de espera além
das condições físicas, sem desbloqueio por simples leitura de save/partida,
nenhum evento de recepção/aula/Clavell/Caça. Escadas internas, oeste e leste de
Mesagoza continuam fechados, e o sul é fechado novamente ao sair do caso A04z.
Time, bolsa, dinheiro, insígnias, respawn e pasta de saves devem permanecer íntegros.

Usa o Museu de Pewter do próprio Kanto, fonte Map29 → candidato Map300, como
âncora da paleta do saguão no pacote **descartável**. Exige arte e três tabelas
com os hashes do A04x, além do nome e da ausência de autotiles desse interior;
não copia uma nova paleta nem remenda uma versão divergente. O recibo também
protege os 385 mapas anteriores, o índice original e o grafo. A fonte foi
revalidada em cópia lógica in-memory com o arquivo FRLG autenticado, não no
Map300 compilado do GitHub. Se o Map300 compilado falhar nessa conferência,
não liberar o teste nem aceitar outra arte sem provar a origem.

**Execução futura, somente quando o controlador liberar Windows:** copiar
`qa/mapid_lab/paldea_a04ab_academy_native_workflow_draft.yml` para
`.github/workflows/mapid-lab-paldea-a04ab-academy-native.yml` no ramo exato.
Não executar o workflow de produção nem usar Codex/PC/saves reais. O comando
depois da preparação e de verificar o renderizador é:

```powershell
python qa/mapid_lab/paldea_nemona_fight_native.py --mesagoza-academy-only .blue-work/kanto-mapid-reindexed-178 "$env:RUNNER_TEMP/blue-paldea-nemona-fight-kanto.json" "$env:RUNNER_TEMP/blue-paldea-nemona-fight-mesa" "$env:RUNNER_TEMP/blue-paldea-a04ab-academy-native.json"
```

Exigir `MAPID_PALDEA_A04AB_ACADEMY_NATIVE_TWO_WAY_NO_SCENE_OK`, dois recibos de
**92 passos físicos** cada, duas travessias da porta e três recusas frias por
caso, além dos recibos A04z. Somente JSON de prova, sem publicação.
A04 não fecha sem respawn seguro e laterais no gate correto; A05 ainda exige
a cena real da escola e seus donos. Sem novas reservas: **12/88** terrenos-fonte,
**2/20** fases aceitas.

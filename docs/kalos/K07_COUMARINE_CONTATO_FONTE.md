# K07 · contatos físicos de Coumarine

**Escopo:** estado fonte, sem montar os mapas, sem repetir a prova Windows de Ramos ou abrir R12. O callback de rival, as duas travas e Ramos antes aceitavam uma chamada sem contato físico, inclusive se a confirmação ou o combate voltassem para um mapa/ator diferente. A correção usa os [IDs altos da revisão MapID pinada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/blob/b6315916340adb316231dd5329596bcc50d4bfe5/qa/mapid_lab/kalos_lab_candidate.json) e os eventos do [gerador autoral](../../scripts/regions/kalos_coumarine_gym.py):

- Rival: Bairro Alto **5037**, evento **2101** em **27,10**.
- Treliça: ginásio **5056**, oeste **2106** em **6,4**, leste **2107** em **23,4**.
- Ramos: Copa **5039**, evento **2101** em **12,5** (o mesmo número do rival, mas não o mesmo evento ou mapa).

Perfis antigos abaixo de 1.000 mantêm aliases: ainda exigem o evento autoral exato daquele mapa, sem exigência de um número alto inexistente. O teste diferencia objeto real de cópia, portal de outro papel e evento movido, revalida após a introdução e o combate, e recusa resultado não inteiro. Duas travas abrem a copa após rival, **sem** tornar Chaise/Twiggy obrigatórios. Ramos concede só PLANT local; a TM86 de Grass Knot pode ser retomada no contato correto, uma vez e sem revanche, se faltou espaço ou o diálogo mudou o contexto.

Nada disso demonstra Surf, a entrada por R12, integração com outros IDs, nem mudança nos índices, saves ou publicação.

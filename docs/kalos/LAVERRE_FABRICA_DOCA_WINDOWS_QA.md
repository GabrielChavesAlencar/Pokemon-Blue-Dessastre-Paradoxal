# Kalos · Doca da Fábrica (QA Windows isolado)

Base exata: `e3c3db4adec08134b1606a24b35ae76b70d81d19`. Pré-requisito: [entrada original da produção verificada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46831291762). O perfil sintético restaura os recibos já comprovados até Valerie/Fairy e a prontidão local da fábrica; não repete essas vitórias. O percurso anda fisicamente do pátio à produção e volta, por duas portas da autoria. A zona do escritório não entra no lote.

O painel #3405 informa 0/4. De (6,16), a interação real no evento #3401 chama `BlueKalosBallFactory.battle(:dock)` sem modificar a autoria. Apenas Doca é compilado do PBS regional original: Toxicroak nível 37, um nocaute no Game.exe Windows, pagamento de ₽1.480 uma vez e somente `kalos_factory_dock_won`. Repetir a interação deve produzir a resposta original do posto neutralizado, sem revanche nem pagamento. O painel então informa 1/4; a condição original mantém o escritório fechado. Caminho físico de volta ao pátio e remoção das marcas descartáveis.

Movimento, nocaute, recompensa em dinheiro, progresso e retorno só contam com recibo nativo. Sem outros recrutas, escritório, restauração da fábrica, publicações ou saves reais. O teste usa um Mewtwo nível 100 no perfil de QA para exercer a batalha, não para medir balanceamento.

Marcador esperado: `KALOS_WINDOWS_LAVERRE_FACTORY_DOCK_NATIVE_OK:REAL_DOCA_TOXICROAK_KO_1480_ONCE_PANEL_ONE_OF_FOUR_OFFICE_CLOSED_RETURN`.

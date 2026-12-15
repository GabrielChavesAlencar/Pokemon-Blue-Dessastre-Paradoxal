# HS17 — Sessão unificada de QA (não ativada)

`BlueCampaignSession` passa uma única instância da campanha aos encontros por passo, NPCs, recompensas, expedições, montarias, Nobres, capturas, lutas de clímax, lagos e áudio. Regigigas envolve o handler de capturas por último: uma captura não deve contornar a porta. A sessão aceita a progressão adotada do prólogo ou um estado de QA restaurado, não ambos.

Não há execução automática. Para instalar os ganchos, o futuro host deve abrir uma sessão descartável autorizada, com digest da base e sem save pessoal, e demonstrar que o mapa está registrado e pertence a Hisui. A sessão desliga os encaminhamentos ao sair. Os encontros continuam dependendo da grade nativa inspecionada. Sem músicas autorizadas, o roteador retorna ao áudio-base.

`qa_session_pending.json` é a lista de evidências em falta e não é um manifesto de ativação. Até conseguir a faixa central de Hisui, o índice nativo e os callbacks reais, nenhum mapa é instalado. As interfaces de inventário, batalha e cenas ainda precisam dos adaptadores do Blue. Hall of Origin continua pendente de aprovação, geometria e vínculo.

**Estado:** módulos reunidos em código; 66/68 zonas externas no atlas (97,1%), 128/130 etapas com mapa visual aprovado (98,5%), 0/130 no motor e sem testes novos. Próximo: achar a base do Blue compatível e preparar a composição das cenas e dos eventos comuns para essa base, sem inventar MapID.

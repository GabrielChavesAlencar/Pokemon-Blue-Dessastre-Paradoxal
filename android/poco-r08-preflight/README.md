# Rota 8 no Android — pré-voo somente leitura

Diagnóstico isolado do delta Android c79c5bc7. Não altera mapa, escala, enredo, save, instalador ou telefone. Não é correção de jogo nem teste no JoiPlay.

A Rota 8 V2 aprovada divide-se em Alta e Baixa. A sequência de história é Caverna de Conexão → Alta → Ambrette. O acesso à Baixa faz-se pelo lado norte do Aquário de Ambrette. Na Baixa existe caminho seco de 105 passos do desembarque até a saída norte de Cyllage; a regra intencional bloqueia a passagem até derrotar os três encontros Team Flare na Caverna Cintilante e registrar um Jaw/Sail Fossil. Não exige carregar o fóssil depois da restauração. Não existe ligação direta Alta/Baixa. Rock Smash na Baixa fica alcançável pelo leste. Os únicos quadrantes do corredor seco V2 ocupados são os dois pescadores.

```sh
python android/poco-r08-preflight/audit_r08.py
python android/poco-r08-preflight/audit_r08.py --game-root /copia-descartavel/MapID
```

O primeiro comando verifica a fonte no GitHub e espera `R08_NATIVE_PREFLIGHT_BLOCKED` para os materiais ausentes do delta (Alta, Caverna de Conexão, Cyllage e guardião do roteiro). O segundo só lê a pequena lista de arquivos Data, sem tocar no save, e falha se a versão divergir. Com o cabo, copiar somente Map5011, Map5016, Map5025, Map5045, Map5114, Map5115, Tilesets, MapInfos e o guardião KalosCyllage.rb para a cópia descartável, mantendo as pastas Data originais. Não enviar esses arquivos a terceiros. Uma assinatura divergente ou transferência faltando requer diagnóstico, não promoção automática.

Depois, no JoiPlay e só em perfil descartável, verificar Alta de ponta a ponta; Ambrette ↔ Aquário ↔ Baixa; portão de Cyllage fechado antes do fóssil e aberto após o roteiro; retorno de Cyllage e opcional Rock Smash. Se "incompleta" apontar outro lugar, registrar MapID e posição antes de decidir o ajuste. Essas verificações precisam de motor e permanecem pendentes quando apenas o audit está verde.

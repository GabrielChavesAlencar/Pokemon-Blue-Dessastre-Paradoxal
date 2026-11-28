# KA02: recibo da instalação oficial atual

Este workflow monta uma instalação descartável no runner Windows a partir da revisão funcional pública fixada `b8d13e50bb2ae66e784d6ac39a771617d8f07d56` (Celadon + Hoenn H05/H06) e da fonte oficial usada pelo instalador. Não usa arquivos particulares, não muda as outras branches, não executa scripts de eventos para extrair destinos, não sobe o jogo e não publica nada.

A prova de compilação do motor vem do pipeline já usado para a instalação pelas fontes. Depois, o auditor existente em `1937b4f941ab7d84734d21df7e0ce7202b3e751a` (#410) lê o índice, arquivos, referências de evento e conexões do exemplar resultante. Saída pública limitada a hashes, contagens, IDs sob revisão e posições de scripts sanitizadas. Nenhuma alocação automática é possível. A ausência de referência encontrada não prova que há vaga, em especial para plugins, destinos dinâmicos, versões mais recentes e instalações reais de Android.

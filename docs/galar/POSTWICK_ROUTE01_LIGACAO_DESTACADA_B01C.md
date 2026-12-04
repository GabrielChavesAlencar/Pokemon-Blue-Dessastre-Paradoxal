# Galar B01c | ligação destacada Postwick ↔ Rota 1

Sucessora do [contrato inteiro inerte](CORREDOR_ABERTURA_B01C_INERTE.md), com terreno acessível no [Windows para Postwick](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47249464737) e [Windows para Rota 1](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47310352585). **Escopo:** só preparar uma sobreposição destacada. Nenhum workflow Windows ou ligação real nesta entrega.

- Postwick North (7000,25,0) ↔ Rota 1 South (7011,14,25): em duas cópias, substituir uma copa bloqueada de Kanto por piso 490 em cada ponta. Não alterar painéis, eventos, dimensões, paleta, camadas de outros lugares ou mapas originais.
- O detalhe destinado ao compilador, **não montado**, é `7000,North,25,7011,South,14`, um único registro que deverá ser confirmado nos dois sentidos no motor. Os números são as posições de borda, não a diferença −11. O arquivo tem nome separado e não entra no `PBS/`.
- O teste de caminho simula Postwick (25,1) → (25,0) → borda da Rota 1 (14,25) → (14,24), invertendo exatamente o caminho. Não é travessia nativa validada.
- Sete limites não mudam: floresta oeste de Postwick, extremo norte da Rota 1, entram/saem da cidade e da estação (sul/norte de Wedgehurst, fachada vestibular e embarque). Não abrem Wedgehurst, Rota 2, trem, Poké Mart, grama guiada/variantes de história, eventos, viagem regional, Android ou publicação.

## Emitir uma prova destacada

`python qa/mapid_lab/galar_b01c_postwick_route01_seam.py <Lab Kanto imutável> <nova pasta destacada>`

O builder usa só a mesma paleta Kanto existente de Pallet. Falha antes de gravar saída final se qualquer MapID já estiver ligado, arquivo colidir, cap/desenho estiver diferente, piso não for passável ou os hashes do índice/paleta/conexões da entrada mudarem. Só escreve Map7000, Map7011, arquivo de ligação de revisão e recibo em pasta nova. O original fica fora dessa operação e não é usado save.

## Prova futura no Windows, estacionada

Aguardar o slot Windows. Pré-compilar a base oficial em sandbox antes de montar os dois arquivos; capturar hashes dos outros mapas, as tabelas e a paleta. Na cópia temporária, acrescentar exclusivamente as duas entradas de índice e compilar o único registro pelo Essentials; verificar o registro de saída e preservar todo o grafo preexistente. Caminhar em ambos os sentidos sem comando de teleporte, comprovar limites de floresta/norte fechados, sem saves. Retire a sobreposição descartável e comprove que os mapas/índice/grafo da base original continuam intactos; nenhuma alteração em produção. Só essa rodada futura pode marcar travessia nativa do par.

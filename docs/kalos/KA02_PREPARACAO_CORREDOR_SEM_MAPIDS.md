# Kalos: desenho do corredor inicial sem IDs de mapa

Rascunho de produção, independente da auditoria KA02. Serve para preparar o primeiro lote, não para aprovar KA02/KA03, integrar mapas ou ativar Kalos no jogo. Geometria autoral com o visual dos tiles de Kanto já usados no Blue, usando as referências de [KD05](../KALOS_KD05_ATLAS_VISUAL_E_TILES_KANTO.md) para orientar o traçado. Nada de importar mapas, pixels, scripts ou áudio de terceiros.

## Traçado para montar em papel ou em projeto descartável

Os conectores abaixo são simbólicos, não coordenadas ou IDs no jogo. Cada par de bocas deve ter uma área de chegada caminhável e um retorno manual; o tile de chegada não deve acionar imediatamente a transferência inversa.

| Bloco | Forma e pontos de referência | Checagem antes da integração |
| --- | --- | --- |
| Quarto, térreo e Vaniville | Escada liga dois interiores; porta da casa dá na rua, com vagas para cercas, jardins e fachadas; curva da vila encaminha para a única saída do recorte, R01. | Quarto → térreo → rua e volta por todas as transições. A escada e a porta não podem parecer abertas quando estiverem bloqueadas. |
| R01 e Aquacorde | R01 é um trecho curto de terra, com uma entrada de cada vila; em Aquacorde, usar a praça e a fonte como orientação entre chegada, encontro e saída R02. | R01 não vira atalho para R02. Conversar na praça não ocupa o único caminho. Da praça, voltar à R01 não repete a escolha do inicial. |
| R02 e Santalune Forest | Aproximação curta pela trilha; grama e desnível orientam a entrada. Na floresta, separar a trilha principal das pequenas derivações, mantendo visíveis as duas bocas do recorte. | Desde a entrada, é possível voltar sem vencer batalha ou atravessar obstáculo irreversível. Itens em derivações não bloqueiam o percurso. |
| R03 e Santalune | Saída da floresta abre em trecho de grama e curva para a rua principal. Usar o Centro e o Ginásio como marcos distintos, com portas independentes. | Da chegada é possível localizar Centro e Ginásio e voltar a R03. A saída para R04 deve ser visualmente preparada, mas não conta como conexão do primeiro corredor. Nenhuma saída para R22 é ativada neste lote. |

**Conectores do recorte KA01:** quarto ↔ térreo ↔ Vaniville ↔ R01 ↔ Aquacorde ↔ R02 ↔ Santalune Forest ↔ R03 ↔ Santalune ↔ Ginásio; adicionalmente Santalune ↔ Centro. São onze áreas simbólicas e dez pares; portas secundárias, ligações e interiores não listados ficam para lotes próprios.

## Roteiro de aceitação a completar quando houver uma instalação

- **Entrada e saída:** percorrer toda a cadeia nos dois sentidos. Conferir chegada fora do gatilho, espaço de manobra e ausência de laço de transferência. Falhar o teste se um conector leva a outra região, mapa ausente ou tile não caminhável.
- **Progressão:** da casa até o encontro na praça, sem combate obrigatório sem Pokémon apto. Antes da escolha, fechar acessos quando o roteiro exigir com mensagem clara, não com passagem invisível. Depois de escolher o inicial, sair e voltar; não entregar outro inicial nem reiniciar a cena. Entrada como visitante não duplica recompensa.
- **Floresta e cidade:** testar idas e voltas a partir de cada boca, inclusive sem concluir treinadores opcionais. Cura e retorno pelo Centro; derrota no Ginásio e nova tentativa. Vitória entrega a recompensa de Viola uma única vez e não libera uma rota que ainda não existe.
- **Persistência e isolamento:** salvar e reabrir em interior, em área externa e depois da recompensa. Nos testes automatizados, usar apenas saves descartáveis. Comparar arquivos e manifestos das outras regiões antes/depois; qualquer alteração não prevista bloqueia integração.
- **Material e legibilidade:** catalogar por área os tiles já usados no Blue para piso, cercas, grama, água, portas, escadas e marcos. Conferir a procedência de cada componente, sombreamento e leitura; onde faltarem peças, desenhar alternativa própria sem substituir arquivos globais. Não marcar aprovação visual ou nativa nesta preparação.

**Bloqueio preservado:** nenhum ID numérico, MapInfos, PBS, destino de evento, save, código de runtime ou arquivo de jogo é criado ou alterado por este documento. As fases de integração, validação nativa e publicação continuam sujeitas aos gates do roadmap. Os testes manuais do Gabriel no Android não são requisito para continuar a preparação.

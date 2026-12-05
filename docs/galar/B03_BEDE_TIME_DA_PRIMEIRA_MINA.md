# Galar B03 — primeiro time de Bede na mina (fonte)
O rival da sala norte da **primeira Galar Mine 7026**, antes da Rota 4, não é sua versão da Mina nº 2 nem o líder de ginásio. [Registro visual do primeiro combate](https://www.youtube.com/watch?v=3KJcmKTRXD4), [percurso jogado por Marriland](https://marriland.com/sword-shield/walkthrough/grass-badge/galar-mine/) e [referência dos golpes](https://www.serebii.net/swordshield/bede.shtml) distinguem as versões.

- Solosis ♂ 13: Endeavor, Confusion.
- Gothita ♀ 15: Psybeam, Tickle, Pound.
- Hatenna ♀ 16: Confusion, Round, Disarming Voice.
- Sem itens equipados. Nenhuma frase, dinheiro do original, IV, habilidade, evento de produção ou recompensa é inferida. O tipo `BLUE_QA_GALAR_BEDE_MINE` é um namespace da prova, não o ID público do personagem. Os dois PBS são gerados e lidos para prova isolada; não são instalados e o compilador não é chamado.

O retrato exato do rival em combate (não a forma líder nem a animação de mapa) é de **Brumirage**: [permissão original de usar com crédito](https://www.smogon.com/forums/threads/brumi-workshop-commission-open-returning-to-temporary-layoff.3660693/), [crédito e condição de não editar no catálogo](https://play.pokemonshowdown.com/sprites/trainers/), [PNG sem edição](https://play.pokemonshowdown.com/sprites/trainers/bede.png). O runner valida o arquivo sem copiar para este repositório, sem anexar arte e sem trocar o placeholder Kanto do mapa. Qualquer integração futura deve apresentar estes créditos e fixar o SHA do retrato antes de usá-lo.

**Ainda não é uma batalha.** Decades puro troca atributos e golpes (por exemplo, Pound vira Pummel lutador multi-hit, Round vira Harmonize, Confusion/Psybeam/Disarming Voice têm poder divergente). Para abrir a prova no motor, verificar os sete golpes em `GameData::Move` **depois** da restauração de regras oficiais, medir vitória/derrota em perfil descartável, e não criar exceção regional de escalonamento sem decisão específica. Estes três níveis são referência original, não uma previsão de dificuldade em Blue. Nem o evento visual 1 nem esta evidência concedem recibo de vitória, desbloqueiam saídas ou alteram saves.

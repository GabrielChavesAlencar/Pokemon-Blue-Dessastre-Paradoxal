# Rota 14: revanche opcional de Serena (QA nativo Windows)

Prova descartável em dois mapas. Fontes autorais: `kalos_laverre_trail.py`
(`c764a32ba9daaae4a223825ea979f23b74e67c96`) e `KalosLaverreTrail.rb`
(`1d75e14c35f006305218a7ad27968e0ce7cbdc96`). Usa a mesma entrada já
[validada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46809562853).
A revanche no letreiro não é requisito de acesso a Laverre pelo código
autoral. Não monta a porta ou o mapa de Laverre.

Restaura os recibos prévios de energia, quiz, Clemont/Voltage e a escolha
real de Chespin da [sonda da abertura](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/46581648432),
cujo cheque original fixa `flags["starter"]=="CHESPIN"`.
A sonda não repete os eventos anteriores. Usa o jogador masculino
padrão do estoque e só a ficha autoral Serena versão 0: Meowstic fêmea Lv35
forma 1, Absol Lv35 e Delphox Lv37. O primeiro `Não` deixa a história
intacta. Depois, `Sim` precisa resultar em três KOs nativos, no recibo
exato `Serena:0` e em pagamento zero do motor (o `BaseMoney=0` está no
PBS original, não é forçado pela sonda). O letreiro segue visível, mas
a terceira interação não remarca a luta. Volta a Lumiose pelo portão
nativo. Sem Trevor, outras equipes, presentes, Surf ou publicação.

Marcador:
`KALOS_WINDOWS_ROUTE14_RIVAL_NATIVE_OK:CHESPIN_SERENA_V0_DECLINE_THREE_NATIVE_KOS_NO_PAYOUT_NO_REPLAY_RETURN`.

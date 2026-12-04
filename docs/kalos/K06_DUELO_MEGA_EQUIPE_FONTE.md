# K06 · Duelo Mega e devolução da equipe: prova de fonte

[GitHub Actions 47312918983](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/actions/runs/47312918983) · [revisão testada](https://github.com/GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal/commit/9f5c77eb3dff1a0c3ca3c0ca92a5c8a01f4ae0b7)

- Escada requer a vitória da Torre, a vitória da líder e RUMBLE local. Nenhuma interação acima dessas verificações recebe recibo no teste.
- **Correção:** o duelo recoloca a equipe original no treinador original em qualquer saída, inclusive exceção. Não limpa regras de outro evento no mesmo objeto nem no novo contexto de batalha. Se treinador ou contexto mudar, a vitória não é atribuída ao duelo anterior. A regra de resultado exige vitória e aumento inteiro do contador de Mega na mesma sessão.
- O contrato confirma derrota mesmo com incremento, vitória sem incremento, contador malformado, cancelamento, exceção e tentativas reentrantes. A equipe original conserva o mesmo objeto e itens equipados; um novo treinador conserva a própria equipe. O Mega Ring sai uma vez e o presente opcional não é forçado. O teste mantém o Lucario temporário Nv. 32, Lucarionite e os quatro golpes de origem.

As batalhas e o contador são modelados em Ruby. O ensaio não demonstra forma Mega real, nem substitui a [prova isolada do candidato para o motor original](SHALOUR_TERRACO_DUELO_MEGA_QA_ISOLADO.md). A base histórica procurava MEGAITE; o candidato descartável não vira regra de produção por este teste. Nenhuma pedra alternativa, validação de save, instalação integrada ou Surf foi concedido.

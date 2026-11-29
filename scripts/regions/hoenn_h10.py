"""Combine the H10 overlays without expanding the installed map catalog."""
FIELD = "lavaridge_norman"


def components():
    import hoenn_h10_lavaridge
    import hoenn_h10_petalburg
    return (hoenn_h10_lavaridge, hoenn_h10_petalburg)


def paths(mapping):
    owned = set()
    for component in components():
        current = component.paths(mapping)
        if owned & current:
            raise ValueError("Dois componentes de H10 tentam alterar o mesmo arquivo.")
        owned.update(current)
    return owned


def overlay(read, mapping):
    paths(mapping)
    result = {}
    for component in components():
        changes = component.overlay(read, mapping)
        if changes.keys() != component.paths(mapping):
            raise ValueError("O conteúdo preparado para H10 diverge da lista de arquivos.")
        result.update(changes)
    return result


def verify(read, mapping):
    for component in components():
        component.verify(read, mapping)

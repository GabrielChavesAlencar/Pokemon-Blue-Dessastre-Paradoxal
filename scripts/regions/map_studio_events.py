"""Edit local RPG Maker XP events without exporting their native commands."""
from __future__ import annotations

from copy import deepcopy

from build_johto_events import command, event_page, ruby
from server.ruby_marshal import text

PROTECTED = "JH_NEW_GAME_PROFILE"


def _blank_page():
    page = event_page(script="nil")
    page.attrs["@list"] = [command(0)]
    return page


def _json_value(value, reference):
    if value is None or type(value) in (bool, int):
        return value
    if isinstance(value, bytes):
        try:
            return value.decode("utf-8")
        except UnicodeDecodeError:
            return reference
    if isinstance(value, list):
        converted = [_json_value(element, reference) for element in value]
        if all(element is not reference for element in converted):
            return converted
    return reference


def _commands(page):
    return page.attrs["@list"]


def _conditions(page):
    condition = page.attrs.get("@condition")
    values = condition.attrs if condition else {}
    return {
        "switch1": values["@switch1_id"] if values.get("@switch1_valid") else None,
        "switch2": values["@switch2_id"] if values.get("@switch2_valid") else None,
        "variable": [values["@variable_id"], values["@variable_value"]] if values.get("@variable_valid") else None,
        "self_switch": text(values["@self_switch_ch"]) if values.get("@self_switch_valid") else "",
    }


def event_details(event):
    pages = []
    for page in event.attrs["@pages"]:
        rows = []
        for i, step in enumerate(_commands(page)):
            a = step.attrs
            rows.append({"code": a["@code"], "indent": a.get("@indent", 0), "parameters": [
                _json_value(value, {"original": [i, j]})
                for j, value in enumerate(a.get("@parameters", []))
            ]})
        graphic = page.attrs.get("@graphic")
        pages.append({"trigger": page.attrs.get("@trigger", 0),
                      "sprite": text(graphic.attrs.get("@character_name")) if graphic else "",
                      "conditions": _conditions(page),
                      "commands": rows})
    return pages


def _parameter(value, originals, depth=0):
    if depth > 12:
        raise ValueError("Parâmetro de evento muito aninhado.")
    if value is None or type(value) is bool:
        return value
    if type(value) is int and -(2**30) <= value < 2**30:
        return value
    if isinstance(value, str) and len(value) <= 16_000:
        return value.encode("utf-8")
    if isinstance(value, list) and len(value) <= 500:
        return [_parameter(element, [], depth + 1) for element in value]
    if isinstance(value, dict) and set(value) == {"original"}:
        ref = value["original"]
        if (isinstance(ref, list) and len(ref) == 2
                and all(type(index) is int and index >= 0 for index in ref)):
            i, j = ref
            if i < len(originals) and j < len(originals[i].attrs["@parameters"]):
                return originals[i].attrs["@parameters"][j]
    raise ValueError("Parâmetro de comando inválido.")


def _command_list(rows, originals, validate_warp):
    if not isinstance(rows, list) or len(rows) > 3000:
        raise ValueError("Lista de comandos de evento inválida.")
    original_warps = [step.attrs["@parameters"] for step in originals
                      if step.attrs["@code"] == 201]
    result = []
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"code", "indent", "parameters"}:
            raise ValueError("Cada comando precisa de code, indent e parameters.")
        code, indent, parameters = (row[k] for k in ("code", "indent", "parameters"))
        if (type(code) is not int or not 0 <= code <= 9999 or
                type(indent) is not int or not 0 <= indent <= 100 or
                not isinstance(parameters, list) or len(parameters) > 500):
            raise ValueError("Código, indentação ou parâmetros de comando inválidos.")
        values = [_parameter(value, originals) for value in parameters]
        if code == 201 and values not in original_warps:
            if (len(values) != 6 or any(type(value) is not int for value in values)
                    or values[0] not in (0, 1) or values[4] not in (0, 2, 4, 6, 8)
                    or values[5] not in (0, 1)):
                raise ValueError("Transferência inválida. Use o formato do comando 201 do RMXP.")
            if values[0] == 0:
                validate_warp(*values[1:4])
            elif any(value <= 0 for value in values[1:4]):
                raise ValueError("A transferência por variáveis requer três IDs positivos.")
        step = command(code, *values)
        step.attrs["@indent"] = indent
        result.append(step)
    if not result or result[-1].attrs["@code"] != 0:
        result.append(command(0))
    elif result[-1] != command(0):
        raise ValueError("O último comando deve encerrar a página com código e indentação zero.")
    return result


def _edit_conditions(page, values):
    if not isinstance(values, dict) or set(values) != {"switch1", "switch2", "variable", "self_switch"}:
        raise ValueError("Condições de página inválidas.")
    if "@condition" not in page.attrs:
        page.attrs["@condition"] = _blank_page().attrs["@condition"]
    condition = page.attrs["@condition"].attrs
    for key in ("switch1", "switch2"):
        value = values[key]
        if value is not None and (type(value) is not int or not 1 <= value <= 999999):
            raise ValueError("Use IDs positivos para os switches.")
        condition[f"@{key}_valid"] = value is not None
        if value is not None:
            condition[f"@{key}_id"] = value
    variable = values["variable"]
    if variable is not None:
        if (not isinstance(variable, list) or len(variable) != 2
                or any(type(value) is not int for value in variable)
                or not 1 <= variable[0] <= 999999 or not -(2**30) <= variable[1] < 2**30):
            raise ValueError("Informe o ID e o valor mínimo da variável.")
        condition["@variable_id"], condition["@variable_value"] = variable
    condition["@variable_valid"] = variable is not None
    self_switch = values["self_switch"]
    if self_switch not in ("", "A", "B", "C", "D"):
        raise ValueError("Use um self switch entre A e D.")
    condition["@self_switch_valid"] = bool(self_switch)
    if self_switch:
        condition["@self_switch_ch"] = self_switch.encode("ascii")


def _edit_pages(event, edits, validate_warp):
    if not isinstance(edits, dict) or len(edits) > 99:
        raise ValueError("Alterações de páginas inválidas.")
    pages = event.attrs["@pages"]
    for key, fields in sorted(edits.items(), key=lambda entry: int(entry[0])):
        i = int(key)
        if not 0 <= i <= len(pages) or not isinstance(fields, dict):
            raise ValueError("Índice de página inválido.")
        if not fields.keys() <= {"trigger", "sprite", "conditions", "commands"}:
            raise ValueError("Campo de página inválido.")
        if i == len(pages):
            pages.append(_blank_page())
        a = pages[i].attrs
        if "trigger" in fields:
            trigger = fields["trigger"]
            if type(trigger) is not int or not 0 <= trigger <= 4:
                raise ValueError("Gatilho de evento inválido.")
            a["@trigger"] = trigger
        if "sprite" in fields:
            sprite = fields["sprite"]
            if (not isinstance(sprite, str) or len(sprite) > 160
                    or any(char in sprite for char in ('/', '\\', ':', '\x00'))
                    or sprite in (".", "..")):
                raise ValueError("Nome de gráfico de evento inválido.")
            if "@graphic" not in a:
                a["@graphic"] = _blank_page().attrs["@graphic"]
            graphic = a["@graphic"].attrs
            graphic["@character_name"] = sprite.encode("utf-8")
            graphic["@tile_id"] = 0
        if "conditions" in fields:
            _edit_conditions(pages[i], fields["conditions"])
        if "commands" in fields:
            a["@list"] = _command_list(fields["commands"], a["@list"], validate_warp)


def apply_events(map_obj, rows, width, height, validate_warp):
    if not isinstance(rows, list) or len(rows) > 150:
        raise ValueError("Lista de alterações de eventos inválida.")
    events = map_obj.attrs["@events"]
    original = dict(events)
    assigned = {}
    seen = set()
    next_id = max(events, default=0) + 1
    count = 0
    for row in rows:
        required = {"id", "name", "x", "y"}
        if (not isinstance(row, dict) or not required <= row.keys()
                or not row.keys() <= required | {"source", "pages"}):
            raise ValueError("Campos de edição de evento inválidos.")
        eid, name, x, y = (row[k] for k in ("id", "name", "x", "y"))
        if type(eid) is not int or eid == 0 or eid in seen:
            raise ValueError("ID de evento inválido ou repetido.")
        seen.add(eid)
        if not isinstance(name, str) or not name.strip() or len(name) > 128 or "\x00" in name:
            raise ValueError("Use um nome de evento entre 1 e 128 caracteres.")
        if type(x) is not int or type(y) is not int or not (0 <= x < width and 0 <= y < height):
            raise ValueError("Posição de evento fora do mapa.")
        source = row.get("source")
        if eid > 0:
            if source is not None or eid not in original:
                raise ValueError("O evento selecionado não existe mais.")
            event = deepcopy(original[eid])
            before = event.attrs
            moved = (before["@x"], before["@y"]) != (x, y)
        else:
            if source is not None and (type(source) is not int or source not in original):
                raise ValueError("Evento de origem da duplicação não encontrado.")
            event = (deepcopy(original[source]) if source is not None
                     else ruby("RPG::Event", id=next_id, name=b"", x=x, y=y, pages=[_blank_page()]))
            assigned[eid] = next_id
            eid = next_id
            next_id += 1
            moved = True
        a = event.attrs
        if text(a["@name"]) == PROTECTED or name == PROTECTED:
            raise ValueError("O evento de inicialização do personagem é protegido.")
        if moved and any(other_id != eid and (other.attrs["@x"], other.attrs["@y"]) == (x, y)
                         for other_id, other in events.items()):
            raise ValueError("Outro evento já ocupa essa posição.")
        if name != text(a["@name"]):
            a["@name"] = name.encode("utf-8")
        a.update({"@id": eid, "@x": x, "@y": y})
        _edit_pages(event, row.get("pages", {}), validate_warp)
        if event != original.get(eid):
            events[eid] = event
            count += 1
    return count, assigned

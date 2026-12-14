#!/usr/bin/env python3
"""Stage only a reviewed Laverre direct-portal correction; no installation."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

from audit_native import PAIRS, audit, describe_event, obj
from server.ruby_marshal import Reader, integer

DIMS = {5074: (35, 25), 5076: (25, 18), 5123: (37, 29)}
REVIEW_SCOPE = "Laverre-native-portals-v1"


def need(ok, label):
    if not ok:
        raise ValueError(label)


class SpanReader(Reader):
    """Track only Marshal list literals/references without executing Ruby."""
    def __init__(self, raw):
        super().__init__(raw)
        self.lists = {}
        self.aliases = set()

    def read(self, depth=0):
        start = self.i
        result = super().read(depth)
        tag = self.data[start:start + 1]
        if isinstance(result, list):
            if tag == b"[":
                self.lists[id(result)] = (start, self.i)
            elif tag == b"@":
                self.aliases.add(id(result))
        return result


def encoded_int_list(nums):
    need(all(type(n) is int for n in nums), "Operandos não inteiros")
    return b"[" + integer(len(nums)) + b"".join(b"i" + integer(n) for n in nums)


def review_file(path, expected_digest):
    need(re.fullmatch(r"[0-9a-f]{64}", expected_digest), "SHA256 da revisão inválido")
    need(not path.is_symlink() and path.is_file() and path.stat().st_size <= 64_000,
         "Recibo de revisão ausente, indireto ou grande demais")
    raw = path.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == expected_digest, "Recibo diferente do aprovado")
    review = json.loads(raw)
    need(review["scope"] == REVIEW_SCOPE and review["evidence"].strip(),
         "Recibo de QA nativo sem referência da verificação")
    need(review["walk_verified_both_ways"] is True and
         review["all_four_contacts_checked"] is True and review["tilesets_confirmed"] is True,
         "Colisão/contatos não confirmados na revisão")
    return review


def desired(spec):
    return [0, spec[3], *spec[4], 2, 0]


def stage(data, review):
    original = audit(data)
    need(review["sha256"] == original["sha256"],
         "Mudaram os bytes dos mapas, índice ou tilesets")
    edits = review["edits"]
    need(isinstance(edits, list) and 1 <= len(edits) <= 4, "Sem correções pontuais")
    by_site = {}
    for row in edits:
        need(set(row) == {"map", "trigger", "event", "before"}, "Recibo de edição inválido")
        site = row["map"], tuple(row["trigger"])
        need(site not in by_site, "Contato repetido")
        by_site[site] = row
    inputs, raw_readers, modifications = {}, {}, {}
    for spec, static in zip(PAIRS, original["connections"]):
        map_id, trigger, stand, dest, arrival = spec
        need(tuple(static["size"]) == DIMS[map_id], "Geometria não é a nativa revisada")
        need(static["trigger_tile_layers"] and static["standing_tile_layers"],
             "Contato ou aproximação sem camadas")
        key = map_id, trigger
        if key not in by_site:
            need(static["native_event_matches_signed_source"], "Há outro contato divergente não revisado")
            continue
        row = by_site.pop(key)
        name = f"Map{map_id}.rxdata"
        if map_id not in inputs:
            raw = (data / name).read_bytes()
            need(hashlib.sha256(raw).hexdigest() == review["sha256"][name],
                 "Mapa foi trocado durante a leitura")
            reader = SpanReader(raw)
            source_map = reader.read()
            need(reader.i == len(raw), "Dados nativos excedentes")
            inputs[map_id] = raw
            raw_readers[map_id] = reader, source_map
        raw = inputs[map_id]
        reader, source_map = raw_readers[map_id]
        events = obj(source_map, "RPG::Map")["@events"]
        at_site = [event_id for event_id, event in events.items()
                   if (obj(event)["@x"], obj(event)["@y"]) == trigger]
        need(at_site == [row["event"]], "Contato ausente, ocupado ou evento não aprovado")
        event = obj(events[row["event"]], "RPG::Event")
        need(event["@id"] == row["event"] and len(event["@pages"]) == 1,
             "Identidade/páginas do evento mudaram")
        page = obj(event["@pages"][0], "RPG::Event::Page")
        commands = [obj(cmd, "RPG::EventCommand") for cmd in page["@list"]]
        need([cmd["@code"] for cmd in commands] == [201, 0] and
             [cmd["@indent"] for cmd in commands] == [0, 0] and
             page["@trigger"] == 1 and page["@through"] is True,
             "Evento não é transferência simples por toque")
        conditions = obj(page["@condition"], "RPG::Event::Page::Condition")
        need(all(conditions.get(flag) is False for flag in (
                 "@switch1_valid", "@switch2_valid", "@variable_valid", "@self_switch_valid"
             )), "Transferência tem condição de história")
        params = commands[0]["@parameters"]
        need(isinstance(params, list) and all(type(n) is int for n in params) and
             len(params) == 6 and params[0] == 0 and params[4:] == [2, 0] and
             params == row["before"] and params != desired(spec),
             "Parâmetros não correspondem ao destino anterior revisado")
        need(id(params) in reader.lists and id(params) not in reader.aliases,
             "Parâmetros compartilhados ou não localizáveis")
        start, end = reader.lists[id(params)]
        need(raw[start:end] == encoded_int_list(params), "Codificação não canônica")
        modifications.setdefault(map_id, []).append((start, end, encoded_int_list(desired(spec)), spec, row))
    need(not by_site and modifications, "Local fora dos quatro contatos assinados")
    outputs = {}
    for map_id, changes in modifications.items():
        raw = inputs[map_id]
        previous = len(raw)
        for start, end, after, spec, _ in sorted(changes, reverse=True):
            need(0 <= start < end <= previous, "Faixas de patch sobrepostas")
            raw = raw[:start] + after + raw[end:]
            previous = start
        check = SpanReader(raw)
        result = obj(check.read(), "RPG::Map")
        need(check.i == len(raw), "Saída nativa incorreta")
        for _, _, _, spec, row in changes:
            event = describe_event(row["event"], result["@events"][row["event"]], (spec[3], *spec[4]))
            need(len(event["pages"]) == 1 and event["pages"][0]["signed_direct_behavior"],
                 "Verificação pós-patch do evento não passou")
        outputs[f"Map{map_id}.rxdata"] = raw
    return outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("review", type=Path)
    parser.add_argument("review_sha256", help="Digest supplied separately after independent QA review")
    parser.add_argument("output", type=Path, help="Uncreated folder outside all game directories")
    a = parser.parse_args()
    try:
        source = a.data.resolve(strict=True)
        target = a.output.resolve()
        need(not target.exists() and not target.is_relative_to(source.parent) and
             len(target.parts) > 1 and target.name.startswith("qa-laverre-"),
             "Saída deve ser nova, chamada qa-laverre-* e externa ao jogo")
        review = review_file(a.review, a.review_sha256)
        outputs = stage(source, review)
        target.mkdir(mode=0o700)
        report = {"status": "QA_PATCH_ONLY", "changed": {}, "review_sha256": a.review_sha256}
        for name, raw in outputs.items():
            path = target / name
            with path.open("xb") as out:
                out.write(raw)
            report["changed"][name] = {
                "before": review["sha256"][name], "after": hashlib.sha256(raw).hexdigest(),
            }
        (target / "receipt.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
        print(json.dumps(report, indent=2))
    except (OSError, KeyError, ValueError, TypeError, IndexError, AttributeError) as exc:
        print(json.dumps({"status": "BLOCKED", "reason": str(exc)}, ensure_ascii=False))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""UAMES: local evidence-backed memory. No network, model calls or stored command execution."""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time
import uuid

from common import atomic, inside, json_text, now, read_json, utf8_io

SCHEMA = Path(__file__).resolve().parents[1] / "integrations/uames-record.schema.json"
STATES = {
    "candidate": {"investigating", "validated", "rejected"},
    "investigating": {"validated", "rejected"},
    "validated": {"approved", "investigating", "superseded", "deprecated"},
    "approved": {"superseded", "deprecated"},
    "rejected": {"investigating"}, "superseded": set(), "deprecated": {"investigating"},
}
DEFAULTS = {"schemaVersion": 1, "projectId": None, "maxChars": 6000,
            "maxRecords": 12, "maxStoreBytes": 8_000_000, "maxEvents": 500}
SECRET = re.compile(r"-----BEGIN .*PRIVATE KEY|\b(?:sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{16,})|"
                    r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|\bAIza[0-9A-Za-z_-]{30,}|\beyJ[\w-]{10,}\.[\w-]{10,}\.|"
                    r"\bbearer\s+[\w.~+/-]{16,}|\b\w+://[^\s/:@]+:[^\s/@]+@|"
                    r"(?:password|api[_-]?key|access[_-]?token|client[_-]?secret|contrase[ñn]a)\s*[=:]\s*\S+", re.I)
# La memoria se versiona: sin rutas de la máquina ni correos. Las referencias son relativas al repo.
PRIVATE = re.compile(r"(?<![A-Za-z])[A-Za-z]:[\\/]|\\\\[\w.-]+\\|(?<![\w.])/(?:home|Users|root|[a-z]/Users)/|"
                     r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}\b")


def normalized(value):
    return " ".join(re.findall(r"\w+", value.casefold()))


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True).encode()).hexdigest()


def evidence_digest(path):
    """SHA-256 estable entre clones: en texto ignora la diferencia CRLF/LF de Git."""
    data = Path(path).read_bytes()
    if b"\0" not in data:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def safe(value):
    if isinstance(value, str):
        if SECRET.search(value):
            raise ValueError("Contenido potencialmente secreto: no se guardó ni mostró el contenido.")
        if PRIVATE.search(value):
            raise ValueError("Ruta absoluta o correo: usa rutas relativas al repo; no se guardó el contenido.")
    if isinstance(value, dict):
        for key, item in value.items():
            if re.sub(r"[\W_]", "", str(key).casefold()) in {"password", "apikey", "accesstoken", "privatekey", "contraseña"}:
                raise ValueError("Campo potencialmente secreto prohibido.")
            safe(item)
    elif isinstance(value, list):
        for item in value:
            safe(item)


def schema_check(value, schema, path="record"):
    """Validate the JSON Schema subset used by our versioned, closed record contract."""
    types = {"object": dict, "array": list, "string": str, "integer": int,
             "boolean": bool, "null": type(None)}
    expected = schema.get("type")
    if expected:
        kinds = expected if isinstance(expected, list) else [expected]
        if not any(isinstance(value, types[k]) and not (k == "integer" and isinstance(value, bool)) for k in kinds):
            raise ValueError(f"Tipo inválido: {path}")
    if "enum" in schema and value not in schema["enum"]:
        raise ValueError(f"Valor inválido: {path}")
    if isinstance(value, dict):
        missing = set(schema.get("required", [])) - value.keys()
        if missing:
            raise ValueError(f"Faltan campos en {path}: {sorted(missing)}")
        properties = schema.get("properties", {})
        if schema.get("additionalProperties") is False and value.keys() - properties.keys():
            raise ValueError(f"Campos desconocidos: {path}")
        for key in value.keys() & properties.keys():
            schema_check(value[key], properties[key], f"{path}.{key}")
    elif isinstance(value, list):
        for i, item in enumerate(value):
            schema_check(item, schema.get("items", {}), f"{path}[{i}]")
        if schema.get("uniqueItems") and len({json.dumps(x, sort_keys=True) for x in value}) != len(value):
            raise ValueError(f"Duplicados: {path}")
    elif isinstance(value, str):
        if len(value.strip()) < schema.get("minLength", 0) or len(value) > schema.get("maxLength", 100000):
            raise ValueError(f"Longitud inválida: {path}")
        if "pattern" in schema and not re.fullmatch(schema["pattern"], value):
            raise ValueError(f"Formato inválido: {path}")
    elif type(value) is int and value < schema.get("minimum", value):
        raise ValueError(f"Valor demasiado pequeño: {path}")


def date(value):
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError("Las fechas requieren zona horaria.")
    return parsed


class Memory:
    def __init__(self, root):
        self.root = Path(root).resolve()
        # The caller must explicitly name the kit or an installed repository. Never scan siblings.
        cfg = read_json(inside(self.root, ".ai-kit/project.json"))
        descriptor = read_json(inside(self.root, "kit.json"), {})
        standalone = inside(self.root, ".uames-kit/kit.json").is_file()
        if standalone:
            self.kit = inside(self.root, ".uames-kit")
        elif cfg and cfg.get("schemaVersion") == 1:
            self.kit = inside(self.root, ".ai-kit/kit")
        elif (pcb := read_json(inside(self.root, ".pcb-kit/project.json"))) and pcb.get("schemaVersion") == 1:
            cfg = pcb
            self.kit = inside(self.root, pcb["kitPath"])
        elif cfg is None and isinstance(descriptor, dict) and descriptor.get("schemaVersion") == 1 and isinstance(descriptor.get("name"), str) and descriptor["name"].strip():
            self.kit = self.root
        else:
            raise ValueError("Raíz no reconocida: usa el kit o un repositorio con el kit instalado.")
        self.kit_name = read_json(inside(self.kit, "kit.json"))["name"]
        self.folder = inside(self.root, ".uames")
        self.config_path = inside(self.root, ".uames/config.json")
        # Versionado: config.json y records/. Local: contador, eventos y locks.
        self.records_path = inside(self.root, ".uames/records")
        self.store_path = inside(self.root, ".uames/local/store.json")
        self.legacy_path = inside(self.root, ".uames/store.json")
        self.lock_path = inside(self.root, ".uames/write.lock")
        self.config = read_json(self.config_path, DEFAULTS)
        self.schema = read_json(SCHEMA)
        if self.config.get("schemaVersion") != 1:
            raise ValueError("Configuración UAMES de versión no soportada.")
        for key in ("maxChars", "maxRecords", "maxStoreBytes", "maxEvents"):
            if type(self.config.get(key)) is not int or self.config[key] <= 0:
                raise ValueError(f"Límite UAMES inválido: {key}")

    @contextmanager
    def locked(self):
        self.folder.mkdir(parents=True, exist_ok=True)
        try:
            fd = os.open(self.lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            raise ValueError("Memoria ocupada: write.lock. No se roba el lock; verifica procesos antes de recuperarlo.")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as out:
                out.write(json_text({"pid": os.getpid(), "startedAt": now()}))
                out.flush()
                os.fsync(out.fileno())
            yield
        finally:
            self.lock_path.unlink()

    def init(self):
        with self.locked():
            if not self.config_path.exists():
                atomic(self.config_path, json_text({**DEFAULTS, "projectId": uuid.uuid4().hex}))
            if not self.store_path.exists() or self.legacy_path.exists():
                self.save(self.load())
        self.config = read_json(self.config_path)
        return {"initialized": True, "projectId": self.config["projectId"]}

    def record_files(self):
        return sorted(self.records_path.glob("*.json")) if self.records_path.is_dir() else []

    def read_part(self, path):
        try:
            value = read_json(path)
        except ValueError:
            value = None
        if not isinstance(value, dict):
            name = path.relative_to(self.root).as_posix()
            raise ValueError(f"Memoria ilegible: {name} (¿conflicto de Git sin resolver?).")
        return value

    def load(self):
        """Une el contador local, un store.json antiguo (se migra al escribir) y un archivo por registro."""
        parts = [p for p in (self.store_path, self.legacy_path, *self.record_files()) if p.is_file()]
        if sum(p.stat().st_size for p in parts) > self.config["maxStoreBytes"]:
            raise ValueError("Memoria excede presupuesto de almacenamiento.")
        data = {"schemaVersion": 1, "revision": 0, "records": {}, "history": [], "events": []}
        if self.legacy_path.is_file():
            data = self.read_part(self.legacy_path)
            self.validate_store(data)
        if self.store_path.is_file():
            local = self.read_part(self.store_path)
            if local.get("schemaVersion") != 1:
                raise ValueError("Versión no soportada; no se realiza migración destructiva.")
            data["revision"] = local.get("revision")
            data["events"] = local.get("events")
        for path in self.record_files():
            part = self.read_part(path)
            if set(part) != {"record", "history"} or not isinstance(part["history"], list):
                raise ValueError(f"Memoria corrupta en {path.name}; restaura un snapshot verificado.")
            key = path.stem
            data["history"] = [h for h in data["history"] if h["record"]["id"] != key] + part["history"]
            if part["record"] is None:
                data["records"].pop(key, None)
            else:
                data["records"][key] = part["record"]
        self.validate_store(data)
        return data

    def validate_store(self, data):
        if not isinstance(data, dict) or data.get("schemaVersion") != 1:
            raise ValueError("Versión no soportada; no se realiza migración destructiva.")
        if type(data.get("revision")) is not int or data["revision"] < 0:
            raise ValueError("Revisión de memoria inválida.")
        if not isinstance(data.get("records"), dict) or not isinstance(data.get("history"), list) or not isinstance(data.get("events"), list):
            raise ValueError("Memoria corrupta; restaura un snapshot verificado.")
        for key, record in data["records"].items():
            self.validate(record)
            if key != record["id"]:
                raise ValueError("ID inconsistente en memoria.")
        for entry in data["history"]:
            if not isinstance(entry, dict) or not isinstance(entry.get("record"), dict):
                raise ValueError("Historial corrupto.")
            self.validate(entry["record"])
        for entry in data["events"]:
            if not isinstance(entry, dict) or not isinstance(entry.get("action"), str):
                raise ValueError("Evento corrupto.")
            if entry["action"] == "retrieve" and not isinstance(entry.get("ids"), list):
                raise ValueError("Evento de recuperación corrupto.")
            if entry["action"] == "usage" and not isinstance(entry.get("result"), str):
                raise ValueError("Evento de uso corrupto.")

    def save(self, data):
        if len(json_text(data).encode("utf-8")) > self.config["maxStoreBytes"]:
            raise ValueError("Memoria llena: conserva un snapshot y consolida antes de continuar.")
        keys = set(data["records"]) | {h["record"]["id"] for h in data["history"]}
        for key in sorted(keys):
            path = inside(self.root, f".uames/records/{key}.json")
            part = {"record": data["records"].get(key),
                    "history": [h for h in data["history"] if h["record"]["id"] == key]}
            # Comparar contenido y no bytes: Git puede haber cambiado los fines de línea.
            if not path.is_file() or read_json(path) != part:
                atomic(path, json_text(part))
        for path in self.record_files():
            if path.stem not in keys:
                path.unlink()
        atomic(self.store_path, json_text({"schemaVersion": 1, "revision": data["revision"],
                                           "events": data["events"]}))
        if self.legacy_path.is_file():
            self.legacy_path.replace(inside(self.root, ".uames/local/legacy-store.json"))

    def validate(self, record):
        schema_check(record, self.schema)
        safe(record)
        for key in ("createdAt", "lastValidatedAt", "reviewAfter"):
            if record[key] is not None:
                date(record[key])
        if record["scope"] == "universal" and record["domain"] != "universal":
            raise ValueError("El ámbito universal requiere dominio universal.")
        if record["scope"] == "domain" and record["domain"] == "universal":
            raise ValueError("El ámbito de dominio requiere especialidad explícita.")
        required = {"kit": "kit", "project": "project", "agent": "agent", "execution": "run"}
        if record["scope"] in required and not record[required[record["scope"]]]:
            raise ValueError("Falta identidad del ámbito.")
        if record["state"] in ("validated", "approved"):
            if not record["evidence"] or record["verification"] != "verified" or not record["lastValidatedAt"]:
                raise ValueError("Conocimiento validado requiere evidencia y fecha.")
            if any(item["result"] != "passed" for item in record["evidence"]):
                raise ValueError("Conocimiento validado/aprobado requiere evidencia satisfactoria.")
        if record["state"] == "approved" and not record["approval"]:
            raise ValueError("Aprobado requiere referencia de aprobación humana.")
        if record["kind"] == "improvement" and record["proposal"] is None:
            raise ValueError("Una mejora requiere propuesta, riesgos, costo y validación.")
        if record["proposal"] and record["proposal"]["level"] >= 3 and not record["proposal"]["approvalRequired"]:
            raise ValueError("Los cambios estructurales/críticos requieren autorización humana.")

    def draft(self, title, rule, domain="universal", scope="project", kind="learning", **identities):
        return {"schemaVersion": 1, "id": "L-" + uuid.uuid4().hex, "revision": 0,
                "createdAt": now(), "lastValidatedAt": None, "origin": identities.get("origin", "agent"),
                "domain": domain, "specialty": "", "kit": self.kit_name,
                "project": self.config.get("projectId") if scope in ("project", "agent", "execution") else "",
                "agent": identities.get("agent", ""), "run": identities.get("run", ""),
                "scope": scope, "kind": kind, "category": "observation", "tags": [],
                "signals": [], "subject": normalized(title), "title": title,
                "problem": "", "conditions": "", "rootCause": "unknown",
                "proposedCorrection": "", "appliedCorrection": "", "observedResult": "",
                "rule": rule, "evidence": [], "verification": "observation", "state": "candidate",
                "sensitivity": "private", "approval": None, "author": "agent",
                "relations": {"contradicts": [], "supersedes": [], "related": []},
                "reviewAfter": None, "obsolescence": "Revisar si cambian las condiciones o evidencia.",
                "proposal": None}

    def note(self, title, rule, domain="universal", signals=(), problem="", refs=(), kind="learning"):
        """Captura rápida de un candidato: sin evidencia ni autoridad hasta que se valide."""
        if not self.config.get("projectId"):
            self.init()
        record = self.draft(title, rule, domain, "project", kind)
        record.update(problem=problem, signals=sorted(set(signals)), sensitivity="internal")
        if refs:
            record["origin"] = "ref: " + ", ".join(refs)
        return self.capture(record)

    def brief(self, max_chars=None):
        """Resumen de todos los dominios para el inicio de sesión; separa verificado de pendiente."""
        data = self.load()
        budget = self.config["maxChars"] if max_chars is None else max_chars
        rows, seen = [], set()
        for record in sorted(data["records"].values(), key=lambda r: (r["state"] == "candidate", r["id"])):
            if record["state"] in ("rejected", "superseded", "deprecated") or normalized(record["rule"]) in seen:
                continue
            seen.add(normalized(record["rule"]))
            verified = record["state"] in ("validated", "approved") and not self.evidence_issues(record)
            ref = record["origin"] if record["origin"].startswith("ref: ") else ""
            line = (f"- [{'verificado' if verified else 'sin verificar'}] ({record['domain']}) "
                    f"{record['title']}: {record['rule']}" + (f" ({ref})" if ref else ""))
            rows.append((not verified, record["createdAt"], line))
        rows.sort(key=lambda row: row[1], reverse=True)
        rows.sort(key=lambda row: row[0])
        lines, used = [], 0
        for _, _, line in rows:
            if used + len(line) <= budget:
                lines.append(line)
                used += len(line)
        return {"lines": lines, "total": len(rows), "omitted": len(rows) - len(lines),
                "storeRevision": data["revision"]}

    def evidence_issues(self, record):
        issues = []
        for item in record["evidence"]:
            try:
                path = inside(self.root, item["artifact"])
                if not path.is_file() or evidence_digest(path) != item["sha256"]:
                    issues.append("evidence_changed")
            except (ValueError, OSError):
                issues.append("evidence_unavailable")
        if record["reviewAfter"] and date(record["reviewAfter"]) <= datetime.now(timezone.utc):
            issues.append("review_due")
        return sorted(set(issues))

    def append_event(self, data, action, **fields):
        data["events"].append({"at": now(), "action": action, **fields})
        data["events"] = data["events"][-self.config["maxEvents"]:]

    def capture(self, record):
        if not self.config.get("projectId"):
            raise ValueError("Inicializa UAMES antes de capturar; retrieve vacío no requiere init.")
        self.validate(record)
        if record["state"] != "candidate" or record["revision"] != 0 or record["approval"] is not None:
            raise ValueError("La captura sólo admite candidatos nuevos sin aprobación.")
        if record["project"] and record["project"] != self.config.get("projectId"):
            raise ValueError("Registro de otro proyecto; usa transferencia revisada.")
        if record["kit"] != self.kit_name:
            raise ValueError("Registro de otro kit; usa transferencia revisada.")
        for item in record["evidence"]:
            inside(self.root, item["artifact"])
        with self.locked():
            data = self.load()
            for existing in data["records"].values():
                same = all(existing[k] == record[k] for k in ("scope", "domain", "kit", "project", "agent", "run", "kind"))
                if same and normalized(existing["rule"]) == normalized(record["rule"]):
                    return {"id": existing["id"], "duplicate": True, "revision": existing["revision"]}
            if record["id"] in data["records"]:
                raise ValueError("ID ya existente con contenido diferente.")
            record = deepcopy(record)
            record["revision"] = 1
            data["records"][record["id"]] = record
            data["revision"] += 1
            self.append_event(data, "capture", id=record["id"])
            self.save(data)
        return {"id": record["id"], "duplicate": False, "revision": 1}

    def transition(self, key, state, revision, reason, evidence=None, approval=None, actor="agent"):
        safe({"reason": reason, "approval": approval})
        if not reason.strip():
            raise ValueError("Se requiere motivo.")
        with self.locked():
            data = self.load()
            old = data["records"][key]
            if old["revision"] != revision:
                raise ValueError("Conflicto de revisión; vuelve a leer antes de escribir.")
            if state not in STATES[old["state"]]:
                raise ValueError("Transición de estado no permitida.")
            if old["kind"] == "decision" and old["author"] == "user" and (actor != "user" or not approval):
                raise ValueError("Una decisión humana requiere nueva autorización humana referenciada.")
            record = deepcopy(old)
            record.update(state=state, revision=revision + 1)
            if state == "investigating":
                record.update(verification="hypothesis", lastValidatedAt=None, approval=None)
            if evidence is not None:
                record["evidence"] = evidence
            if state == "validated":
                if not record["evidence"]:
                    raise ValueError("Falta evidencia verificable.")
                for item in record["evidence"]:
                    if item["result"] != "passed":
                        raise ValueError("Validación sin resultado satisfactorio.")
                record.update(verification="verified", lastValidatedAt=now())
            if state in ("validated", "approved"):
                if self.evidence_issues(record):
                    raise ValueError("Evidencia modificada, no disponible o revisión vencida.")
            if state == "approved":
                if actor != "user" or not approval:
                    raise ValueError("Aprobar requiere actor user y referencia de autorización explícita.")
                if evidence is not None and evidence != old["evidence"]:
                    raise ValueError("La aprobación no puede sustituir la evidencia validada; vuelve a investigar.")
                record["approval"] = approval
            self.validate(record)
            data["history"].append({"at": now(), "reason": reason, "actor": actor,
                                    "authorization": approval, "record": old})
            data["records"][key] = record
            data["revision"] += 1
            self.append_event(data, "transition", id=key, state=state)
            self.save(data)
        return {"id": key, "revision": record["revision"], "state": state}

    def amend(self, key, revision, changes, reason):
        if not reason.strip():
            raise ValueError("La revisión requiere motivo.")
        safe(reason)
        immutable = {"id", "schemaVersion", "revision", "createdAt", "origin", "state",
                     "lastValidatedAt", "approval", "author", "scope", "domain", "kit", "project", "agent", "run"}
        if immutable.intersection(changes):
            raise ValueError("La revisión no puede alterar identidad, alcance, autoridad ni estado.")
        with self.locked():
            data = self.load()
            old = data["records"][key]
            if old["revision"] != revision or old["state"] not in ("candidate", "investigating"):
                raise ValueError("Revisión conflictiva o registro fuera de investigación.")
            if old["kind"] == "decision" and old["author"] == "user":
                raise ValueError("Las decisiones humanas son inmutables; crea propuesta vinculada.")
            updated = {**old, **changes, "revision": revision + 1, "verification": "hypothesis"}
            self.validate(updated)
            for item in updated["evidence"]:
                inside(self.root, item["artifact"])
            data["history"].append({"at": now(), "actor": "agent", "reason": reason, "record": old})
            data["records"][key] = updated
            data["revision"] += 1
            self.append_event(data, "amend", id=key)
            self.save(data)
        return {"id": key, "revision": updated["revision"]}

    def applicable(self, record, domain, agent, run):
        if record["domain"] not in ("universal", domain):
            return False
        if record["kit"] and record["kit"] != self.kit_name:
            return False
        if record["project"] and record["project"] != self.config.get("projectId"):
            return False
        return not ((record["scope"] == "agent" and record["agent"] != agent) or
                    (record["scope"] == "execution" and record["run"] != run))

    def retrieve(self, domain="universal", signals=(), agent="", run="", max_chars=None, log=False):
        start = time.monotonic()
        data = self.load()
        budget = self.config["maxChars"] if max_chars is None else min(max_chars, self.config["maxChars"])
        if budget < 0:
            raise ValueError("Presupuesto negativo.")
        eligible = [r for r in data["records"].values() if self.applicable(r, domain, agent, run)
                    and r["state"] in ("validated", "approved") and not self.evidence_issues(r)]
        conflicts = set()
        for i, first in enumerate(eligible):
            for second in eligible[i + 1:]:
                declared = second["id"] in first["relations"]["contradicts"] or first["id"] in second["relations"]["contradicts"]
                competing = first["subject"] == second["subject"] and normalized(first["rule"]) != normalized(second["rule"])
                if declared or competing:
                    conflicts.update((first["id"], second["id"]))
        selected, used_chars = [], 0
        signals = set(signals)
        ranked = []
        for record in eligible:
            if record["id"] in conflicts:
                continue
            overlap = signals.intersection(record["signals"] + record["tags"])
            # Applicability is mandatory; word similarity alone never crosses domains.
            if record["signals"] and not overlap:
                continue
            score = len(overlap) * 3 + (record["state"] == "approved") + (record["domain"] == domain)
            ranked.append((score, record))
        for _, record in sorted(ranked, key=lambda pair: (-pair[0], pair[1]["id"])):
            item = {"id": record["id"], "level": "A" if record["scope"] == "universal" else "B",
                    "state": record["state"], "title": record["title"], "rule": record["rule"],
                    "conditions": record["conditions"], "obsolescence": record["obsolescence"],
                    "limitations": sorted({e["limitations"] for e in record["evidence"]})}
            cost = len(json_text(item))
            if used_chars + cost <= budget and len(selected) < self.config["maxRecords"]:
                selected.append(item)
                used_chars += cost
        result = {"records": selected, "conflicts": sorted(conflicts), "chars": used_chars,
                  "budgetChars": budget, "authority": "data_only", "storeRevision": data["revision"]}
        if log and self.config_path.exists():
            with self.locked():
                current = self.load()
                self.append_event(current, "retrieve", ids=[r["id"] for r in selected],
                                  storeRevision=data["revision"], chars=used_chars,
                                  elapsedMs=round((time.monotonic() - start) * 1000, 3))
                current["revision"] += 1
                self.save(current)
        return result

    def audit(self):
        data = self.load()
        issues = []
        for record in data["records"].values():
            for problem in self.evidence_issues(record):
                issues.append({"id": record["id"], "issue": problem})
            for relation, targets in record["relations"].items():
                for target in targets:
                    if target not in data["records"]:
                        issues.append({"id": record["id"], "issue": "missing_relation", "target": target})
                    elif relation == "contradicts":
                        issues.append({"id": record["id"], "issue": "declared_conflict", "target": target})
            for other in data["records"].values():
                if record["id"] < other["id"] and record["subject"] == other["subject"] and record["domain"] == other["domain"] and normalized(record["rule"]) != normalized(other["rule"]):
                    issues.append({"id": record["id"], "issue": "competing_claim", "target": other["id"]})
        return {"revision": data["revision"], "issues": issues, "records": len(data["records"]),
                "lockPresent": self.lock_path.exists()}

    def usage(self, key, artifact, result, explanation):
        path = inside(self.root, artifact)
        safe(explanation)
        if result not in ("applied", "helped", "failed", "not_used"):
            raise ValueError("Resultado de uso inválido.")
        with self.locked():
            data = self.load()
            if key not in data["records"]:
                raise ValueError("Registro desconocido.")
            self.append_event(data, "usage", id=key, result=result, explanation=explanation,
                              artifact=path.relative_to(self.root).as_posix(), sha256=evidence_digest(path))
            data["revision"] += 1
            self.save(data)
        return {"recorded": True}

    def metrics(self):
        data = self.load()
        return {"states": dict(Counter(r["state"] for r in data["records"].values())),
                "kinds": dict(Counter(r["kind"] for r in data["records"].values())),
                "eventsInWindow": len(data["events"]),
                "retrieved": sum(len(e["ids"]) for e in data["events"] if e["action"] == "retrieve"),
                "usageReports": dict(Counter(e["result"] for e in data["events"] if e["action"] == "usage")),
                "tokens": None, "causalBenefit": None,
                "note": "Eventos acotados; uso declarado con evidencia, no causalidad ni tokens medidos."}

    def export_record(self, key, reviewed):
        if not reviewed:
            raise ValueError("Transferir requiere revisión humana de privacidad y aplicabilidad.")
        record = self.load()["records"][key]
        if record["state"] != "approved" or record["sensitivity"] != "public" or record["scope"] not in ("universal", "domain", "kit") or self.evidence_issues(record):
            raise ValueError("Sólo conocimiento público aprobado vigente de alcance transferible.")
        # Allowlist: no project identifiers, paths, raw artifacts, prompts or history.
        payload = {k: record[k] for k in ("title", "rule", "domain", "scope", "specialty", "tags", "signals", "subject")}
        safe(payload)
        return {"schemaVersion": 1, "payload": payload, "sha256": fingerprint(payload)}

    def import_record(self, bundle, reviewed):
        if not reviewed or bundle.get("schemaVersion") != 1 or fingerprint(bundle["payload"]) != bundle["sha256"]:
            raise ValueError("Transferencia no revisada o checksum incorrecto.")
        payload = bundle["payload"]
        if set(payload) != {"title", "rule", "domain", "scope", "specialty", "tags", "signals", "subject"} or payload["scope"] not in ("universal", "domain", "kit"):
            raise ValueError("Campos o ámbito de transferencia inválidos.")
        record = self.draft(payload["title"], payload["rule"], payload["domain"], payload["scope"])
        record.update(payload)
        record["origin"] = "reviewed-transfer:" + bundle["sha256"]
        return self.capture(record)

    def snapshot(self, name):
        if not re.fullmatch(r"[a-zA-Z0-9_-]+", name):
            raise ValueError("Nombre de snapshot inválido.")
        with self.locked():
            data = self.load()
            path = inside(self.root, f".uames/snapshots/{name}.json")
            if path.exists():
                raise ValueError("Snapshot existente; elige otro nombre.")
            atomic(path, json_text({"data": data, "sha256": fingerprint(data), "projectId": self.config.get("projectId")}))
        return {"snapshot": path.relative_to(self.root).as_posix(), "sha256": fingerprint(data)}

    def recover(self, name, damaged_sha256, approval):
        """Explicit human-authorized disaster recovery, preserving every damaged byte."""
        if not re.fullmatch(r"[a-zA-Z0-9_-]+", name) or not approval or not re.fullmatch(r"[a-f0-9]{64}", damaged_sha256):
            raise ValueError("Recuperación requiere snapshot, hash exacto y autorización humana referenciada.")
        safe(approval)
        bundle = read_json(inside(self.root, f".uames/snapshots/{name}.json"))
        if bundle["projectId"] != self.config.get("projectId") or fingerprint(bundle["data"]) != bundle["sha256"] or bundle["data"].get("schemaVersion") != 1:
            raise ValueError("Snapshot ajeno, incompatible o alterado.")
        self.validate_store(bundle["data"])
        with self.locked():
            damaged_path = next((p for p in (self.store_path, self.legacy_path, *self.record_files())
                                 if p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest() == damaged_sha256), None)
            if damaged_path is None:
                raise ValueError("El archivo cambió; no se recuperó.")
            if damaged_path.stat().st_size > self.config["maxStoreBytes"]:
                raise ValueError("Archivo dañado excede presupuesto; revisar límite antes de recuperar.")
            damaged = damaged_path.read_bytes()
            try:
                self.load()
            except (ValueError, KeyError, TypeError, UnicodeError):
                pass
            else:
                raise ValueError("El store es legible: usa restore para conservar decisiones e historial.")
            quarantine = inside(self.root, f".uames/recovery/{damaged_sha256}.json")
            if not quarantine.exists():
                atomic(quarantine, json_text({"sha256": damaged_sha256, "bytesHex": damaged.hex()}))
            backup = read_json(quarantine)
            if bytes.fromhex(backup["bytesHex"]) != damaged:
                raise ValueError("Respaldo dañado; se conserva el store sin cambios.")
            # Disaster recovery requires stopped writers; large revisions also invalidate normal old CAS tokens.
            epoch = time.time_ns()
            saved = deepcopy(bundle["data"])
            for record in saved["records"].values():
                record["revision"] = max(epoch, record["revision"]) + 1
            if damaged_path.parent == self.records_path:
                key = damaged_path.stem
                part = {"record": saved["records"].get(key),
                        "history": [h for h in saved["history"] if h["record"]["id"] == key]}
                if part["record"] or part["history"]:
                    atomic(damaged_path, json_text(part))
                else:
                    damaged_path.unlink()
            else:
                damaged_path.unlink()
            restored = self.load()
            if damaged_path == self.legacy_path:
                restored = saved
            restored["revision"] = max(epoch, restored["revision"]) + 1
            self.append_event(restored, "recover", snapshot=name, damagedSha256=damaged_sha256,
                              authorization=approval, warning="Changes since snapshot may require manual reconciliation.")
            self.save(restored)
        return {"recovered": name, "quarantine": quarantine.relative_to(self.root).as_posix(),
                "warning": "Conciliar decisiones posteriores al snapshot desde el respaldo; reiniciar lectores/escritores."}

    def forget(self, key, revision, reason):
        """Borra un registro cargado por error (dato sensible). Git conserva lo ya commiteado."""
        if not reason.strip():
            raise ValueError("Borrar requiere motivo.")
        safe(reason)
        with self.locked():
            data = self.load()
            record = data["records"][key]
            if record["revision"] != revision:
                raise ValueError("Conflicto de revisión; vuelve a leer antes de borrar.")
            if record["approval"] or (record["kind"] == "decision" and record["author"] == "user"):
                raise ValueError("Registro aprobado o decisión humana: requiere a la persona.")
            del data["records"][key]
            data["history"] = [h for h in data["history"] if h["record"]["id"] != key]
            data["events"] = [e for e in data["events"] if e.get("id") != key and key not in e.get("ids", [])]
            data["revision"] += 1
            self.append_event(data, "forget")
            self.save(data)
        return {"forgotten": key, "limit": "No borra commits previos ni snapshots; si era un secreto, rotarlo."}

    def restore(self, name, expected_revision, reason):
        if not re.fullmatch(r"[a-zA-Z0-9_-]+", name) or not reason.strip():
            raise ValueError("Nombre o motivo inválido.")
        safe(reason)
        bundle = read_json(inside(self.root, f".uames/snapshots/{name}.json"))
        if bundle["projectId"] != self.config.get("projectId") or fingerprint(bundle["data"]) != bundle["sha256"]:
            raise ValueError("Snapshot ajeno o alterado.")
        self.validate_store(bundle["data"])
        with self.locked():
            current = self.load()
            if current["revision"] != expected_revision:
                raise ValueError("Conflicto de revisión al restaurar.")
            if any(r["kind"] == "decision" and r["author"] == "user" and bundle["data"]["records"].get(k) != r for k, r in current["records"].items()):
                raise ValueError("Restauración alteraría decisiones humanas; conservarlas y crear una propuesta.")
            # Keep every removed/replaced version in the same atomic transaction.
            current["history"].extend({"at": now(), "reason": reason, "actor": "restore", "record": r}
                                      for r in current["records"].values())
            restored = deepcopy(bundle["data"]["records"])
            for key, record in restored.items():
                revisions = [h["record"]["revision"] for h in current["history"] if h["record"]["id"] == key]
                record["revision"] = max([record["revision"], *revisions]) + 1
            current["records"] = restored
            current["revision"] += 1
            self.append_event(current, "restore", snapshot=name, reason=reason)
            self.save(current)
        return {"revision": current["revision"], "restored": name}


def main():
    utf8_io()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("init", "audit", "metrics"):
        sub.add_parser(name)
    draft = sub.add_parser("draft")
    draft.add_argument("--title", required=True)
    draft.add_argument("--rule", required=True)
    draft.add_argument("--domain", default="universal")
    draft.add_argument("--scope", default="project")
    draft.add_argument("--kind", default="learning")
    draft.add_argument("--agent", default="")
    draft.add_argument("--run", default="")
    capture = sub.add_parser("capture")
    capture.add_argument("--file", required=True)
    amend = sub.add_parser("amend")
    amend.add_argument("--id", required=True)
    amend.add_argument("--revision", type=int, required=True)
    amend.add_argument("--file", required=True)
    amend.add_argument("--reason", required=True)
    show = sub.add_parser("show")
    show.add_argument("--id", required=True)
    transition = sub.add_parser("transition")
    transition.add_argument("--id", required=True)
    transition.add_argument("--state", choices=STATES, required=True)
    transition.add_argument("--revision", type=int, required=True)
    transition.add_argument("--reason", required=True)
    transition.add_argument("--evidence-file")
    transition.add_argument("--approval")
    transition.add_argument("--actor", choices=["user", "agent"], default="agent")
    retrieve = sub.add_parser("retrieve")
    retrieve.add_argument("--domain", default="universal")
    retrieve.add_argument("--signal", action="append", default=[])
    retrieve.add_argument("--agent", default="")
    retrieve.add_argument("--run", default="")
    retrieve.add_argument("--max-chars", type=int)
    retrieve.add_argument("--log", action="store_true")
    for name in ("snapshot", "restore"):
        sp = sub.add_parser(name)
        sp.add_argument("--name", required=True)
        if name == "restore":
            sp.add_argument("--revision", type=int, required=True)
            sp.add_argument("--reason", required=True)
    recover = sub.add_parser("recover")
    recover.add_argument("--name", required=True)
    recover.add_argument("--damaged-sha256", required=True)
    recover.add_argument("--approval", required=True)
    export = sub.add_parser("export")
    export.add_argument("--id", required=True)
    export.add_argument("--reviewed", action="store_true")
    imp = sub.add_parser("import")
    imp.add_argument("--file", required=True)
    imp.add_argument("--reviewed", action="store_true")
    usage = sub.add_parser("usage")
    usage.add_argument("--id", required=True)
    usage.add_argument("--artifact", required=True)
    usage.add_argument("--result", required=True)
    usage.add_argument("--explanation", required=True)
    note = sub.add_parser("note")
    note.add_argument("--title", required=True)
    note.add_argument("--rule", required=True)
    note.add_argument("--domain", default="universal")
    note.add_argument("--signal", action="append", default=[])
    note.add_argument("--problem", default="")
    note.add_argument("--ref", action="append", default=[])
    note.add_argument("--kind", default="learning")
    sub.add_parser("brief")
    forget = sub.add_parser("forget")
    forget.add_argument("--id", required=True)
    forget.add_argument("--revision", type=int, required=True)
    forget.add_argument("--reason", required=True)
    sha = sub.add_parser("hash")
    sha.add_argument("--file", required=True)
    a = p.parse_args()
    try:
        memory = Memory(a.root)
        if a.cmd == "note":
            result = memory.note(a.title, a.rule, a.domain, a.signal, a.problem, a.ref, a.kind)
        elif a.cmd == "forget":
            result = memory.forget(a.id, a.revision, a.reason)
        elif a.cmd == "brief":
            result = memory.brief()
        elif a.cmd == "hash":
            result = {"sha256": evidence_digest(inside(memory.root, a.file))}
        elif a.cmd == "draft":
            result = memory.draft(a.title, a.rule, a.domain, a.scope, a.kind, agent=a.agent, run=a.run)
        elif a.cmd in ("init", "audit", "metrics"):
            result = getattr(memory, a.cmd)()
        elif a.cmd == "capture":
            result = memory.capture(read_json(inside(memory.root, a.file)))
        elif a.cmd == "amend":
            result = memory.amend(a.id, a.revision, read_json(inside(memory.root, a.file)), a.reason)
        elif a.cmd == "transition":
            result = memory.transition(a.id, a.state, a.revision, a.reason,
                                       read_json(inside(memory.root, a.evidence_file)) if a.evidence_file else None,
                                       a.approval, a.actor)
        elif a.cmd == "retrieve":
            result = memory.retrieve(a.domain, a.signal, a.agent, a.run, a.max_chars, a.log)
        elif a.cmd == "show":
            result = memory.load()["records"][a.id]
        elif a.cmd == "export":
            result = memory.export_record(a.id, a.reviewed)
        elif a.cmd == "import":
            result = memory.import_record(read_json(inside(memory.root, a.file)), a.reviewed)
        elif a.cmd == "snapshot":
            result = memory.snapshot(a.name)
        elif a.cmd == "restore":
            result = memory.restore(a.name, a.revision, a.reason)
        elif a.cmd == "recover":
            result = memory.recover(a.name, a.damaged_sha256, a.approval)
        elif a.cmd == "usage":
            result = memory.usage(a.id, a.artifact, a.result, a.explanation)
        safe(result)
        print(json_text(result))
        return 0
    except (ValueError, OSError, KeyError, TypeError) as exc:
        # Do not echo payloads on parser/schema failures.
        print(f"UAMES: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

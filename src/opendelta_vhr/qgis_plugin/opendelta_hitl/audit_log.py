# SPDX-License-Identifier: GPL-3.0-or-later
"""Pure-Python immutable HITL audit trail for QGIS state-analyst reviews (zero OCR legal decision)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ALLOWED_HITL_DECISIONS: frozenset[str] = frozenset(
    {
        "APROVADO_HITL",
        "REJEITADO_HITL",
        "PENDENTE_JANELA_OPTICA",
        "PROTOCOLO_ESTADUAL_ANEXADO",
        "APROVAR_DELTA_V1",
        "REJEITAR_PEDIR_VHR",
        "ANEXAR_PROTOCOLO_ESTADUAL",
    }
)


@dataclass(frozen=True)
class HITLAuditEntry:
    """Single immutable human-in-the-loop review event chained by SHA-256."""

    timestamp_utc: str
    delta_id: str
    cod_imovel: str
    ref_base_version_id: str
    decision: str
    analyst_id: str
    oema_protocol: str
    technical_note: str
    prev_entry_sha256: str
    entry_sha256: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def append_hitl_decision(
    log_path: Path,
    delta_id: str,
    cod_imovel: str,
    ref_base_version_id: str,
    decision: str,
    analyst_id: str,
    oema_protocol: str = "",
    technical_note: str = "",
) -> HITLAuditEntry:
    """Append a human analyst decision to an append-only hash-chained JSONL audit log.

    Enforces explicit human identity and allowed HITL states. Never makes automated
    OCR-based legal determinations.
    """
    if decision not in ALLOWED_HITL_DECISIONS:
        raise ValueError(f"Decisão HITL inválida '{decision}'. Permitidas: {sorted(ALLOWED_HITL_DECISIONS)}")
    if not analyst_id.strip():
        raise ValueError("Identificador do analista humano (analyst_id) é obrigatório para auditoria HITL.")

    prev_hash = "GENESIS"
    if log_path.exists():
        lines = [ln for ln in log_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if lines:
            last = json.loads(lines[-1])
            prev_hash = str(last.get("entry_sha256", "GENESIS"))

    ts = datetime.now(timezone.utc).isoformat()
    payload = {
        "timestamp_utc": ts,
        "delta_id": delta_id,
        "cod_imovel": cod_imovel,
        "ref_base_version_id": ref_base_version_id,
        "decision": decision,
        "analyst_id": analyst_id.strip(),
        "oema_protocol": oema_protocol.strip(),
        "technical_note": technical_note.strip(),
        "prev_entry_sha256": prev_hash,
    }
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    entry_hash = hashlib.sha256(canonical).hexdigest()

    entry = HITLAuditEntry(**payload, entry_sha256=entry_hash)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry.to_dict(), ensure_ascii=False) + "\n")
    return entry


def verify_hitl_audit_chain(log_path: Path) -> tuple[bool, int]:
    """Verify cryptographic hash-chain integrity of a HITL audit log."""
    if not log_path.exists():
        return True, 0
    lines = [ln for ln in log_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    expected_prev = "GENESIS"
    for idx, line in enumerate(lines):
        rec = json.loads(line)
        if rec.get("prev_entry_sha256") != expected_prev:
            return False, idx
        stored_hash = rec.pop("entry_sha256", "")
        recomputed = hashlib.sha256(
            json.dumps(rec, sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest()
        if recomputed != stored_hash:
            return False, idx
        expected_prev = stored_hash
    return True, len(lines)

"""dbcshadow - DBC message-id shadow conflict detector.

Zero dependency. Distinct detector; shared evidence-first report core.
Every finding carries source, line, rule id and a truncated raw evidence line.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from ._core import (SEVERITIES, SEV_ORDER, Finding, Report, Rule, build_report,
                    make, passes, render_json, render_text)

RULES: tuple[Rule, ...] = (
    Rule("DS001", 'duplicate CAN id conflict', "critical", 'same CAN id declared with different signals'),
    Rule("DS002", 'duplicate message name', "high", 'two messages share a name but differ in id'),
    Rule("DS003", 'signal bit overflow', "high", 'signal start+length exceeds 64-bit frame'),
    Rule("DS004", 'duplicate signal in message', "medium", 'signal name repeated within one message'),
)
RULE_BY_ID = {r.id: r for r in RULES}


_MSG_RE = re.compile(r"^BO_\s+(\d+)\s+(\w+)\s*:\s*(\d+)\s+")
_SIG_RE = re.compile(r"^\s*SG_\s+(\w+)\s*:\s*(\d+)\|(\d+)@")


def audit_text(text: str, source: str = "engine.dbc") -> Report:
    findings = []
    id_line = {}
    name_line = {}
    seen_names = {}
    current_msg = ""
    msg_signals = {}
    for i, raw in enumerate(text.splitlines(), 1):
        m = _MSG_RE.match(raw)
        if m:
            cid, name, _ = m.group(1), m.group(2), int(m.group(3))
            if cid in id_line and name_line[cid] != name:
                findings.append(make(RULE_BY_ID, source, i, "DS001",
                                     f"id=0x{int(cid):X} conflicts with line {id_line[cid]}"))
            else:
                id_line[cid] = i
                name_line[cid] = name
            if name in seen_names and seen_names[name] != cid:
                findings.append(make(RULE_BY_ID, source, i, "DS002", f"name={name} reused"))
            seen_names.setdefault(name, cid)
            current_msg = name
            msg_signals.setdefault(current_msg, set())
            continue
        s = _SIG_RE.match(raw)
        if s:
            signame, start, length = s.group(1), int(s.group(2)), int(s.group(3))
            if start + length > 64:
                findings.append(make(RULE_BY_ID, source, i, "DS003",
                                     f"{signame} {start}+{length} > 64"))
            if current_msg:
                if signame in msg_signals[current_msg]:
                    findings.append(make(RULE_BY_ID, source, i, "DS004",
                                         f"duplicate signal {signame} in {current_msg}"))
                msg_signals[current_msg].add(signame)
    return build_report(findings, scanned=len(text.splitlines()))


def audit_file(path, *extra):
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except OSError as exc:
        report = Report()
        report.errors.append(str(exc))
        return report
    return audit_text(text, path.replace("\\", "/").split("/")[-1], *extra)

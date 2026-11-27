from __future__ import annotations

import base64
import re

# Caldera default bootstrap ability 43b3754c-def4-4699-a673-1d85648fda6a — "Clear and avoid logs"
CLEAR_HISTORY_PATTERNS = (
    re.compile(r"Clear-History", re.IGNORECASE),
    re.compile(r"PSReadLine", re.IGNORECASE),
    re.compile(r"ConsoleHost_history", re.IGNORECASE),
    re.compile(r"HistorySavePath", re.IGNORECASE),
    re.compile(r"Remove-Item.*History", re.IGNORECASE | re.DOTALL),
)


def is_clear_history_bootstrap(command_b64: str) -> bool:
    try:
        cmd = base64.b64decode(command_b64).decode("utf-8", errors="replace")
    except (ValueError, TypeError):
        return False
    return any(p.search(cmd) for p in CLEAR_HISTORY_PATTERNS)


def skipped_bootstrap_result(link_id: str) -> dict:
    msg = b"Skipped bootstrap ability (history clear) via Volvagia skip_caldera_bootstrap"
    return {
        "id": link_id,
        "output": base64.b64encode(msg).decode("ascii"),
        "stderr": base64.b64encode(b"").decode("ascii"),
        "exit_code": "0",
        "status": 0,
        "pid": 0,
    }
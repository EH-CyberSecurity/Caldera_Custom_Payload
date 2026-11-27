from __future__ import annotations

import base64
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from volvagia.exec_proc import run_proc
from volvagia.exec_shellcode import SHELLCODE_EXECUTOR, run_shellcode


def decode_command(command_b64: str) -> str:
    return base64.b64decode(command_b64).decode("utf-8", errors="replace")


def default_executors(platform: str | None = None) -> list[str]:
    plat = platform or ("windows" if sys.platform == "win32" else "linux")
    if plat == "windows":
        names = ["psh", "cmd", "proc"]
        if sys.platform == "win32":
            names.append(SHELLCODE_EXECUTOR)
        return names
    return ["sh", "proc"]


def run_instruction(
    executor: str,
    command_b64: str,
    timeout: int,
    payload_dir: Path,
) -> dict[str, Any]:
    command = decode_command(command_b64)
    cwd = str(payload_dir)

    if executor == "proc":
        return run_proc(command, timeout, payload_dir)

    if executor == SHELLCODE_EXECUTOR or executor.startswith("shellcode_"):
        return run_shellcode(command)

    shell_timeout = timeout or 60
    if executor == "psh":
        proc, child_pid = _run_shell(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-ExecutionPolicy",
                "Bypass",
                "-Command",
                command,
            ],
            cwd,
            shell_timeout,
        )
    elif executor == "cmd":
        proc, child_pid = _run_shell(["cmd.exe", "/c", command], cwd, shell_timeout)
    elif executor == "sh":
        proc, child_pid = _run_shell(
            ["/bin/sh", "-c", command],
            cwd,
            shell_timeout,
            use_win_flags=False,
        )
    else:
        msg = f"unsupported executor: {executor}"
        return _result(output=b"", stderr=msg.encode(), exit_code=-1, status=1, pid=0)

    rc = proc.returncode if proc.returncode is not None else -1
    status = 0 if rc == 0 else 1
    return _result(
        output=proc.stdout or b"",
        stderr=proc.stderr or b"",
        exit_code=rc,
        status=status,
        pid=child_pid,
    )


def _run_shell(
    argv: list[str],
    cwd: str,
    timeout: int,
    *,
    use_win_flags: bool = True,
) -> tuple[subprocess.CompletedProcess, int]:
    flags = _win_flags() if use_win_flags else 0
    with subprocess.Popen(
        argv,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        creationflags=flags,
    ) as popen:
        child_pid = popen.pid or os.getpid()
        try:
            stdout, stderr = popen.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            popen.kill()
            stdout, stderr = popen.communicate()
            return subprocess.CompletedProcess(argv, -1, stdout, stderr), child_pid
        rc = popen.wait()
        return subprocess.CompletedProcess(argv, rc, stdout, stderr), child_pid


def _win_flags() -> int:
    if sys.platform == "win32":
        return subprocess.CREATE_NO_WINDOW  # type: ignore[attr-defined]
    return 0


def _result(
    *,
    output: bytes,
    stderr: bytes,
    exit_code: int | str,
    status: int,
    pid: int | str,
) -> dict[str, Any]:
    return {
        "output": base64.b64encode(output).decode("ascii"),
        "stderr": base64.b64encode(stderr).decode("ascii"),
        "exit_code": str(exit_code),
        "status": status,
        "pid": pid,
    }


def default_payload_dir() -> Path:
    if sys.platform == "win32":
        base = Path.home() / "AppData" / "Local" / "Volvagia" / "payloads"
    else:
        base = Path.home() / ".volvagia" / "payloads"
    base.mkdir(parents=True, exist_ok=True)
    return base
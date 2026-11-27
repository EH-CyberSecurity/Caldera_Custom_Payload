from __future__ import annotations

import os
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any

SUCCESS_EXIT = "0"
ERROR_EXIT = "-1"
TIMEOUT_STATUS = 124


def _creationflags() -> int:
    if sys.platform == "win32":
        return subprocess.CREATE_NO_WINDOW  # type: ignore[attr-defined]
    return 0


def _parse_command_line(command: str) -> tuple[str, list[str]]:
    if sys.platform == "win32":
        command = command.replace("\\", "\\\\")
    parts = shlex.split(command, posix=(sys.platform != "win32"))
    if not parts:
        raise ValueError("empty command")
    return parts[0], parts[1:]


def run_proc(command: str, timeout: int, payload_dir: Path) -> dict[str, Any]:
    cwd = str(payload_dir)
    try:
        exe_path, exe_args = _parse_command_line(command)
    except ValueError as exc:
        return _proc_result(
            stdout=b"",
            stderr=str(exc).encode(),
            exit_code=ERROR_EXIT,
            status=1,
            pid="1",
        )

    delete_cmd = "del" if sys.platform == "win32" else "rm"
    if exe_path == delete_cmd:
        return _delete_files(exe_args)

    if exe_path == "exec-background":
        if not exe_args:
            return _proc_result(
                stdout=b"",
                stderr=b"exec-background requires executable path",
                exit_code=ERROR_EXIT,
                status=1,
                pid="1",
            )
        bg_exe, bg_args = exe_args[0], exe_args[1:]
        return _run_background(bg_exe, bg_args, cwd)

    return _run_standard(exe_path, exe_args, timeout, cwd)


def _delete_files(files: list[str]) -> dict[str, Any]:
    out_lines: list[str] = []
    err_lines: list[str] = []
    exit_code = SUCCESS_EXIT
    status = 0
    for path in files:
        try:
            os.remove(path)
            out_lines.append(f"Removed file {path}.")
        except OSError as exc:
            err_lines.append(f"Failed to remove {path}: {exc}")
            exit_code = ERROR_EXIT
            status = 1
    return _proc_result(
        stdout="\n".join(out_lines).encode(),
        stderr="\n".join(err_lines).encode(),
        exit_code=exit_code,
        status=status,
        pid=str(os.getpid()),
    )


def _run_background(exe_path: str, exe_args: list[str], cwd: str) -> dict[str, Any]:
    try:
        handle = subprocess.Popen(
            [exe_path, *exe_args],
            cwd=cwd,
            creationflags=_creationflags(),
        )
    except OSError as exc:
        return _proc_result(
            stdout=b"",
            stderr=str(exc).encode(),
            exit_code=ERROR_EXIT,
            status=1,
            pid="1",
        )
    msg = (
        f"Executed background process {exe_path} with PID {handle.pid} "
        f"and args: {', '.join(exe_args)}"
    )
    return _proc_result(
        stdout=msg.encode(),
        stderr=b"",
        exit_code=SUCCESS_EXIT,
        status=0,
        pid=str(handle.pid),
    )


def _run_standard(exe_path: str, exe_args: list[str], timeout: int, cwd: str) -> dict[str, Any]:
    timeout = timeout or 60
    flags = _creationflags()
    argv = [exe_path, *exe_args]
    try:
        with subprocess.Popen(
            argv,
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            creationflags=flags,
        ) as popen:
            child_pid = str(popen.pid or os.getpid())
            try:
                stdout, stderr = popen.communicate(timeout=timeout)
            except subprocess.TimeoutExpired:
                popen.kill()
                stdout, stderr = popen.communicate()
                stdout = b"Timeout reached, process killed\n" + (stdout or b"")
                return _proc_result(
                    stdout=stdout,
                    stderr=stderr or b"",
                    exit_code=ERROR_EXIT,
                    status=TIMEOUT_STATUS,
                    pid=child_pid,
                )
            rc = popen.wait()
    except OSError as exc:
        return _proc_result(
            stdout=b"",
            stderr=str(exc).encode(),
            exit_code=ERROR_EXIT,
            status=1,
            pid="1",
        )

    status = 0 if rc == 0 else 1
    return _proc_result(
        stdout=stdout or b"",
        stderr=stderr or b"",
        exit_code=str(rc),
        status=status,
        pid=child_pid,
    )


def _proc_result(
    *,
    stdout: bytes,
    stderr: bytes,
    exit_code: str,
    status: int,
    pid: str,
) -> dict[str, Any]:
    import base64

    return {
        "output": base64.b64encode(stdout).decode("ascii"),
        "stderr": base64.b64encode(stderr).decode("ascii"),
        "exit_code": exit_code,
        "status": status,
        "pid": pid if pid.isdigit() else pid,
    }
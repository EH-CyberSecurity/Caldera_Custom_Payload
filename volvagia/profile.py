from __future__ import annotations

import os
import random
import socket
import string
import sys
from pathlib import Path


def _local_ipv4() -> list[str]:
    addrs: list[str] = []
    try:
        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            ip = info[4][0]
            if not ip.startswith("127."):
                addrs.append(ip)
    except OSError:
        pass
    if not addrs:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect(("8.8.8.8", 80))
                addrs.append(s.getsockname()[0])
        except OSError:
            pass
    return addrs or ["127.0.0.1"]


def generate_paw(length: int = 14) -> str:
    alphabet = string.ascii_lowercase + string.digits
    return "".join(random.choice(alphabet) for _ in range(length))


def build_profile(
    *,
    server: str,
    group: str,
    paw: str | None,
    platform: str,
    executors: list[str],
    contact: str = "http",
) -> dict:
    exe = Path(sys.argv[0]).resolve()
    paw_val = paw or generate_paw()
    return {
        "paw": paw_val,
        "server": server.rstrip("/"),
        "group": group,
        "host": socket.gethostname(),
        "contact": contact,
        "username": os.environ.get("USERNAME") or os.environ.get("USER") or "unknown",
        "architecture": _normalize_arch(os.environ.get("PROCESSOR_ARCHITECTURE", "amd64")),
        "platform": platform,
        "location": str(exe),
        "pid": os.getpid(),
        "ppid": os.getppid(),
        "executors": executors,
        "privilege": "Elevated" if _is_admin() else "User",
        "exe_name": exe.name,
        "proxy_receivers": {},
        "deadman_enabled": False,
        "host_ip_addrs": _local_ipv4(),
        "upstream_dest": server.rstrip("/"),
    }


def trimmed_profile(full: dict) -> dict:
    return {
        "paw": full["paw"],
        "server": full["server"],
        "platform": full["platform"],
        "host": full["host"],
        "contact": full["contact"],
        "upstream_dest": full["upstream_dest"],
    }


def _normalize_arch(raw: str) -> str:
    mapping = {"AMD64": "amd64", "x86": "386", "ARM64": "arm64"}
    return mapping.get(raw.upper(), raw.lower())


def _is_admin() -> bool:
    if sys.platform != "win32":
        return os.geteuid() == 0
    try:
        import ctypes

        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False
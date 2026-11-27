from __future__ import annotations

import argparse
import logging
import sys


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Volvagia — MITRE Caldera HTTP agent (authorized adversary emulation / purple team only)",
    )
    parser.add_argument(
        "-server",
        "--server",
        required=True,
        help="Caldera HTTP URL, e.g. http://10.16.1.19:8888",
    )
    parser.add_argument("-group", default="red", help="Agent group (default: red)")
    parser.add_argument(
        "-platform",
        default="windows" if sys.platform == "win32" else "linux",
        help="Caldera platform string (windows, linux, darwin)",
    )
    parser.add_argument(
        "-executors",
        default=None,
        help="Comma-separated executors (default: psh,cmd,proc,shellcode_amd64 on Windows)",
    )
    parser.add_argument("-paw", default=None, help="Optional fixed paw (default: random)")
    parser.add_argument(
        "-userAgent",
        "--user-agent",
        default="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        help="HTTP User-Agent for beacon traffic",
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="Debug logging to stderr")
    parser.add_argument(
        "-insecure",
        action="store_true",
        help="Disable TLS certificate verification (HTTPS C2 only)",
    )
    parser.add_argument(
        "-allow-bootstrap",
        action="store_true",
        help="Run Caldera bootstrap abilities (default: skip history-clear bootstrap)",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    from volvagia.agent import VolvagiaAgent
    from volvagia.executor import default_executors

    if args.executors:
        executors = [e.strip() for e in args.executors.split(",") if e.strip()]
    else:
        executors = default_executors(args.platform)

    VolvagiaAgent(
        server=args.server,
        group=args.group,
        platform=args.platform,
        executors=executors,
        paw=args.paw,
        user_agent=args.user_agent,
        verify_tls=not args.insecure,
        skip_caldera_bootstrap=not args.allow_bootstrap,
    ).run_forever()


if __name__ == "__main__":
    main()
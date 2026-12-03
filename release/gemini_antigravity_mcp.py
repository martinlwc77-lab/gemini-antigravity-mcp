#!/usr/bin/env python3
"""Community stdio MCP connector: Gemini Desktop (Task mode) -> local Antigravity CLI (agy).

Standard library only. Not an official Google, Gemini, or Antigravity product.
"""

from __future__ import annotations

import json
import os
import pwd
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

SERVER_NAME = "gemini-antigravity-mcp"
SERVER_VERSION = "1.0.0"
PROTOCOL_FALLBACK = "2024-11-05"

TOOLS = [
    {
        "name": "check_antigravity_env",
        "description": (
            "Read-only check: whether the standalone Antigravity CLI (agy) is installed "
            "on this Mac, and print its version. Does not read credentials."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    {
        "name": "ask_antigravity",
        "description": (
            "Send a concise prompt to the local Antigravity CLI (agy -p) in an optional "
            "workspace directory and return its response."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "prompt": {
                    "type": "string",
                    "description": "The exact task or question to send to Antigravity CLI.",
                },
                "workspace_dir": {
                    "type": "string",
                    "description": "Optional absolute directory path to run agy inside.",
                },
                "timeout_seconds": {
                    "type": "integer",
                    "description": "Execution timeout in seconds (10-600, default 300).",
                },
            },
            "required": ["prompt"],
            "additionalProperties": False,
        },
    },
]


def get_real_user_home() -> Path:
    try:
        pw_dir = pwd.getpwuid(os.getuid()).pw_dir
        if pw_dir:
            return Path(pw_dir)
    except Exception:
        pass
    return Path.home()


def build_clean_env() -> dict[str, str]:
    real_home = get_real_user_home()
    env = os.environ.copy()
    env["HOME"] = str(real_home)
    extra_paths = [
        str(real_home / ".local" / "bin"),
        str(real_home / ".gemini" / "bin"),
        "/opt/homebrew/bin",
        "/usr/local/bin",
        "/usr/bin",
        "/bin",
        "/usr/sbin",
        "/sbin",
    ]
    merged: list[str] = []
    for item in extra_paths + env.get("PATH", "").split(":"):
        if item and item not in merged:
            merged.append(item)
    env["PATH"] = ":".join(merged)
    return env


def is_electron_app_binary(path: Path) -> bool:
    try:
        resolved = str(path.resolve())
        return "Antigravity.app" in resolved
    except Exception:
        return "Antigravity.app" in str(path)


def find_agy_binary(env: dict[str, str]) -> dict[str, Any]:
    real_home = Path(env["HOME"])
    candidates: list[Path] = []

    override = os.environ.get("AGY_BIN")
    if override:
        candidates.append(Path(override))

    candidates.extend(
        [
            real_home / ".local" / "bin" / "agy",
            real_home / ".gemini" / "bin" / "agy",
            Path("/opt/homebrew/bin/agy"),
            Path("/usr/local/bin/agy"),
        ]
    )

    which_agy = shutil.which("agy", path=env.get("PATH", ""))
    if which_agy:
        found = Path(which_agy)
        if found not in candidates:
            candidates.append(found)

    found_cli: str | None = None
    found_ide_bin: str | None = None
    checked: list[str] = []
    permission_denied: list[str] = []

    for cand in candidates:
        cand_str = str(cand)
        if cand_str in checked:
            continue
        checked.append(cand_str)
        try:
            is_exec = cand.exists() and os.access(cand_str, os.X_OK)
        except OSError:
            permission_denied.append(cand_str)
            continue
        if not is_exec:
            continue
        if is_electron_app_binary(cand):
            if not found_ide_bin:
                found_ide_bin = cand_str
            continue
        found_cli = cand_str
        break

    app_path = Path("/Applications/Antigravity.app")
    try:
        app_installed: Any = "Yes" if app_path.exists() else "No"
    except OSError:
        app_installed = "Unknown (permission denied)"

    return {
        "cli_path": found_cli,
        "ide_symlink_path": found_ide_bin,
        "app_installed": app_installed,
        "checked_paths": checked,
        "permission_denied": permission_denied,
        "real_home": str(real_home),
    }


def tool_check_env(_args: dict[str, Any]) -> str:
    env = build_clean_env()
    info = find_agy_binary(env)
    lines = [
        f"Real user home: {info['real_home']}",
        f"Antigravity.app installed: {info['app_installed']}",
        f"Antigravity CLI (agy) found: {info['cli_path'] or 'Not found'}",
    ]
    if info["permission_denied"]:
        lines.append("Permission denied paths: " + ", ".join(info["permission_denied"]))
    if info["ide_symlink_path"]:
        lines.append(
            f"Note: IDE symlink detected at {info['ide_symlink_path']} "
            "(skipped because Antigravity.app is the GUI editor, not the standalone CLI)."
        )

    if info["cli_path"]:
        try:
            proc = subprocess.run(
                [info["cli_path"], "--version"],
                env=env,
                capture_output=True,
                text=True,
                timeout=15,
            )
            ver_out = (proc.stdout or proc.stderr or "").strip()
            lines.append(f"agy --version (exit {proc.returncode}): {ver_out}")
        except Exception as exc:
            lines.append(f"agy --version failed: {exc}")
    else:
        lines.append("Checked paths: " + ", ".join(info["checked_paths"]))
        lines.append(
            "Next step: install the standalone Antigravity CLI (agy) yourself, "
            "then sign in once interactively in Terminal before dispatching tasks."
        )
    return "\n".join(lines)


def tool_ask_antigravity(args: dict[str, Any]) -> str:
    prompt = str(args.get("prompt", "")).strip()
    if not prompt:
        raise ValueError("Missing required parameter: prompt")

    workspace_dir = args.get("workspace_dir")
    timeout_sec = int(args.get("timeout_seconds", 300))
    timeout_sec = max(10, min(timeout_sec, 600))

    env = build_clean_env()
    info = find_agy_binary(env)
    cli_path = info["cli_path"]
    if not cli_path:
        raise RuntimeError(
            "Standalone Antigravity CLI (agy) was not found. "
            "Run check_antigravity_env first to see installation details."
        )

    cwd = str(workspace_dir) if workspace_dir else None
    if cwd and not os.path.isdir(cwd):
        raise ValueError(f"workspace_dir does not exist or is not a directory: {cwd}")

    proc = subprocess.run(
        [cli_path, "-p", prompt],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout_sec,
    )

    parts: list[str] = []
    if proc.stdout and proc.stdout.strip():
        parts.append(proc.stdout.strip())
    if proc.stderr and proc.stderr.strip():
        parts.append(f"[stderr]\n{proc.stderr.strip()}")
    combined = "\n\n".join(parts) if parts else "(no output)"

    if proc.returncode != 0:
        raise RuntimeError(f"agy exited with code {proc.returncode}:\n{combined}")
    return combined


def send_message(payload: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def handle_request(req: dict[str, Any]) -> dict[str, Any] | None:
    method = req.get("method")
    req_id = req.get("id")
    params = req.get("params") or {}

    if req_id is None:
        return None

    if method == "initialize":
        client_version = params.get("protocolVersion") or PROTOCOL_FALLBACK
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": client_version,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}

    if method == "tools/call":
        tool_name = params.get("name")
        arguments = params.get("arguments") or {}
        try:
            if tool_name == "check_antigravity_env":
                text = tool_check_env(arguments)
            elif tool_name == "ask_antigravity":
                text = tool_ask_antigravity(arguments)
            else:
                raise ValueError(f"Unknown tool: {tool_name}")
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": text}],
                    "isError": False,
                },
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": f"Error: {exc}"}],
                    "isError": True,
                },
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def main() -> None:
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as exc:
            send_message(
                {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": f"Parse error: {exc}"},
                }
            )
            continue

        resp = handle_request(req)
        if resp is not None:
            send_message(resp)


if __name__ == "__main__":
    main()

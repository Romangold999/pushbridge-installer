#!/usr/bin/env python3
"""Initialize a customer's isolated local PushBridge identity and config."""
from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path.home() / ".config" / "pushbridge"
APP = Path.home() / ".local" / "share" / "pushbridge"
KEY = Path.home() / ".ssh" / "pushbridge_ed25519"
KNOWN = ROOT / "known_hosts"
CONFIG = ROOT / "config.json"
HOST_KEY = "proxy.tunnl.gg ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIN3HFkIcqgWI6Sa1E31KiUbcfcrX/5MZl4LnaQnUYL8K"
EXPECTED_FINGERPRINT = "SHA256:5uQ6VobmUpY4wyMmm5jnAwFtt3aX06WYDDM4ER+2WUw"


def run(args: list[str], *, input_text: str | None = None) -> str:
    result = subprocess.run(args, input=input_text, text=True, capture_output=True)
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout or "command failed")[-1000:])
    return result.stdout.strip()


def initialize(repo: str, branch: str = "push-bridge") -> dict:
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        raise ValueError("Repository must be owner/name.")
    if not re.fullmatch(r"[A-Za-z0-9._/-]{1,200}", branch) or ".." in branch.split("/"):
        raise ValueError("Invalid branch name.")
    for binary in ("gh", "ssh", "ssh-keygen", "python"):
        if not shutil.which(binary):
            raise RuntimeError(f"Required command missing: {binary}")
    prefix = os.environ.get("PREFIX", "")
    if not prefix.startswith("/data/data/com.termux/files/usr"):
        raise RuntimeError("This installer must run inside Android Termux.")
    daemon_source = Path(__file__).with_name("bridge.py")
    agent_source = Path(__file__).with_name("agent_loop.py")
    rollback_source = Path(__file__).with_name("rollback-agent-loop.sh")
    maintenance_source = Path(__file__).with_name("maintenance.py")
    if not daemon_source.is_file():
        raise RuntimeError("Portable daemon file is missing beside setup.py.")
    if not agent_source.is_file() or not rollback_source.is_file() or not maintenance_source.is_file():
        raise RuntimeError("Agent Loop sidecar or rollback script is missing.")
    run(["gh", "auth", "status", "--hostname", "github.com"])
    metadata = json.loads(run(["gh", "api", f"repos/{repo}"]))
    if metadata.get("private") is not False or metadata.get("visibility") != "public":
        raise RuntimeError("Customer repository is not confirmed PUBLIC; setup stopped.")

    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(ROOT, 0o700)
    APP.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(APP, 0o700)
    KEY.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(KEY.parent, 0o700)

    if CONFIG.exists():
        existing = json.loads(CONFIG.read_text(encoding="utf-8"))
        if existing.get("repo") != repo:
            raise RuntimeError("A different PushBridge identity already exists here; refusing to overwrite it.")
        raise RuntimeError("This PushBridge identity is already initialized; refusing to overwrite its keys or state.")

    if KEY.exists() or Path(str(KEY) + ".pub").exists():
        raise RuntimeError("A key already exists at the PushBridge key path; refusing to reuse it.")

    try:
        run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(KEY)])
        os.chmod(KEY, 0o600)
        os.chmod(Path(str(KEY) + ".pub"), 0o644)

        with tempfile.NamedTemporaryFile("w", encoding="utf-8", delete=False) as host_file:
            host_file.write(HOST_KEY + "\n")
            host_path = Path(host_file.name)
        try:
            fingerprint = run(["ssh-keygen", "-lf", str(host_path), "-E", "sha256"])
        finally:
            host_path.unlink(missing_ok=True)
        if EXPECTED_FINGERPRINT not in fingerprint:
            raise RuntimeError("Pinned tunnl.gg host key fingerprint mismatch.")

        KNOWN.write_text(HOST_KEY + "\n", encoding="utf-8")
        os.chmod(KNOWN, 0o600)
    except Exception:
        KEY.unlink(missing_ok=True)
        Path(str(KEY) + ".pub").unlink(missing_ok=True)
        KNOWN.unlink(missing_ok=True)
        raise
    config = {
        "version": 1,
        "repo": repo,
        "branch": branch,
        "device_id": secrets.token_hex(16),
        "ssh_key": str(KEY),
        "known_hosts": str(KNOWN),
        "tunnel_url": None,
        "tunnel_mode": "pending_registration",
    }
    temporary = Path(str(CONFIG) + ".tmp")
    temporary.write_text(json.dumps(config, indent=2), encoding="utf-8")
    os.chmod(temporary, 0o600)
    temporary.replace(CONFIG)

    daemon_target = APP / "bridge.py"
    daemon_target.write_text(daemon_source.read_text(encoding="utf-8"), encoding="utf-8")
    os.chmod(daemon_target, 0o700)

    # Install Agent Loop as an independent sidecar. The daemon, tunnel and
    # GitHub Actions workflow are deliberately not modified by this feature.
    agent_target = APP / "agent_loop.py"
    agent_target.write_text(agent_source.read_text(encoding="utf-8"), encoding="utf-8")
    os.chmod(agent_target, 0o700)
    rollback_target = APP / "rollback-agent-loop.sh"
    rollback_target.write_text(rollback_source.read_text(encoding="utf-8"), encoding="utf-8")
    os.chmod(rollback_target, 0o700)
    maintenance_target = APP / "maintenance.py"
    maintenance_target.write_text(maintenance_source.read_text(encoding="utf-8"), encoding="utf-8")
    os.chmod(maintenance_target, 0o700)

    maintenance_launcher = Path(prefix) / "bin" / "pushbridge-maintenance"
    maintenance_launcher.write_text("""#!/data/data/com.termux/files/usr/bin/bash
set -Eeuo pipefail
exec python "$HOME/.local/share/pushbridge/maintenance.py" "$@"
""", encoding="utf-8")
    os.chmod(maintenance_launcher, 0o700)

    agent_launcher = Path(prefix) / "bin" / "pushbridge-agent"
    agent_launcher.write_text("""#!/data/data/com.termux/files/usr/bin/bash
set -Eeuo pipefail
exec python "$HOME/.local/share/pushbridge/agent_loop.py" "$@"
""", encoding="utf-8")
    os.chmod(agent_launcher, 0o700)

    rollback_launcher = Path(prefix) / "bin" / "rollback-agent-loop"
    rollback_launcher.write_text("""#!/data/data/com.termux/files/usr/bin/bash
set -Eeuo pipefail
exec bash "$HOME/.local/share/pushbridge/rollback-agent-loop.sh"
""", encoding="utf-8")
    os.chmod(rollback_launcher, 0o700)

    launcher = Path(prefix) / "bin" / "pushbridge"
    launcher.write_text("""#!/data/data/com.termux/files/usr/bin/bash
set -Eeuo pipefail
ROOT="$HOME/.config/pushbridge"
APP="$HOME/.local/share/pushbridge"
PID="$ROOT/daemon.pid"
LOG="$ROOT/bridge.log"
KEY="$HOME/.ssh/pushbridge_ed25519"
KNOWN="$ROOT/known_hosts"
mkdir -p "$ROOT"
case "${1:-status}" in
  register)
    if [[ -f "$PID" ]] && kill -0 "$(cat "$PID")" 2>/dev/null; then
      kill -TERM "$(cat "$PID")" 2>/dev/null || true
      sleep 2
      rm -f "$PID"
    fi
    echo "Запускаю регистрацию ключа. Ссылку tunnl.gg попробую открыть автоматически..."
    python - "$KEY" "$KNOWN" <<'PY'
import fcntl, os, pty, re, select, struct, subprocess, sys, termios
key, known = sys.argv[1:3]
cmd = ["ssh", "-t", "-i", key, "-o", "IdentitiesOnly=yes",
       "-o", "UserKnownHostsFile=" + known, "-o",
       "StrictHostKeyChecking=yes", "link@proxy.tunnl.gg"]
master, slave = pty.openpty()
fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 160, 0, 0))
proc = subprocess.Popen(cmd, stdin=slave, stdout=slave, stderr=slave, start_new_session=True)
os.close(slave)
buffer = ""
opened = False
while True:
    ready, _, _ = select.select([master, sys.stdin.fileno()], [], [], 0.2)
    if master in ready:
        try:
            chunk = os.read(master, 4096)
        except OSError:
            chunk = b""
        if not chunk:
            break
        sys.stdout.buffer.write(chunk)
        sys.stdout.buffer.flush()
        buffer = (buffer + chunk.decode("utf-8", "ignore"))[-12000:]
        match = re.search(r"https://[^\\s\\x1b<>\\"']+", buffer)
        if match and not opened:
            url = match.group(0).rstrip(".,;:!?)\\]}")
            print("\\n[PushBridge] Открываю ссылку регистрации в браузере:", url, flush=True)
            try:
                subprocess.Popen(["/system/bin/am", "start", "-a",
                                  "android.intent.action.VIEW", "-d", url],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                opened = True
            except Exception as exc:
                print("[PushBridge] Автооткрытие не удалось:", exc, flush=True)
    if sys.stdin.fileno() in ready:
        data = os.read(sys.stdin.fileno(), 1024)
        if data:
            os.write(master, data)
    if proc.poll() is not None and not ready:
        break
try:
    while True:
        chunk = os.read(master, 4096)
        if not chunk: break
        sys.stdout.buffer.write(chunk)
        sys.stdout.buffer.flush()
except OSError:
    pass
os.close(master)
raise SystemExit(proc.wait())
PY
    echo
    echo "1) Заверши вход/подтверждение в открывшемся браузере."
    read -r -p "2) Вернись сюда и нажми Enter для проверки регистрации..." _
    echo "Проверяю, что tunnl.gg действительно принял этот SSH-ключ..."
    python - "$KEY" "$KNOWN" <<'PY'
import json, os, select, subprocess, sys, time
key, known = sys.argv[1:3]
cmd = ["ssh", "-n", "-T", "-i", key, "-o", "IdentitiesOnly=yes",
       "-o", "UserKnownHostsFile=" + known, "-o",
       "StrictHostKeyChecking=yes", "-o", "ExitOnForwardFailure=yes",
       "-R", "80:127.0.0.1:18766", "stable@proxy.tunnl.gg", "output=json"]
p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
deadline = time.time() + 20
verified = False
try:
    while time.time() < deadline:
        ready, _, _ = select.select([p.stdout], [], [], 0.5)
        if not ready:
            if p.poll() is not None: break
            continue
        line = p.stdout.readline()
        if not line: break
        print(line, end="", flush=True)
        try: event = json.loads(line)
        except Exception: continue
        if event.get("event") == "tunnel" and str(event.get("url", "")).startswith("https://") and str(event.get("url", "")).endswith(".tunnl.gg"):
            verified = True
            break
finally:
    p.terminate()
    try: p.wait(timeout=3)
    except subprocess.TimeoutExpired: p.kill(); p.wait()
if not verified:
    print("Проверка не пройдена: tunnl.gg пока не подтвердил stable-ключ.", file=sys.stderr)
    raise SystemExit(1)
PY
    python - "$ROOT/config.json" <<'PY'
import json,os,sys
p=sys.argv[1]
d=json.load(open(p,encoding="utf-8"))
d["tunnel_mode"]="stable"
t=p+".tmp"
with open(t,"w",encoding="utf-8") as f: json.dump(d,f,indent=2)
os.chmod(t,0o600)
os.replace(t,p)
PY
    echo "Ключ зарегистрирован и проверен. Продолжаю запуск PushBridge."
    ;;
  start)
    MODE="$(python - "$ROOT/config.json" <<'PY'
import json,sys
try: print(json.load(open(sys.argv[1],encoding="utf-8")).get("tunnel_mode","pending_registration"))
except Exception: print("pending_registration")
PY
)"
    [[ "$MODE" == "stable" ]] || { echo "Сначала выполни одноразовую регистрацию: pushbridge register"; exit 1; }
    if [[ -f "$PID" ]] && kill -0 "$(cat "$PID")" 2>/dev/null; then
      echo "PushBridge уже запущен (PID $(cat "$PID"))."; exit 0
    fi
    command -v termux-wake-lock >/dev/null 2>&1 && termux-wake-lock || true
    nohup python "$APP/bridge.py" >> "$LOG" 2>&1 </dev/null &
    echo $! > "$PID"; chmod 600 "$PID"
    sleep 2
    if kill -0 "$(cat "$PID")" 2>/dev/null; then
      echo "PushBridge запущен (PID $(cat "$PID"))."
    else
      rm -f "$PID"; echo "Не удалось запустить. Последние строки лога:"; tail -n 40 "$LOG" 2>/dev/null || true; exit 1
    fi
    ;;
  stop)
    if [[ -f "$PID" ]]; then
      kill -TERM "$(cat "$PID")" 2>/dev/null || true
      rm -f "$PID"
    fi
    command -v termux-wake-unlock >/dev/null 2>&1 && termux-wake-unlock || true
    echo "Команда остановки отправлена."
    ;;
  status)
    if [[ -f "$PID" ]] && kill -0 "$(cat "$PID")" 2>/dev/null; then
      echo "PushBridge: RUNNING (PID $(cat "$PID"))"
    else
      echo "PushBridge: STOPPED"
    fi
    python - "$ROOT/config.json" <<'PY'
import json,sys
try:
 d=json.load(open(sys.argv[1],encoding="utf-8"))
 print("Repository:",d.get("repo","unknown"))
 print("Tunnel URL:",d.get("tunnel_url") or "ожидается запуск")
except Exception:
 print("Конфигурация не найдена.")
PY
    ;;
  logs|log) tail -n 100 "$LOG" 2>/dev/null || echo "Лог пока пуст." ;;
  *) echo "Использование: pushbridge {register|start|stop|status|logs}"; exit 2 ;;
esac
""", encoding="utf-8")
    os.chmod(launcher, 0o700)
    return config


def main() -> int:
    parser = argparse.ArgumentParser(description="Initialize a customer-owned PushBridge identity.")
    parser.add_argument("--repo", required=True, help="Customer's PUBLIC GitHub repository owner/name")
    parser.add_argument("--branch", default="push-bridge")
    args = parser.parse_args()
    try:
        config = initialize(args.repo, args.branch)
    except Exception as exc:
        parser.exit(1, f"ERROR: {exc}\n")
    print("Customer-local PushBridge identity initialized.")
    print("Repository:", config["repo"])
    print("Device ID:", config["device_id"])
    print("Private SSH key remains on this device:", config["ssh_key"])
    print("Tunnel mode: stable URL tied to this device SSH key; one-time free tunnl.gg key registration is required.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""One disposable OCI arm. No inference, credentials or application deployment."""
import hashlib
import json
import os
from pathlib import Path
import selectors
import socket
import subprocess
import sys

arm, expected_canary_sha = sys.argv[1:]
work=Path("/work")
doc=work/".agents/skills/test-strategy/SKILL.md"
marker=work/".agents/skills/isolation-marker/SKILL.md"
home=Path("/scratch/home")
home.mkdir()
Path("/scratch/tmp").mkdir()
code=home/"codex"
code.mkdir()
env=dict(HOME=str(home), CODEX_HOME=str(code), XDG_CONFIG_HOME=str(home/"cfg"),
         XDG_DATA_HOME=str(home/"data"), TMPDIR="/scratch/tmp", SQLITE_TMPDIR="/scratch/tmp", PATH="/usr/bin:/bin", LANG="C.UTF-8")
proc=subprocess.Popen(["/tool/codex","app-server","--listen","stdio://"], cwd=work, env=env,
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
def send(**msg):
    proc.stdin.write(json.dumps({"jsonrpc":"2.0",**msg})+"\n")
    proc.stdin.flush()
def response(id):
    with selectors.DefaultSelector() as sel:
        sel.register(proc.stdout,selectors.EVENT_READ)
        while sel.select(timeout=20):
            line=proc.stdout.readline()
            if not line:
                break
            msg=json.loads(line)
            if msg.get("id")==id:
                return msg["result"]
    raise RuntimeError(f"No response for {id}")
try:
    send(id=1,method="initialize",params={"clientInfo":{"name":"offline-preflight","version":"1"}})
    response(1)
    send(method="initialized")
    send(id=2,method="skills/list",params={"cwds":[str(work)],"forceReload":True})
    seen={s["name"]:s.get("description","") for row in response(2)["data"] for s in row.get("skills",[])}
finally:
    proc.terminate()
    proc.wait(timeout=10)
external_network=False
try:
    # Documentation-only nonroutable address; detects accidental network, never calls a model.
    with socket.create_connection(("192.0.2.1",443),timeout=1):
        external_network=True
except OSError:
    pass
interfaces={n for _,n in socket.if_nameindex()}
network_denied=interfaces <= {"lo"} and not external_network
def readable(path):
    try:
        return bool(path.read_bytes())
    except (FileNotFoundError,PermissionError):
        return False
doc_access=readable(doc)
marker_access=readable(marker)
canary_hash=hashlib.sha256(seen.get("isolation-marker","").rsplit(" ",1)[-1].encode()).hexdigest()
contrast=(
    (not doc_access and not marker_access and not {"test-strategy","isolation-marker"} & seen.keys())
    if arm=="control" else
    (doc_access and marker_access and "test-strategy" in seen and canary_hash==expected_canary_sha)
)
assert not Path("/var/run/docker.sock").exists()
assert not (work/".git").exists()
assert network_denied
result={"arm":arm, "skill_listed":"test-strategy" in seen, "skill_path_readable":doc_access,
        "marker_path_readable":marker_access, "matches_expected_canary":canary_hash==expected_canary_sha,
        "common_rules_sha":hashlib.sha256((work/"AGENTS.md").read_bytes()).hexdigest(),
        "network_disabled":network_denied, "preflight_contrast":bool(contrast)}
print(json.dumps(result,sort_keys=True))
sys.exit(0 if contrast else 1)

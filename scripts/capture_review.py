"""生成包含所有T-01未提交源码/文档的完整差异；不暂存、不提交。"""

import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
BASELINE = "45a61b4e83479b87593f5ac55a09a184e71625b2"
EXACT = {".gitignore", ".gitattributes", ".env.example", ".python-version", "config.example.toml", "pyproject.toml", "uv.lock", "README.md", "decision-log.md"}
PREFIXES = ("backend/", "frontend/", "scripts/", "evidence/acceptance/T-01/", "evidence/reviews/T-01/", "_bmad-output/implementation-artifacts/", "evidence/work-sessions.csv", "evidence/worklog.csv", "evidence/issues.csv")
MANIFEST = "evidence/reviews/T-01/manifest.json"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def changed():
    tracked = git("diff", "--name-only", "-z", BASELINE).decode("utf-8").split("\0")
    untracked = git("ls-files", "--others", "--exclude-standard", "-z").decode("utf-8").split("\0")
    selected = []
    excluded = []
    for name in sorted(set(tracked + untracked) - {""}):
        if name in EXACT or name.startswith(PREFIXES):
            selected.append(name)
        else:
            excluded.append(name)
    return selected, set(untracked), excluded


if __name__ == "__main__":
    selected, _, excluded = changed()
    manifest = {
        "baseline_commit": BASELINE,
        "current_head": git("rev-parse", "HEAD").decode().strip(),
        "state": "T-01全部工作区差异，包含未跟踪文件；没有提交/暂存/推送",
        "excluded_unrelated": excluded,
        "self_exclusion": "manifest.json自身不自哈希，完整patch保存在被忽略的.analysis/t01-review/complete.patch",
        "files": {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in selected if name != MANIFEST},
    }
    (ROOT / MANIFEST).parent.mkdir(parents=True, exist_ok=True)
    (ROOT / MANIFEST).write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    selected, untracked, _ = changed()
    diff = bytearray(git("diff", BASELINE, "--", *[name for name in selected if name not in untracked]))
    for name in selected:
        if name in untracked:
            result = subprocess.run(["git", "diff", "--no-index", "--", "/dev/null", name], cwd=ROOT, capture_output=True)
            if result.returncode not in {0, 1}:
                raise RuntimeError(f"不能生成差异：{name}")
            diff.extend(result.stdout)
    destination = ROOT / ".analysis/t01-review/complete.patch"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(diff)
    print(f"基线：{BASELINE}\n纳入文件：{len(selected)}\n无关文件保留：{len(excluded)}\n差异：{destination}\n差异SHA256：{hashlib.sha256(diff).hexdigest()}")

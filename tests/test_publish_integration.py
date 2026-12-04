"""Local bare Git + fake gh only. No real GitHub publishing or live network.

Validation's invocation is recorded and mocked with --help in this shell lifecycle
test to avoid recursively running this suite. This test exercises real builds, Git
history and asset comparison. Actual validation is a separate command and CI job.
"""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from model import ROOT


BASH = shutil.which("bash") if os.name != "nt" else (
    "C:/Program Files/Git/bin/bash.exe" if Path("C:/Program Files/Git/bin/bash.exe").exists() else None)


@unittest.skipUnless(BASH and shutil.which("git"), "Git Bash/bash and git required for local release lifecycle")
class PublishIntegrationTests(unittest.TestCase):
    def test_first_publish_upgrade_rollback_and_immutable_assets(self):
        with tempfile.TemporaryDirectory(prefix="sr-release-") as tmp:
            base = Path(tmp)
            repo, remote, fake, assets = [base / n for n in ("repo", "remote.git", "bin", "assets")]
            shutil.copytree(ROOT, repo, ignore=shutil.ignore_patterns(".git", "__pycache__", ".cache"))
            fake.mkdir(); assets.mkdir()
            def run(*args, cwd=repo, env=None, ok=True):
                result = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
                if ok and result.returncode:
                    self.fail(f"{args}: {result.stdout}\n{result.stderr}")
                return result
            run("git", "init", "--bare", str(remote), cwd=base)
            run("git", "init", "-b", "main", "--template=")
            run("git", "config", "user.name", "release-fixture")
            run("git", "config", "user.email", "fixture@example.invalid")
            run("git", "add", "."); run("git", "commit", "-m", "fixture v1.2.0")
            run("git", "tag", "v1.2.0")
            run("git", "remote", "add", "origin", str(remote))
            run("git", "push", "origin", "main", "--tags")
            gh = fake / "gh"
            gh.write_text('''#!/usr/bin/env python3
import os,sys,shutil
from pathlib import Path
a=sys.argv[1:]; store=Path(os.environ['FAKE_ASSETS'])
if a[:2]==['repo','view']:
 print('true'); sys.exit(0)
tag=a[2]; dest=store/tag
if a[:2]==['release','view']: sys.exit(0 if dest.exists() else 1)
if a[:2]==['release','create']:
 dest.mkdir()
 for name in a[3:5]: shutil.copyfile(name,dest/Path(name).name)
elif a[:2]==['release','download']:
 out=Path(a[a.index('--dir')+1]); shutil.copyfile(dest/'Shadowrocket.conf',out/'Shadowrocket.conf')
else: sys.exit(2)
''', encoding="utf-8", newline="\n")
            py = fake / "python"
            py.write_text('''#!/usr/bin/env bash
printf '%s\\n' "$*" >> "$VALIDATION_LOG"
if [[ "$1" == "scripts/validate.py" ]]; then
  exec "$REAL_PYTHON" scripts/validate.py --help
fi
exec "$REAL_PYTHON" "$@"
''', encoding="utf-8", newline="\n")
            gh.chmod(0o755); py.chmod(0o755)
            env = dict(os.environ, PATH=str(fake) + os.pathsep + os.environ["PATH"],
                       FAKE_ASSETS=assets.as_posix(), REAL_PYTHON=Path(sys.executable).as_posix(),
                       VALIDATION_LOG=(base/"validation.log").as_posix(), RUNNER_TEMP=base.as_posix(),
                       GITHUB_REPOSITORY="fixture/rules", INPUT_TAG="v1.2.0")
            # Use a copy outside the checkout just like release.yml.
            script = base / "publish.sh"
            shutil.copyfile(repo / "scripts/publish.sh", script)
            run(BASH, str(script), env=env)
            first = (assets / "v1.2.0/Shadowrocket.conf").read_bytes()
            stable = run("git", "show", "origin/release:Shadowrocket.conf").stdout
            self.assertEqual(stable.encode(), first)
            self.assertEqual(set(run("git", "ls-tree", "--name-only", "origin/release").stdout.splitlines()), {"VERSION", "Shadowrocket.conf"})
            run("git", "checkout", "main")
            (repo/"VERSION").write_text("1.2.1\n")
            run(sys.executable, "scripts/build.py")
            run("git", "add", "."); run("git", "commit", "-m", "fixture upgrade")
            run("git", "tag", "v1.2.1"); run("git", "push", "origin", "main", "--tags")
            env["INPUT_TAG"] = "v1.2.1"
            run(BASH, str(script), env=env)
            self.assertNotEqual((assets/"v1.2.1/Shadowrocket.conf").read_bytes(), first)
            env["INPUT_TAG"] = "v1.2.0"
            run(BASH, str(script), env=env)
            self.assertEqual(run("git", "show", "origin/release:Shadowrocket.conf").stdout.encode(), first)
            log = (base/"validation.log").read_text()
            self.assertIn("scripts/validate.py --online", log)
            self.assertIn("scripts/validate.py\n", log)
            # Corrupt the fake immutable asset; rollback must refuse and leave stable alone.
            (assets/"v1.2.0/Shadowrocket.conf").write_bytes(b"corrupted")
            self.assertNotEqual(run(BASH, str(script), env=env, ok=False).returncode, 0)
            self.assertEqual(run("git", "show", "origin/release:Shadowrocket.conf").stdout.encode(), first)

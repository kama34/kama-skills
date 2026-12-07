import csv
import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

loader = importlib.machinery.SourceFileLoader("mac_job", str(Path(__file__).with_name("openwiki-mac-job")))
spec = importlib.util.spec_from_loader(loader.name, loader)
job = importlib.util.module_from_spec(spec)
loader.exec_module(job)


class JobTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / "project"
        self.repo.mkdir()
        self.git("init", "-b", "main")
        self.git("config", "user.name", "Wiki test")
        self.git("config", "user.email", "wiki-test@example.invalid")
        for path, body in {"README.md": "# Source\n", job.BRIEF: "Use sources.\n",
                           ".openwikiignore": "/restricted/\n", "restricted/note.txt": "private",
                           ".gitignore": "untracked/\n", "local/private.md": "private",
                           ".env": "SYNTHETIC=true\n"}.items():
            self.write(path, body)
        self.commit("source")
        self.write("untracked/never.txt", "ignored")
        self.calls = []
        mock = patch.object(job, "native", self.fake_native)
        mock.start()
        self.addCleanup(mock.stop)

    def write(self, name, body):
        file = self.repo / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(body)

    def git(self, *args):
        return job.git_text(self.repo, *args)

    def commit(self, msg):
        self.git("add", "-A")
        self.git("commit", "-m", msg)

    def fake_native(self, repo, mode, project):
        self.calls.append(mode)
        for file in ("untracked/never.txt", "local/private.md", ".env", "restricted/note.txt"):
            self.assertFalse((repo / file).exists())
        wiki = repo / "openwiki"
        p = wiki / ".claims"
        p.mkdir(exist_ok=True)
        source = (repo / "README.md").read_text().strip()
        (wiki / "index.md").write_text("- [Project](quickstart.md)\n")
        (wiki / "quickstart.md").write_text("# Wiki\n" + source + "\n[Original](../README.md)\n")
        claims = {"schemaVersion": 1, "claims": [{"statement": source, "evidence":[
            {"resource":"repo://README.md#L1-L1", "version":"test"}]}], "verification":{"by":"openwiki/test"}}
        (p / "quickstart.json").write_text(json.dumps(claims))
        (wiki / ".last-update.json").write_text('{"status":"complete"}')
        (wiki / ".page-manifest.json").write_text('{ "pages": {"/openwiki/quickstart.md":{}}}')
        (repo / "AGENTS.md").write_text("Simulated upstream managed snippet")

    def test_initial_changed_repeat_output_brief_and_privacy(self):
        self.assertEqual(job.run(self.repo), "updated")
        self.assertFalse((self.repo / "AGENTS.md").exists())
        self.commit("Initial Wiki")
        self.assertEqual(job.run(self.repo), "unchanged")
        self.write("openwiki/index.md", "- [Wiki](quickstart.md)\n")
        self.commit("Navigation")
        self.assertEqual(job.run(self.repo), "unchanged")
        self.write("README.md", "Updated source.\n")
        self.commit("Decide")
        self.assertEqual(job.run(self.repo), "updated")
        self.assertIn("Updated source", (self.repo / "openwiki/quickstart.md").read_text())
        self.commit("Wiki refreshed")
        self.assertEqual(job.run(self.repo), "unchanged")
        self.write(job.BRIEF, "New scope.\n")
        self.commit("New scope")
        self.assertEqual(job.run(self.repo), "updated")
        self.commit("Wiki recompiled")
        self.write(".env", "SYNTHETIC=change\n")
        self.commit("Ignored")
        self.assertEqual(job.run(self.repo), "unchanged")
        self.assertEqual(self.calls, ["--init", "--update", "--init"])

    def test_existing_fingerprint_without_pages_generates_wiki(self):
        state, _, _ = job.inventory(self.repo)
        job.write_json(self.repo / job.STATE, state)
        self.commit("premature state")
        self.assertEqual(job.run(self.repo), "updated")
        self.assertEqual(self.calls, ["--init"])

    def test_sync_persistent_main_even_when_original_dirty(self):
        identity = "wiki-test/synthetic"
        url = f"https://github.com/{identity}.git"
        # Use a local test remote for the two network operations only.
        bare = self.root / "remote.git"
        self.git("clone", "--bare", str(self.repo), str(bare))
        self.git("remote", "add", "origin", url)
        project = self.root / "registration"
        project.mkdir()
        original_git = job.git
        def local_network(repo, *args, **kwargs):
            if args[0] == "clone":
                result = original_git(repo, *args[:-2], str(bare), args[-1], **kwargs)
                original_git(Path(args[-1]), "remote", "set-url", "origin", url)
                return result
            if args[:4] == ("fetch", "--no-tags", "origin", "refs/heads/main:refs/remotes/origin/main"):
                return original_git(repo, "fetch", "--no-tags", str(bare), args[-1], **kwargs)
            return original_git(repo, *args, **kwargs)
        cfg = {"checkout": str(self.repo)}
        with patch.object(job, "git", local_network):
            self.assertEqual(job.sync(project, cfg, identity), "latest-and-user-checkout-synced")
            other = self.root / "producer"
            original_git(self.root, "clone", str(bare), str(other))
            original_git(other, "config", "user.name", "Wiki test")
            original_git(other, "config", "user.email", "wiki-test@example.invalid")
            (other / "README.md").write_text("new main")
            original_git(other, "add", "README.md")
            original_git(other, "commit", "-m", "New source")
            original_git(other, "push", "origin", "main")
            self.write("README.md", "uncommitted")
            self.assertEqual(job.sync(project, cfg, identity), "latest-synced-user-checkout-skipped")
            self.assertEqual((self.repo / "README.md").read_text(), "uncommitted")
            self.assertEqual((project / "latest/README.md").read_text(), "new main")
            self.git("restore", "README.md")
            self.assertEqual(job.sync(project, cfg, identity), "latest-and-user-checkout-synced")
            self.assertEqual((self.repo / "README.md").read_text(), "new main")
            self.assertEqual(self.git("rev-parse", "origin/main"), self.git("rev-parse", "HEAD"))

    def test_background_provider_is_local_and_does_not_forward_other_keys(self):
        chatgpt = job.model_environment({})
        self.assertEqual(chatgpt["OPENWIKI_PROVIDER"], "openai-chatgpt")
        self.assertEqual(chatgpt["OPENWIKI_TELEMETRY_DISABLED"], "1")
        claude = job.model_environment({"modelProvider": "anthropic", "model": "claude-test"})
        self.assertEqual(claude["ANTHROPIC_BASE_URL"], "https://api.anthropic.com")
        with patch.object(Path, "home", return_value=self.root):
            project = {"modelProvider": "xai", "model": "grok-test"}
            with self.assertRaises(job.JobError):
                job.model_environment(project)
            key = self.root / ".openwiki/xai-api-key"
            key.parent.mkdir()
            key.write_text("test-key")
            if os.name == "nt":
                identity = subprocess.check_output(
                    ["whoami.exe", "/user", "/fo", "csv", "/nh"], text=True,
                )
                sid = next(csv.reader(identity.strip().splitlines()))[1]
                for flags in [("/grant:r", f"*{sid}:F"), ("/inheritance:r",), ("/setowner", f"*{sid}")]:
                    subprocess.run(["icacls.exe", str(key), *flags], check=True, stdout=subprocess.DEVNULL)
            else:
                key.chmod(0o600)
            try:
                xai = job.model_environment(project)
            except job.JobError:
                if os.name == "nt":
                    subprocess.run(["icacls.exe", str(key)], check=False)
                raise
            self.assertEqual(xai["OPENAI_COMPATIBLE_BASE_URL"], "https://api.x.ai/v1")
            self.assertEqual(xai["OPENAI_COMPATIBLE_API_KEY"], "test-key")
            if os.name == "nt":
                subprocess.run(["icacls.exe", str(key), "/grant", "*S-1-1-0:R"],
                               check=True, stdout=subprocess.DEVNULL)
                with self.assertRaises(job.JobError):
                    job.model_environment(project)

        with self.assertRaises(job.JobError):
            job.model_environment({"modelProvider": "other"})

    def test_file_lock_excludes_a_second_process(self):
        path = self.root / "job.lock"
        probe = """
import os
import sys
with open(sys.argv[1], 'a+b') as out:
    try:
        if os.name == 'nt':
            import msvcrt
            out.seek(0)
            msvcrt.locking(out.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(out, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        sys.exit(1)
"""
        command = [sys.executable, "-c", probe, str(path)]
        with job.lock(path):
            self.assertEqual(subprocess.run(command, check=False).returncode, 1)
        self.assertEqual(subprocess.run(command, check=False).returncode, 0)

    def test_bad_output_keeps_input_and_baseline(self):
        with patch.object(job, "native", side_effect=lambda r, m, project:(r / "README.md").write_text("BAD")):
            with self.assertRaises(job.JobError):
                job.run(self.repo)
        self.assertFalse((self.repo / job.STATE).exists())
        self.assertEqual(self.git("status", "--short"), "")
        job.run(self.repo)
        self.commit("Wiki")
        self.write("openwiki/quickstart.md", "[bad](absent.md)")
        self.commit("Broken link")
        with self.assertRaisesRegex(job.JobError, "Broken"):
            job.run(self.repo)

    def test_dirty_and_divergent_user_checkout_preserved(self):
        snapshot = self.root / "user"
        self.git("clone", "--no-local", str(self.repo), str(snapshot))
        self.write("README.md", "New decision\n")
        self.commit("new")
        new = self.git("rev-parse", "HEAD")
        job.git(snapshot, "fetch", "origin")
        original = job.git_text(snapshot, "rev-parse", "HEAD")
        (snapshot / "README.md").write_text("local edit")
        self.assertFalse(job.fast_forward(snapshot, new))
        self.assertEqual(job.git_text(snapshot, "rev-parse", "HEAD"), original)
        self.assertEqual((snapshot / "README.md").read_text(), "local edit")
        job.git(snapshot, "restore", "README.md")
        job.git(snapshot, "switch", "-c", "feature")
        self.assertFalse(job.fast_forward(snapshot, new))
        job.git(snapshot, "switch", "main")
        self.assertTrue(job.fast_forward(snapshot, new))
        self.assertEqual((snapshot / "README.md").read_text(), "New decision\n")


if __name__ == "__main__":
    unittest.main()

import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch


loader = importlib.machinery.SourceFileLoader(
    "mac_publish", str(Path(__file__).with_name("openwiki-mac-publish"))
)
spec = importlib.util.spec_from_loader(loader.name, loader)
publisher = importlib.util.module_from_spec(spec)
loader.exec_module(publisher)


class PublisherTests(unittest.TestCase):
    repo = "owner/project"
    base = "1" * 40
    old_head = "2" * 40
    checked_head = "3" * 40

    def setUp(self):
        self.branch_head = self.old_head
        self.local_head = self.base
        self.reported_heads = iter([self.old_head, self.checked_head])
        self.merges = []
        self.merge_status_queries = 0

    def git(self, *args, binary=False):
        command = args[0]
        if command == "remote":
            return f"https://github.com/{self.repo}"
        if command == "rev-parse":
            if args[1] == "HEAD":
                return self.local_head
            if args[1] == "FETCH_HEAD":
                return self.old_head
            if args[1] == f"{self.old_head}^":
                return self.base
            if args[1] == f"{self.old_head}^{{tree}}":
                return "old-tree"
        if command == "diff":
            return b"openwiki/quickstart.md\x00"
        if command == "ls-files":
            if "--stage" in args:
                return b"100644 deadbeef 0\topenwiki/quickstart.md\x00"
            return b""
        if command == "show":
            return f"OpenWiki-Generated-For: {self.repo}"
        if command == "write-tree":
            return "new-tree"
        if command == "-c" and "commit" in args:
            self.local_head = self.checked_head
            return ""
        if command == "push":
            self.branch_head = self.checked_head
            return ""
        if command in {"add", "checkout", "fetch"}:
            return ""
        self.fail(f"Unexpected git command: {args}")

    def gh(self, *args):
        command = args[:3]
        if command == ("gh", "pr", "list"):
            return json.dumps([{"number": 7, "isCrossRepository": False, "headRefOid": self.old_head}])
        if command == ("gh", "pr", "view"):
            if "--jq" in args:
                return "MERGED"
            self.merge_status_queries += 1
            return json.dumps({"state": "OPEN", "headRefOid": next(self.reported_heads),
                               "mergeStateStatus": "CLEAN"})
        if command == ("gh", "pr", "merge"):
            self.merges.append(args)
            return ""
        self.fail(f"Unexpected gh command: {args}")

    def remote_head(self, ref):
        return self.base if ref == "main" else self.branch_head

    def publish(self):
        env = {"GITHUB_REPOSITORY": self.repo, "GITHUB_REF": "refs/heads/main", "GITHUB_ACTIONS": "true"}
        with patch.dict(os.environ, env), patch.object(publisher, "git", self.git), \
                patch.object(publisher, "cmd", self.gh), patch.object(publisher, "remote_head", self.remote_head), \
                patch.object(publisher.time, "sleep"):
            publisher.publish()

    def test_waits_until_github_reports_the_pushed_head(self):
        self.publish()
        self.assertEqual(self.merge_status_queries, 2)
        self.assertEqual(self.merges, [
            ("gh", "pr", "merge", "7", "--repo", self.repo, "--squash", "--match-head-commit", self.checked_head)
        ])

    def test_refuses_to_merge_after_the_remote_branch_moves(self):
        def move_remote_during_wait():
            yield self.old_head
            self.branch_head = "4" * 40
            yield self.checked_head

        self.reported_heads = move_remote_during_wait()
        with self.assertRaisesRegex(RuntimeError, "Wiki branch advanced"):
            self.publish()
        self.assertEqual(self.merges, [])


if __name__ == "__main__":
    unittest.main()

import json
import unittest
from unittest.mock import patch

from pushbridge_installer import cli


class CliTests(unittest.TestCase):
    @patch.object(cli, "_run")
    def test_workflow_scope_is_added_when_missing(self, run):
        run.side_effect = [
            "Token scopes: 'gist', 'read:org', 'repo'",
            "",
            "Token scopes: 'gist', 'read:org', 'repo', 'workflow'",
        ]
        cli.ensure_workflow_scope()
        self.assertEqual(run.call_args_list[1].args[0], [
            "gh", "auth", "refresh", "--hostname", "github.com", "--scopes", "workflow"
        ])

    @patch.object(cli, "_run")
    def test_existing_workflow_scope_does_not_trigger_refresh(self, run):
        run.return_value = "Token scopes: 'gist', 'read:org', 'repo', 'workflow'"
        cli.ensure_workflow_scope()
        self.assertEqual(run.call_count, 1)

    @patch.object(cli.shutil, "which", return_value="/usr/bin/gh")
    @patch.object(cli, "_run")
    def test_create_repo_uses_public_flag_and_verifies_visibility(self, run, _which):
        run.side_effect = [
            json.dumps({"login": "demo", "id": 42}),
            "",
            json.dumps({
                "full_name": "demo/pushbridge",
                "owner": {"login": "demo"},
                "private": False,
                "visibility": "public",
                "html_url": "https://github.com/demo/pushbridge",
            }),
        ]
        self.assertEqual(cli.main(["create-repo", "--name", "pushbridge"]), 0)
        create_call = run.call_args_list[1].args[0]
        self.assertIn("--public", create_call)
        self.assertNotIn("--private", create_call)

    @patch.object(cli.shutil, "which", return_value="/usr/bin/gh")
    @patch.object(cli, "_run")
    def test_private_result_is_rejected(self, run, _which):
        run.side_effect = [
            json.dumps({"login": "demo", "id": 42}),
            "",
            json.dumps({"full_name": "demo/pushbridge", "owner": {"login": "demo"}, "private": True, "visibility": "private"}),
        ]
        self.assertEqual(cli.main(["create-repo", "--name", "pushbridge"]), 1)

    @patch.object(cli.shutil, "which", return_value=None)
    def test_missing_gh_gives_termux_dependency_instructions(self, _which):
        with self.assertRaises(cli.InstallerError):
            cli.require_gh()

    @patch.object(cli.shutil, "which", return_value="/usr/bin/gh")
    @patch.object(cli, "_run")
    def test_invalid_repo_name_rejected_before_creation(self, run, _which):
        run.return_value = json.dumps({"login": "demo", "id": 42})
        self.assertEqual(cli.main(["create-repo", "--name", "../private"]), 1)
        self.assertEqual(run.call_count, 1)


if __name__ == "__main__":
    unittest.main()

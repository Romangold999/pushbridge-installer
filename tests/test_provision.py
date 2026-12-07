import unittest
from unittest.mock import patch

from pushbridge_installer import provision
from pushbridge_installer.payload import PayloadError


class ProvisionTests(unittest.TestCase):
    @patch.object(provision.subprocess, "run")
    def test_empty_new_repository_is_treated_as_missing_branch(self, run):
        run.return_value.returncode = 1
        run.return_value.stderr = "gh: Git Repository is empty. (HTTP 409)"
        run.return_value.stdout = ""
        self.assertFalse(provision._customer_branch_exists("demo/pushbridge"))

    @patch.object(provision.subprocess, "run")
    def test_missing_branch_is_treated_as_first_install(self, run):
        run.return_value.returncode = 1
        run.return_value.stderr = "gh: Branch not found (HTTP 404)"
        run.return_value.stdout = ""
        self.assertFalse(provision._customer_branch_exists("demo/pushbridge"))

    @patch.object(provision.subprocess, "run")
    def test_existing_branch_is_detected(self, run):
        run.return_value.returncode = 0
        self.assertTrue(provision._customer_branch_exists("demo/pushbridge"))

    @patch.object(provision.subprocess, "run")
    def test_permission_or_network_error_fails_closed(self, run):
        run.return_value.returncode = 1
        run.return_value.stderr = "gh: Resource not accessible by integration (HTTP 403)"
        run.return_value.stdout = ""
        with self.assertRaises(provision.ProvisionError):
            provision._customer_branch_exists("demo/pushbridge")

    @patch.object(provision, "build_payload")
    def test_final_staged_payload_is_secret_scanned(self, build_payload):
        build_payload.return_value = {
            "runtime/push-bridge.yml": "name: workflow\n",
            "runtime/bridge.py": "password = 'this-is-a-secret-value'\n",
            "runtime/setup.py": "print('setup')\n",
            "runtime/agent_loop.py": "print('agent')\n",
            "runtime/rollback-agent-loop.sh": "echo rollback\n",
            "runtime/maintenance.py": "print('maintenance')\n",
        }
        with self.assertRaises(PayloadError):
            provision.provision_runtime(".", "demo/pushbridge", {"login": "demo", "id": 7})


if __name__ == "__main__":
    unittest.main()

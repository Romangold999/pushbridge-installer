import unittest
from unittest.mock import patch

from pushbridge_installer import provision
from pushbridge_installer.payload import PayloadError


class ProvisionTests(unittest.TestCase):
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

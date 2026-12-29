import json
import os
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHOSEN = {"MINIO_ROOT_PASSWORD": "chosen-password", "LITELLM_MASTER_KEY": "sk-chosen"}


def config(chosen):
    """
    chosen: Logins the person set before the start.
    """
    environment = {name: value for name, value in os.environ.items() if name not in CHOSEN}
    return subprocess.run(
        ["docker", "compose", "--env-file", os.devnull, "config", "--format", "json"],
        cwd=ROOT, env=environment | chosen, capture_output=True, text=True, check=False,
    )


class ComposeTest(unittest.TestCase):
    def services(self):
        done = config(CHOSEN)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)["services"]

    def test_every_port_listens_on_this_computer_only(self):
        ports = [port for service in self.services().values() for port in service.get("ports", [])]
        self.assertTrue(ports)
        for port in ports:
            with self.subTest(published=port["published"]):
                self.assertEqual(port.get("host_ip"), "127.0.0.1")

    def test_the_stack_does_not_start_without_a_chosen_login(self):
        for name in CHOSEN:
            with self.subTest(name=name):
                done = config({key: value for key, value in CHOSEN.items() if key != name})
                self.assertNotEqual(done.returncode, 0)
                self.assertIn(name, done.stderr)

    def test_flowise_and_litellm_share_the_chosen_key(self):
        services = self.services()
        self.assertEqual(services["litellm"]["environment"]["LITELLM_MASTER_KEY"], CHOSEN["LITELLM_MASTER_KEY"])
        self.assertEqual(services["flowise"]["environment"]["OPENAI_API_KEY"], CHOSEN["LITELLM_MASTER_KEY"])


if __name__ == "__main__":
    unittest.main()

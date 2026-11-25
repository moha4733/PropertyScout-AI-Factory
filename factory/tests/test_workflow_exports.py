import json
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / "workflows"
EXPECTED = {
    "refine-task.json": "Refine Task",
    "start-task.json": "Start Task",
    "track-pull-requests.json": "Track Pull Requests",
}
ALLOWED_TYPES = {
    "n8n-nodes-base.manualTrigger",
    "n8n-nodes-base.set",
    "n8n-nodes-base.httpRequest",
    "n8n-nodes-base.code",
    "n8n-nodes-base.if",
}


class WorkflowExportTests(unittest.TestCase):
    def test_exactly_three_named_exports(self):
        self.assertEqual(set(EXPECTED), {p.name for p in WORKFLOWS.glob("*.json")})
        for filename, expected_name in EXPECTED.items():
            with self.subTest(workflow=filename):
                data = json.loads((WORKFLOWS / filename).read_text())
                self.assertEqual(data["name"], expected_name)
                self.assertFalse(data.get("active", False))
                self.assertTrue(data["nodes"])

    def test_node_types_and_connections_are_local_and_resolvable(self):
        for filename in EXPECTED:
            data = json.loads((WORKFLOWS / filename).read_text())
            names = {node["name"] for node in data["nodes"]}
            ids = [node["id"] for node in data["nodes"]]
            self.assertEqual(len(ids), len(set(ids)))
            for node in data["nodes"]:
                self.assertIn(node["type"], ALLOWED_TYPES)
                self.assertNotIn("Execute Command", node["name"])
                self.assertNotIn("credentials", node)
            for source, output in data["connections"].items():
                self.assertIn(source, names)
                for channel in output["main"]:
                    for edge in channel:
                        self.assertIn(edge["node"], names)

    def test_git_and_model_endpoints_have_no_embedded_secrets(self):
        for filename in EXPECTED:
            raw = (WORKFLOWS / filename).read_text()
            self.assertNotIn("ghp_", raw)
            self.assertNotIn("github_pat_", raw)
            self.assertNotIn("Bearer ", raw)
            data = json.loads(raw)
            for node in data["nodes"]:
                if node["type"] == "n8n-nodes-base.httpRequest":
                    url = str(node["parameters"].get("url", ""))
                    self.assertFalse(url.startswith("={{$json.") and "https://" not in url)
                    if "api.github.com" in url:
                        self.assertEqual(node["parameters"].get("nodeCredentialType"), "githubApi")

    def test_code_nodes_parse_as_async_javascript(self):
        for filename in EXPECTED:
            data = json.loads((WORKFLOWS / filename).read_text())
            for node in data["nodes"]:
                if node["type"] != "n8n-nodes-base.code":
                    continue
                source = "async function check(){\n" + node["parameters"]["jsCode"] + "\n}"
                with self.subTest(workflow=filename, node=node["name"]):
                    result = subprocess.run(
                        ["node", "--input-type=module", "--check"],
                        input=source,
                        text=True,
                        capture_output=True,
                        check=False,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()

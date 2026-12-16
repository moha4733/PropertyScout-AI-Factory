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
    "collect-results.json": "Collect Results",
    "sync-project-status.json": "Sync Project Status",
    "review-pull-request.json": "Review Pull Request",
}
ALLOWED_TYPES = {
    "n8n-nodes-base.scheduleTrigger",
    "n8n-nodes-base.set",
    "n8n-nodes-base.httpRequest",
    "n8n-nodes-base.code",
    "n8n-nodes-base.if",
    "n8n-nodes-base.splitInBatches",
}


class WorkflowExportTests(unittest.TestCase):
    def test_exactly_the_named_exports(self):
        self.assertEqual(set(EXPECTED), {p.name for p in WORKFLOWS.glob("*.json")})
        for filename, expected_name in EXPECTED.items():
            with self.subTest(workflow=filename):
                data = json.loads((WORKFLOWS / filename).read_text())
                self.assertEqual(data["name"], expected_name)
                self.assertFalse(data.get("active", False))
                self.assertTrue(data["nodes"])
                self.assertEqual(
                    sum(node["type"] == "n8n-nodes-base.scheduleTrigger" for node in data["nodes"]),
                    1,
                )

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

    def test_workflows_use_current_issue_state_without_snapshot_or_extra_qa_commands(self):
        raw = "\n".join((WORKFLOWS / name).read_text() for name in EXPECTED)
        lowered = raw.lower()
        for removed in (
            "factory refine",
            "factory snapshot",
            "factory approve sha256",
            "sha256",
            "factory qa-accept",
            "projectsv2",
        ):
            with self.subTest(removed=removed):
                self.assertNotIn(removed, lowered)
        self.assertIn("factory approve ", raw)
        self.assertIn("factory start ", raw)
        self.assertIn("factory:building", raw)
        self.assertIn("factory:your-qa", raw)
        self.assertIn("llama3.2:3b", raw)
        self.assertIn("pulls?state=all", raw)
        self.assertIn("/reviews?per_page=100", raw)

    def test_expression_parameters_have_no_premature_closing_delimiter(self):
        # n8n closes an expression at the first double brace, including when
        # JavaScript nested object literals would otherwise parse correctly.
        def inspect(value):
            if isinstance(value, dict):
                for child in value.values():
                    inspect(child)
            elif isinstance(value, list):
                for child in value:
                    inspect(child)
            elif isinstance(value, str) and value.startswith("={{"):
                self.assertTrue(value.endswith("}}"))
                self.assertNotIn("}}", value[3:-2])

        for filename in EXPECTED:
            with self.subTest(workflow=filename):
                data = json.loads((WORKFLOWS / filename).read_text())
                for node in data["nodes"]:
                    inspect(node["parameters"])

    def test_every_node_is_reachable_from_the_schedule(self):
        for filename in EXPECTED:
            data = json.loads((WORKFLOWS / filename).read_text())
            pending = [n["name"] for n in data["nodes"]
                       if n["type"] == "n8n-nodes-base.scheduleTrigger"]
            visited = set()
            while pending:
                name = pending.pop()
                if name in visited:
                    continue
                visited.add(name)
                for channel in data["connections"].get(name, {}).get("main", []):
                    pending.extend(edge["node"] for edge in channel)
            with self.subTest(workflow=filename):
                self.assertEqual(visited, {n["name"] for n in data["nodes"]})

    def test_approval_handoff_and_manual_start_use_the_same_specification(self):
        workflow = json.loads((WORKFLOWS / "start-task.json").read_text())
        source = next(n["parameters"]["jsCode"] for n in workflow["nodes"]
                      if n["name"] == "Verify current approval and choose one task")
        harness = r"""
const assert = require('node:assert/strict');
const verify = new Function('$', '$input', SOURCE);
const user = {id: 42, type: 'User'};
const comment = (id, body, time) => ({id, body, user,
    author_association: 'OWNER', created_at: time, updated_at: time,
    html_url: 'https://example.test/comments/' + id});
const taskBody='### Acceptance criteria\n1. Exact specification';
const render=new Function('$','$json',RENDER);
const renderContext={issue:{number:1,owner:'test',repo:'test',model:'fixture',original_body:taskBody,
 original_criteria:[{id:'AC-01',original:'1. Exact specification'}],feedback_text:'',labels:[]}};
const draft={title:'Exact specification',user_benefit:'Test handoff',scope:['Exact content'],exclusions:[],
 assumptions:[],dependencies:[],edge_cases:[],open_questions:[],
 acceptance_criteria:[{id:'AC-01',verification_method:'Exact content comparison'}]};
const spec = comment(100, render(()=>({item:{json:renderContext}}),{response:JSON.stringify(draft)}).json.body, '2026-01-01T00:00:00Z');
const approval = comment(101, 'factory approve 100', '2026-01-01T00:01:00Z');
const issue = {id: 1, number: 1, owner: 'test', repo: 'test',
    body:taskBody, product_owner_id: '42', created_at: '2026-01-01T00:00:00Z',
    labels: [{name: 'factory:ready-for-approval'}]};
const comments = [spec, approval];
const run = () => verify(() => ({all: () => [{json: issue}]}),
    {all: () => [{json: {statusCode:200,body: comments,headers:{}}}]});
let rows = run();
assert.equal(rows[0].json.action, 'approve');
assert.deepEqual(rows[0].json.labels, ['factory:approved']);
comments.push(comment(102, rows[0].json.comment_body, '2026-01-01T00:02:00Z'));
issue.labels = [{name: 'factory:approved'}];
assert.deepEqual(run(), [], 'polling must not duplicate the handoff');
comments.push(comment(103, 'factory start 100 demo-1 factory/demo-1', '2026-01-01T00:03:00Z'));
rows = run();
assert.equal(rows[0].json.action, 'start');
assert.deepEqual(rows[0].json.labels, ['factory:building']);
comments.push(comment(104, rows[0].json.comment_body, '2026-01-01T00:04:00Z'));
issue.labels = [{name: 'factory:building'}];
assert.deepEqual(run(), [], 'polling must not duplicate the start');
""".replace("SOURCE", json.dumps(source)).replace("RENDER", json.dumps(next(
            n['parameters']['jsCode'] for n in json.loads((WORKFLOWS / 'refine-task.json').read_text())['nodes']
            if n['name'] == 'Validate and render specification')))
        result = subprocess.run(["node", "-e", harness], text=True,
                                capture_output=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)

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

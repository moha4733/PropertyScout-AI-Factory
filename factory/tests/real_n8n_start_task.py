"""Opt-in verification of Start Task on an isolated, ephemeral real n8n engine (Docker).

Not collected by `unittest discover` (no test_ prefix). Run from the repository root:
    python3 -m unittest factory.tests.real_n8n_start_task -v
Each poll starts a throwaway container from the pinned n8nio/n8n:2.45.7 image with an empty user folder
(no production database, workflows or credentials), imports a test-only Header Auth credential and a
rewritten copy of the exported workflow, and runs `n8n execute`. GitHub and the runner are local
loopback-bound fixtures reached through host.docker.internal. No AI tokens or real GitHub writes.
"""
import json
from pathlib import Path
import re
import socket
import subprocess
import tempfile
import unittest

from factory.tests import test_runner_integration as base

IMAGE = 'n8nio/n8n:2.45.7'  # verified version; never use latest
CREDENTIAL_ID = 'testHdrAuth01'


class RealEngine:
    """Mixin: run each poll on a throwaway real n8n container instead of the simulated executor."""
    direct = False

    @staticmethod
    def workflow_error(output):
        """True when the run itself failed. A node that continues on failure legitimately emits an `error` item."""
        start = output.find('{\n')
        try:
            data = json.JSONDecoder().raw_decode(output[start:])[0]
            return bool(data['data']['resultData'].get('error'))
        except (ValueError, KeyError, TypeError):
            return bool(re.search(r'"resultData"\s*:\s*\{\s*"error"', output))

    def poll(self, auto=True, abort_after=None, **inputs):
        self.assertIsNone(abort_after)
        workflow = json.loads(Path(self.workflow).read_text())
        port = lambda url: url.rsplit(':', 1)[1]
        github = 'http://host.docker.internal:' + port(self.github.url)
        runner = 'http://host.docker.internal:' + port(self.direct_url if self.direct else self.proxy.url)
        values = {'owner': 'fixture', 'repo': 'factory', 'product_owner_id': '42', 'runner_url': runner, **inputs}
        if auto is not None:
            values['automatic_start_enabled'] = 'true' if auto else 'false'
        workflow.update(id='fixtureWorkflow1', name='Isolated Start Task', active=False)
        workflow['nodes'][0].update(type='n8n-nodes-base.manualTrigger', typeVersion=1, parameters={})
        for node in workflow['nodes']:
            if node['name'] == 'Inputs':
                for item in node['parameters']['assignments']['assignments']:
                    item['value'] = values.get(item['name'], item['value'])
            if node['type'] == 'n8n-nodes-base.httpRequest':
                node['parameters']['url'] = node['parameters']['url'].replace('https://api.github.com', github)
                if node['parameters'].get('authentication') == 'predefinedCredentialType':
                    del node['parameters']['authentication'], node['parameters']['nodeCredentialType']
                if node['parameters'].get('genericAuthType') == 'httpHeaderAuth':  # bind the test-only Header Auth credential
                    node['credentials'] = {'httpHeaderAuth': {'id': CREDENTIAL_ID, 'name': 'Test runner header auth'}}
        with tempfile.TemporaryDirectory(prefix='n8n-fixture-') as directory:
            Path(directory, 'workflow.json').write_text(json.dumps(workflow))
            Path(directory, 'credentials.json').write_text(json.dumps([{
                'id': CREDENTIAL_ID, 'name': 'Test runner header auth', 'type': 'httpHeaderAuth',
                'data': {'name': 'Authorization', 'value': 'Bearer ' + self.token}}]))
            script = ('n8n import:credentials --input=/fx/credentials.json && n8n import:workflow --input=/fx/workflow.json '
                      '&& n8n execute --id=fixtureWorkflow1 --rawOutput')
            result = subprocess.run(
                ['docker', 'run', '--rm', '--add-host', 'host.docker.internal:host-gateway', '-v', directory + ':/fx:ro',
                 '-e', 'N8N_DIAGNOSTICS_ENABLED=false', '-e', 'N8N_VERSION_NOTIFICATIONS_ENABLED=false',
                 '-e', 'N8N_TEMPLATES_ENABLED=false', '-e', 'N8N_RUNNERS_ENABLED=false',
                 '--entrypoint', 'sh', IMAGE, '-c', script], text=True, capture_output=True, timeout=240)
        output = result.stdout + result.stderr
        imported = 'Successfully imported' in output
        self.assertTrue(imported, output[-3000:])
        failed = result.returncode != 0 or 'Execution was NOT successful' in output or self.workflow_error(output)
        return {'ok': not failed, 'error': output}


class RealN8nTests(RealEngine, base.StartTaskIntegrationTests):
    # n8n CLI cannot be interrupted at a chosen node; those scenarios are covered by the simulated executor suite.
    test_interrupted_executions_resume_with_the_same_run_id = None

    def test_loopback_runner_is_reachable_from_n8n_but_not_public(self):
        self.direct_url = f'http://127.0.0.1:{self.server.server_port}'
        self.direct = True
        self.assertEqual(self.server.server_address[0], '127.0.0.1')
        lan = subprocess.run(['ipconfig', 'getifaddr', 'en0'], text=True, capture_output=True).stdout.strip()
        if lan:
            with self.assertRaises(OSError):
                socket.create_connection((lan, self.server.server_port), timeout=2).close()
        result = self.poll()
        self.assertTrue(result['ok'], result['error'][-3000:])
        self.settle()
        self.assertEqual((self.github.lifecycle, self.launches()), (['factory:building'], 1))
        self.assertEqual(self.runner.get(self.RUN)['status'], 'succeeded')

    def test_wrong_header_auth_credential_is_rejected_by_runner(self):
        self.token = 'wrong-token-' + 'y' * 32
        self.assertFalse(self.poll()['ok'])
        self.assertEqual((self.github.lifecycle, self.launches()), (['factory:approved'], 0))
        self.token = base.TOKEN
        self.assertTrue(self.poll()['ok'])
        self.assertEqual(self.github.lifecycle, ['factory:building'])


if __name__ == '__main__':
    unittest.main()

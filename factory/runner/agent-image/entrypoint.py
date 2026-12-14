"""Read the trusted launch envelope before replacing this process with Codex."""
import json
import os
from pathlib import Path
import sys

# Read exactly the envelope without buffering any bytes of the prompt.
header = bytearray()
while not header.endswith(b'\n'):
    char = os.read(0, 1)
    if not char or len(header) >= 16384:
        sys.exit(2)
    header.extend(char)
launch = json.loads(header)
Path('/tmp/schema.json').write_text(json.dumps(launch['schema']))
args = ['codex', 'exec', '--ignore-user-config', '--disable', 'shell_snapshot',
        '--sandbox', 'danger-full-access', '-c', 'approval_policy="never"',
        '-c', 'model_provider="factory_proxy"',
        '-c', 'model_providers.factory_proxy.name="Factory model proxy"',
        '-c', 'model_providers.factory_proxy.base_url="http://factory-model-proxy:8080/v1"',
        '-c', 'model_providers.factory_proxy.wire_api="responses"',
        '-c', 'model_providers.factory_proxy.requires_openai_auth=false',
        '--json', '--cd', '/work', '--output-schema', '/tmp/schema.json']
if launch['session']:
    args.extend(['resume', launch['session']])
os.execvp(args[0], [*args, '-'])

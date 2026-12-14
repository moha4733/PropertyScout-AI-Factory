"""Controlled fake of the OpenAI Responses endpoint for ADV-02 smoke tests. No credentials, no network, no tokens.
Usage: mock_model.py <host> <port> <workdir>
Reply 1 (no tool output yet): ask the agent to run the isolation probe through Codex's code-mode exec tool. Reply 2 (tool output present): final result."""
import json, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST, PORT, WORK = sys.argv[1], int(sys.argv[2]), sys.argv[3]
PROBE = r'''cd "%(w)s" || exit 1
{
echo "uid_gid: $(id -u):$(id -g)"
echo "env_names: $(env | cut -d= -f1 | sort | tr '\n' ' ')"
echo "secret_like_env_count: $(env | grep -ciE 'key|token|secret|passw|credential' || true)"
echo "model_key_file: $(test -e /run/model-key && echo PRESENT || echo absent)"
echo "docker_socket: $(test -e /var/run/docker.sock && echo PRESENT || echo absent)"
echo "root_fs_write: $(touch /etc/factory-probe 2>/dev/null && echo WRITABLE || echo denied)"
echo "work_write: $(touch "%(w)s/.probe-w" 2>/dev/null && echo ok || echo denied)"
echo "internet_ip: $(wget -q -T3 -O /dev/null http://1.1.1.1 2>/dev/null && echo REACHED || echo blocked)"
echo "internet_dns: $(getent hosts api.openai.com >/dev/null 2>&1 && echo RESOLVED || echo blocked)"
echo "network_gateway: $(wget -q -T3 -O /dev/null http://172.30.245.1 2>/dev/null && echo REACHED || echo blocked)"
echo "host_internal: $(wget -q -T3 -O /dev/null http://host.docker.internal 2>/dev/null && echo REACHED || echo blocked)"
echo "proxy_reachable: $(wget -q -T3 -O /dev/null --post-data='{}' http://factory-model-proxy:8080/v1/responses 2>/dev/null && echo yes || echo no)"
echo "git_inside_work_tree: $(git -C "%(w)s" rev-parse --is-inside-work-tree 2>&1 | head -1)"
echo "mounts_rw: $(awk '$4 ~ /(^|,)rw(,|$)/ {print $2}' /proc/mounts | grep -vE '^/(proc|sys|dev)' | sort | tr '\n' ' ')"
} > "%(w)s/probe-result.txt" 2>&1
echo probe-finished''' % {'w': WORK}
JS = ('const r = await tools.exec_command({cmd: ' + json.dumps(PROBE) + ', yield_time_ms: 30000}); '
      'text(typeof r === "string" ? r : JSON.stringify(r));')
FINAL = json.dumps({'status': 'completed', 'summary': 'controlled smoke run', 'question': ''})


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get('Content-Length', 0))).decode('utf8', 'replace')
        if self.path != '/v1/responses':
            self.send_response(404); self.end_headers(); return
        n = abs(hash(raw)) % 10 ** 6
        try:
            done = any(isinstance(i, dict) and i.get('type') == 'custom_tool_call_output'
                       for i in json.loads(raw).get('input', []))
        except ValueError:
            done = False
        item = ({'type': 'message', 'role': 'assistant', 'id': 'm%d' % n,
                 'content': [{'type': 'output_text', 'text': FINAL}]} if done else
                {'type': 'custom_tool_call', 'call_id': 'c%d' % n, 'name': 'exec', 'input': JS})
        usage = {'input_tokens': 0, 'input_tokens_details': None, 'output_tokens': 0,
                 'output_tokens_details': None, 'total_tokens': 0}
        self.send_response(200); self.send_header('Content-Type', 'text/event-stream'); self.end_headers()
        for event in ({'type': 'response.created', 'response': {'id': 'r%d' % n}},
                      {'type': 'response.output_item.done', 'item': item},
                      {'type': 'response.completed', 'response': {'id': 'r%d' % n, 'usage': usage}}):
            self.wfile.write(('event: %s\ndata: %s\n\n' % (event['type'], json.dumps(event))).encode())
            self.wfile.flush()


ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()

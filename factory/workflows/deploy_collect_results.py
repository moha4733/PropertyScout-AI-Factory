"""Credential-preserving merge of the reviewed Collect Results export into the LIVE workflow (read-only; writes a file).
usage: deploy_collect_results.py <live-export.json> <repo-collect-results.json> <merged-out.json>
Rules: the repo is the source of truth for logic (node parameters, connections); the live workflow keeps its identity, its
Inputs node (owner, repo, Product Owner, runner URL, exclusions...), node IDs and credential bindings. New nodes that call
GitHub with the predefined githubApi credential are bound to the same owner credential the live label-moving node uses.

Credential policy (PR_BOT_NODES): attaching a label to a pull request is done with the pull-request bot credential
(the one that creates the PR), not with the owner credential. The owner credential has Issues access but GitHub answers
HTTP 403 "Resource not accessible by personal access token" when it adds a label to a PR (found in the live run of
Issue #50 / PR #51). No credential is created or broadened: the node is bound to a credential that already exists live."""
import copy, json, sys

PR_BOT_NODES = ('Add flagged label to PR',)
PR_BOT_REFERENCE = 'Create pull request'


def load(path):
    text = open(path).read()
    start = min(i for i in (text.find('[{'), text.find('{"'), text.find('{\n')) if i >= 0)
    data = json.JSONDecoder().raw_decode(text[start:])[0]
    return data[0] if isinstance(data, list) else data


def merge(live, repo):
    """Return (merged, report_lines, problems)."""
    L = {n['name']: n for n in live['nodes']}
    reference = L['Set Issue labels']['credentials']          # owner credential (Issues read/write) used for label changes
    pr_bot = L[PR_BOT_REFERENCE]['credentials']               # pull-request bot credential
    merged = copy.deepcopy(repo)
    added, kept_inputs = [], False
    for node in merged['nodes']:
        name = node['name']
        if name in L:
            node['id'] = L[name]['id']
            if L[name].get('credentials'): node['credentials'] = copy.deepcopy(L[name]['credentials'])
            if name == 'Inputs':
                node['parameters'] = copy.deepcopy(L[name]['parameters']); kept_inputs = True
        else:
            added.append(name)
            if node['type'].endswith('httpRequest') and node['parameters'].get('nodeCredentialType') == 'githubApi':
                node['credentials'] = copy.deepcopy(reference)
        if name in PR_BOT_NODES:
            node['credentials'] = copy.deepcopy(pr_bot)
    for key in ('id', 'name', 'settings'):
        merged[key] = live[key]
    merged['active'] = False                                   # activated afterwards with publish:workflow, as in basic-b-switch.sh
    removed = sorted(set(L) - {n['name'] for n in merged['nodes']})
    problems = []
    if not kept_inputs: problems.append('Inputs node not found')
    if removed: problems.append('live nodes missing from the reviewed export: %s' % removed)
    for n in merged['nodes']:
        if n['type'].endswith('httpRequest') and not n.get('credentials'): problems.append('no credential bound: ' + n['name'])
    allowed = {c['name'] for n in live['nodes'] for c in (n.get('credentials') or {}).values()}
    for n in merged['nodes']:
        for c in (n.get('credentials') or {}).values():
            if c['name'] not in allowed: problems.append('unknown credential on ' + n['name'])
    live_creds = {n['name']: n.get('credentials') for n in live['nodes'] if n.get('credentials')}
    rebound = []
    for name, creds in live_creds.items():
        m = next((n for n in merged['nodes'] if n['name'] == name), None)
        if m is not None and m.get('credentials') != creds:
            (rebound if name in PR_BOT_NODES else problems).append(name if name in PR_BOT_NODES else 'credential binding changed on ' + name)
    report = ['live nodes %d -> merged nodes %d; added: %s' % (len(L), len(merged['nodes']), added),
              'credential bindings preserved on %d existing nodes; new GitHub nodes bound to %s' % (len(live_creds) - len(rebound), sorted({c['name'] for c in reference.values()})),
              'policy: PR label nodes bound to the PR bot credential %s (rebound from live: %s)' % (sorted({c['name'] for c in pr_bot.values()}), rebound or 'none, already bound'),
              'Inputs preserved from live (owner/repo/Product Owner/runner settings): %s' % kept_inputs]
    return merged, report, problems


if __name__ == '__main__':
    merged, report, problems = merge(load(sys.argv[1]), load(sys.argv[2]))
    print('\n'.join(report))
    if problems:
        print('PROBLEMS:'); [print('  -', p) for p in problems]; sys.exit(1)
    json.dump([merged], open(sys.argv[3], 'w'))
    print('merged file written (no n8n change made)')

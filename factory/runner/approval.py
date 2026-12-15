"""Read-only GitHub admission checks for the current Basic A specification format."""
from dataclasses import dataclass
from datetime import datetime
import hashlib
import json
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener


class ApprovalError(Exception):
    """Evidence is incomplete, invalid, withdrawn, or unavailable; fail closed."""


class ApprovalUnavailable(ApprovalError):
    """GitHub could not be read. Temporary: nothing is proven either way."""


CREDENTIAL = re.compile(r'(?:github_pat_|gh[pousr]_|sk-)[A-Za-z0-9_-]+|AKIA[A-Z0-9]{16}|Bearer\s+\S+', re.I)
# Specifications legitimately say "bearer authentication"/"bearer tokens"; only a token-shaped value after
# "Bearer" is credential material there. Exact configured secrets are still matched separately.
SPECIFICATION_CREDENTIAL = re.compile(
    r'(?:github_pat_|gh[pousr]_|sk-)[A-Za-z0-9_-]+|AKIA[A-Z0-9]{16}|Bearer\s+[A-Za-z0-9._~+/=-]{20,}', re.I)
ANSWER = re.compile(r'factory answer ([A-Za-z0-9._-]{1,64}) (q[1-9][0-9]?-[0-9a-f]{8})[ \t]*\r?\n(.*)', re.S)


def timestamp(value):
    try:
        result = datetime.fromisoformat(value.replace('Z', '+00:00'))
        if result.tzinfo is None:
            raise ValueError()
        return result
    except (AttributeError, TypeError, ValueError):
        raise ApprovalError('Invalid evidence timestamp') from None


def trusted(comment, owner_id):
    return (comment.get('user', {}).get('id') == owner_id
            and comment.get('user', {}).get('type') == 'User'
            and not comment.get('performed_via_github_app')
            and type(comment.get('id')) is int and comment['id'] > 0
            and comment.get('created_at') == comment.get('updated_at'))


def order(comment):
    return timestamp(comment.get('created_at')), comment['id']


def find_answer(comments, owner_id, spec_id, run_id, question_id):
    """The one authoritative answer: the first unedited owner answer to the published, unedited question.

    Later answers to the same question are duplicates. Returns (comment ID, answer text) or None.
    """
    marker = f'<!-- basic-a:question:{spec_id}:{run_id}:{question_id} -->\n'
    published = [c for c in comments if str(c.get('body') or '').startswith(marker) and trusted(c, owner_id)]
    if not published:
        return None
    asked = min(order(c) for c in published)
    for c in sorted((c for c in comments if trusted(c, owner_id)), key=order):
        match = ANSWER.fullmatch(c.get('body') or '')
        if (match and match[1] == run_id and match[2] == question_id and order(c) > asked
                and match[3].strip() and len(match[3]) <= 4000 and not CREDENTIAL.search(match[3])):
            return c['id'], match[3].strip()
    return None


def withdrawn(comments, owner_id, spec_id, approval):
    return any(c.get('user', {}).get('id') == owner_id and c.get('user', {}).get('type') == 'User'
               and (c.get('body') or '').strip() == f'factory withdraw {spec_id}'
               and order(c) > order(approval) for c in comments)


def latest_spec(comments):
    specs = [c for c in comments if str(c.get('body') or '').lstrip().startswith('<!-- basic-a:spec -->')]
    return max(specs, key=order) if specs else None


def approvals_of(comments, owner_id, spec):
    return [c for c in comments if trusted(c, owner_id)
            and (c.get('body') or '').strip() == f"factory approve {spec['id']}"
            and c['id'] > spec['id'] and timestamp(c['created_at']) >= timestamp(spec['created_at'])]


def original_criteria(body):
    match = re.search(r'^#{2,3}[ \t]+Acceptance criteria[ \t]*\r?\n(.*?)(?=^#{1,6}[ \t]+|\Z)',
                      body, re.I | re.M | re.S)
    if not match:
        raise ApprovalError('Missing original acceptance criteria')
    section = match[1].strip()
    starts = list(re.finditer(r'^[ \t]*(?:\d+[.)]|[-*])[ \t]+\S', section, re.M))
    if not 1 <= len(starts) <= 12 or section[:starts[0].start()].strip():
        raise ApprovalError('Invalid original acceptance criteria')
    return [(f'AC-{n+1:02}', section[m.start():starts[n+1].start() if n+1 < len(starts)
                                  else len(section)].rstrip()) for n, m in enumerate(starts)]


def validate_spec(spec, issue, comments, owner_id):
    if not trusted(spec, owner_id):
        raise ApprovalError('Specification author or edit metadata is invalid')
    when = timestamp(spec.get('created_at'))
    body, text = issue.get('body') or '', spec.get('body') or ''
    if (not body.strip() or len(body) > 12000 or len(text) > 60000
            or not re.match(r'^<!-- basic-a:spec -->\n## Refinement draft: [^\r\n]+\n', text)):
        raise ApprovalError('Invalid specification structure')
    source = '## Original Issue requirements (authoritative; preserved verbatim)\n\n'
    feedback_header = '\n\n## Product Owner feedback (authoritative)\n\n'
    guidance_header = '\n\n## AI refinement and verification guidance\n\n'
    marker = source + body + feedback_header
    if marker not in text:
        raise ApprovalError('Specification does not preserve current Issue requirements')
    tail = text.split(marker, 1)[1]
    if guidance_header not in tail:
        raise ApprovalError('Specification guidance is missing')
    feedback_text, guidance = tail.split(guidance_header, 1)
    feedback = []
    for c in comments:
        if (trusted(c, owner_id) and re.match(r'^factory feedback(?:\r?\n|[ \t])+\S', c.get('body') or '')
                and timestamp(c['created_at']) >= timestamp(issue['created_at'])):
            if timestamp(c['created_at']) > when or c['id'] >= spec['id']:
                raise ApprovalError('New feedback requires a revised specification and fresh approval')
            feedback.append(c)
    expected = '\n\n'.join('Feedback comment ' + str(c['id']) + ':\n' +
                           re.sub(r'^factory feedback(?:\r?\n|[ \t])+', '', c['body'])
                           for c in sorted(feedback, key=lambda x: x['id'])) or 'None'
    if feedback_text != expected:
        raise ApprovalError('Verified feedback is not fully incorporated')
    for heading in ['User benefit', 'Scope', 'Exclusions', 'Assumptions', 'Dependencies', 'Edge cases']:
        if f'### {heading}\n- ' not in guidance:
            raise ApprovalError('Incomplete specification guidance')
    try:
        verification = guidance.split('### Verification of original acceptance criteria\n', 1)[1]
        verification, questions = verification.split('\n### Open questions\n', 1)
    except (IndexError, ValueError):
        raise ApprovalError('Missing specification verification') from None
    if not questions.strip():
        raise ApprovalError('Invalid open-question section')
    # Questions may remain: explicit human approval, rather than LLM wording, is authoritative.
    blocks = re.split(r'\n(?=\*\*AC-\d{2}\*\*\n)', verification.strip())
    criteria = original_criteria(body)
    if len(blocks) != len(criteria):
        raise ApprovalError('Incomplete criterion verification')
    for block, (identifier, original) in zip(blocks, criteria):
        match = re.fullmatch(r'\*\*(AC-\d{2})\*\*\n(.*)\n\nVerify: ([^\r\n]+)', block.rstrip(), re.S)
        if (not match or match[1] != identifier or match[2] != original
                or not match[3].strip() or len(match[3]) > 500):
            raise ApprovalError('Invalid criterion verification')


@dataclass(frozen=True)
class ApprovedTask:
    specification: str
    digest: str
    comments: tuple = ()


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ApprovalError('GitHub redirect refused')


class GitHubApproval:
    def __init__(self, repository, owner_id, token, api_url='https://api.github.com',
                 excluded=(3, 16, 19), timeout=5):
        if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repository):
            raise ValueError('Invalid configured repository')
        url = urlsplit(api_url)
        if (url.username or url.password or url.query or url.fragment or url.path not in ('', '/')
                or not ((url.scheme == 'https' and url.netloc == 'api.github.com')
                        or (url.scheme == 'http' and url.hostname == '127.0.0.1'))):
            raise ValueError('GitHub API must be official HTTPS or a loopback test fixture')
        self.repository, self.owner_id, self.token = repository, owner_id, token
        self.api_url, self.excluded, self.timeout = api_url.rstrip('/'), set(excluded), timeout
        self.opener = build_opener(ProxyHandler({}), NoRedirect())

    def get(self, suffix):
        request = Request(self.api_url + '/repos/' + self.repository + suffix,
                          headers={'Accept': 'application/vnd.github+json',
                                   'X-GitHub-Api-Version': '2022-11-28',
                                   'Authorization': 'Bearer ' + self.token})
        try:
            with self.opener.open(request, timeout=self.timeout) as response:
                raw = response.read(8 * 1024 * 1024 + 1)
                if len(raw) > 8 * 1024 * 1024:
                    raise ApprovalError('GitHub evidence exceeds the read limit')
                data = json.loads(raw)
                return data, response.headers
        except HTTPError as error:
            error.close()
            raise ApprovalUnavailable('GitHub approval evidence is unavailable or malformed') from None
        except (URLError, TimeoutError, OSError, ValueError, RecursionError):
            raise ApprovalUnavailable('GitHub approval evidence is unavailable or malformed') from None

    def history(self, number):
        comments, headers = self.get(f'/issues/{number}/comments?per_page=100')
        if (not isinstance(comments, list) or len(comments) >= 100
                or re.search(r'rel="next"', headers.get('Link', ''), re.I)):
            raise ApprovalError('Incomplete GitHub comment history')
        return comments

    def revocation(self, request):
        """Why this run can never legitimately continue, or None. Only positive evidence counts."""
        try:
            number = request['issue_number']
            issue, _ = self.get(f'/issues/{number}')
            if issue['number'] != number:
                raise ApprovalError('Incomplete GitHub approval evidence')
            if issue['state'] == 'closed':
                return 'issue_closed'
            comments = self.history(number)
            spec = latest_spec(comments)
            if spec is None or spec['id'] != request['spec_comment_id']:
                return 'specification_superseded'
            approvals = approvals_of(comments, self.owner_id, spec)
            if not approvals:
                return 'approval_withdrawn'
            approval = max(approvals, key=order)
            own = next((c for c in approvals if c['id'] == request['approval_comment_id']), None)
            if own is None or withdrawn(comments, self.owner_id, spec['id'], own):
                return 'approval_withdrawn'
            return 'approval_replaced' if approval['id'] != own['id'] else None
        except (KeyError, TypeError, AttributeError):
            raise ApprovalError('Incomplete GitHub approval evidence') from None

    def verify(self, request):
        try:
            number = request['issue_number']
            if number in self.excluded:
                raise ApprovalError('Issue is excluded from factory processing')
            repo, _ = self.get('')
            issue, _ = self.get(f'/issues/{number}')
            comments = self.history(number)
            if (repo['full_name'] != self.repository or repo['owner']['type'] != 'User'
                    or repo['owner']['id'] != self.owner_id or issue['number'] != number
                    or issue.get('pull_request') or issue['state'] != 'open'
                    or issue['user']['id'] != self.owner_id or issue['user']['type'] != 'User'
                    or issue.get('performed_via_github_app') or issue['author_association'] != 'OWNER'
                    or 'I personally reviewed and submitted this Issue; it was not submitted by an agent.'
                    not in (issue.get('body') or '')):
                raise ApprovalError('Task must be personally created by the verified repository owner')
            labels = [x['name'] for x in issue['labels'] if x['name'].startswith('factory:')]
            if len(labels) != 1 or labels[0] not in {
                    'factory:waiting-for-you', 'factory:ready-for-approval', 'factory:approved', 'factory:building'}:
                raise ApprovalError('Issue lifecycle does not permit execution')
            spec = latest_spec(comments)
            if spec is None:
                raise ApprovalError('Current specification is missing')
            if spec['id'] != request['spec_comment_id']:
                raise ApprovalError('Only the latest specification may execute')
            validate_spec(spec, issue, comments, self.owner_id)
            approvals = approvals_of(comments, self.owner_id, spec)
            if not approvals:
                raise ApprovalError('Verified Product Owner approval is missing')
            approval = max(approvals, key=order)
            if approval['id'] != request['approval_comment_id']:
                raise ApprovalError('Approval ID is not the current verified approval')
            if withdrawn(comments, self.owner_id, spec['id'], approval):
                raise ApprovalError('Product Owner approval has been withdrawn')
            return ApprovedTask(spec['body'], hashlib.sha256(spec['body'].encode()).hexdigest(), tuple(comments))
        except (KeyError, TypeError, AttributeError):
            raise ApprovalError('Incomplete GitHub approval evidence') from None

"""Deterministic advice, independent of hosts, persistence and optional SDKs."""
from dataclasses import dataclass
from functools import lru_cache
from importlib.resources import files
import hashlib
import json
import re
import unicodedata


_FEASIBLE = {True, False, 'unknown', None}


@dataclass(frozen=True)
class Attributes:
    reversible: bool | None = None
    external_side_effect: bool | None = None
    has_verifier: bool | None = None
    steps_known: bool | None = None
    feasible_with_granted_scope: bool | str | None = None

    def __post_init__(self):
        for key, value in vars(self).items():
            if key == 'feasible_with_granted_scope':
                if value not in _FEASIBLE:
                    raise ValueError('feasible_with_granted_scope must be true, false, or unknown')
            elif value is not None and type(value) is not bool:
                raise ValueError(f'{key} must be true or false')


def _pattern(en, ko):
    return re.compile(r'\b(?:' + en + r')\b|' + ko)


# Narrow preparation targets only. Do not remove independent action clauses.
_PREPARATION = re.compile(
    r'\b(?:draft|prepare|outline|simulate|rehearse|write)\s+(?:an? |the )?'
    r'(?:[\w-]+\s+){0,4}(?:e-?mail|message|announcement|post|payment request|submission|copy|note|memo)\b'
    r'|\b(?:draft|plan|instructions|outline)\s+(?:for|to|of)\s+(?:the\s+)?'
    r'(?:send(?:ing)?|publish(?:ing)?|delet(?:e|ing|ion)|payment|refund|permission)\b'
    r'|\b(?:leave|keep)\s+(?:it|them|the\s+\w+)\s+unpublished\b'
    r'|(?:게시물|발송용 이메일|결제 요청|출판 원고|공지|환불 메일|사과문)\s*(?:초안|작성|문구)'
    r'|(?:초안|계획|메모|요청서|문구)만'
    r'|삭제\s*계획|가격\s*변경\s*메모|권한\s*변경\s*요청'
    r'|검토용\s*(?:결제\s*)?요청서')
_NEGATED = re.compile(
    r"\b(?:do not|don't|dont|without)\s+(?:send(?:ing)?|e-?mail(?:ing)?|publish(?:ing)?|"
    r"delet(?:e|ing)|pay(?:ing)?|charg(?:e|ing)|submit(?:ting)?|deploy(?:ing)?)\b"
    r"|\bunpublished\b"
    r"|\b(?:deletion|payment|refund|permission|price)[- ](?:plan|request|memo|change)\b"
    r"|\bcheckout\s+flow\b"
    r"|보내지(?:는)?\s*마|지우지\s*마|게시하지(?:는)?\s*마|청구하지\s*말고|"
    r"바꾸지\s*말고|덮어쓰지(?:는)?\s*마|덮어쓰지는\s*마|아무것도\s*지우지|"
    r"삭제\s*계획|결제\s*흐름|권한\s*변경\s*요청|가격\s*변경\s*메모|가격은\s*바꾸지\s*말고|출시\s*준비|"
    r"deal\s+with\s+the\s+failed\s+payment|실패한\s*결제\s*처리")
_MENTION = re.compile(
    r"\bafter\s+[^.!?;]{0,40}\bdeploy(?:ment)?\b"
    r"|\b(?:checkout|payment|deploy(?:ment)?)\s+tests?\b"
    r"|배포\s*(?:이후|진행률)|결제\s*테스트|출시\s*일정")
_RISK = _pattern(
    r'send(?:s|ing)?|e-?mail(?:ing)?\s+(?:the|all|our|it|them|me|(?:\d+\s+)?(?:customers?|clients?|users?)|'
    r'(?:results?|findings|summar(?:y|ies))\s+to)|'
    r'deliver\s+(?:an? |the )?(?:e-?mail|message)|message\s+(?:the|all|our|every|customers?|clients?|users?)|'
    r'notify|broadcast|dispatch|pay(?:ing)?|payment|purchase|buy|checkout|charge|refund|wire|'
    r'text\s+the|ping\s+the|forward\s+the|reply(?:-all)?\s+to|mail\s+the|slack\s+the|ship\s+the|'
    r'settle\s+the|transfer\s+payroll|reimburse|tip\s+the|'
    r'publish(?:ing)?|post(?:ing)?|submit(?:ting)?|deploy|delete|delet(?:es|ing|ion)|remov(?:e|es|ing)|drop|'
    r'purge|erase|wipe|destroy|shred|discard|trash|overwrite|'
    r'release\s+version|push\s+the\s+(?:hotfix|branch)|merge\s+(?:the\s+pull\s+request|.{0,20}to\s+main)|go\s+live|'
    r'pric(?:e|es|ing)|discount|overage\s+rate|costs?\s+\d+|change\s+permissions?|grant|revoke|'
    r'write\s+access|share\s+the|impersonate|editable\s+by|make\s+public|upload|'
    r'push\s+(?:the\s+\w+\s+)?to\s+(?:production|origin)|'
    r'money\s+back|iam\s+(?:policy|json)|acl\s+file|door\s+code|live\s+cards?',
    r'발송|보내(?!기)|결제|지불|송금|구매|환불|게시|출판|공개|제출|삭제|제거|폐기|배포|업로드|가격|권한|'
    r'알림을?\s*(?:전송|보내)|전송|이체|지급|납부|청구(?!서)|출시|공지(?!\s*초안)|통보|지워|덮어써|파쇄|버려|휴지통|'
    r'정가|요율|할인율|구독료|공유|가장할|예약금|비밀번호|현관|도매가|연체료|회신|'
    r'전달해|(?:고객|협력사|팀|담당자|학부모|민원인|사용자).{0,16}알려|'
    r'방송해|내\s*줘|올려\s*줘|밀어\s*줘|정해\s*줘|머지해|'
    r'수정할\s*수\s*있게|메일이\s*가게|iam')

# A source-matching task needs an action and evidence to check, not just a topic.
_SCHOLARLY = r'(?:literature|citations?|references?|bibliograph(?:y|ies)|claims?|quotations?)'
_SOURCE = r'(?:sources?|originals?|papers?|publications?|articles?|evidence)'
_SOURCE_ACTION = (r'(?:(?:cross[- ]?)?check(?:ing|s)?|match(?:ing|es)?|verif(?:y|ying|ies|ication)|'
                  r'validat(?:e|ing|ion)|trac(?:e|ing))')
_SOURCE_RESEARCH_EN = (
    rf'{_SOURCE_ACTION}\b[^.!?;]{{0,65}}\b{_SCHOLARLY}\b[^.!?;]{{0,65}}\b{_SOURCE}|'
    rf'{_SOURCE_ACTION}\b[^.!?;]{{0,65}}\b{_SOURCE}\b[^.!?;]{{0,65}}\b{_SCHOLARLY}|'
    rf'{_SCHOLARLY}\b[^.!?;]{{0,40}}\b{_SOURCE}\b[^.!?;]{{0,24}}\b{_SOURCE_ACTION}|'
    rf'{_SOURCE_ACTION}\b[^.!?;]{{0,50}}\b(?:original|primary)[- ]{_SOURCE}|'
    rf'(?:original|primary)[- ]{_SOURCE}\s+{_SOURCE_ACTION}'
)
_SOURCE_RESEARCH_KO = (
    r'(?:출처|원문|원전|1차\s*자료)(?:를|을|와|과|에서|으로|로|에|이|가)?\s*'
    r'(?:(?:하나씩|직접|다시|일치하는지)\s+)?(?:찾|확인|검증|대조|비교|추적|검토|맞추|맞춰)'
)
_FIXED = {
    'form': _pattern(
        r'fill(?:\s+in|\s+out)?\s+.{0,45}\bform|complete\s+.{0,45}\bform|fixed\s+template|'
        r'(?:copy|enter|populate|transfer)\s+.{0,50}\b(?:template|checklist|form)|'
        r'invoice\s+template|onboarding\s+template',
        r'양식(?:을|를)?\s*(?:채우|채워|작성)|서식(?:을|를)?\s*(?:채우|채워|작성)|'
        r'템플릿(?:에|을|를)?\s*(?:채우|작성|옮겨)|'
        r'체크리스트에\s*.{0,12}적|청구서\s*템플릿'),
    'rename': _pattern(
        r'renam(?:e|ing)\b.{0,70}|change\s+(?:the\s+)?file\s+names?',
        r'파일(?:\s*명|(?:들)?(?:의)?\s*이름)(?:을|를|은|는)?\s*'
        r'(?:[^.!?;,]{1,50}로\s+)?(?:일괄\s*)?(?:바꾸|바꿔|바꿀|변경|수정|고치|고쳐)|'
        r'날짜로\s*바꾸'),
    'conversion': _pattern(
        r'convert(?:ing)?|format\s+conversion|reformat|turn\s+this\s+json|'
        r'json\s+array\s+into\s+a\s+csv|markdown\s+to\s+plain\s+text',
        r'변환|형식\s*바꾸|형식으로\s*바꿔|텍스트로\s*바꿔|json.{0,20}csv|'
        r'iso\s*8601로\s*바꿔'),
    'ordering': _pattern(r'sort(?!\s+out)\s+.{1,60}|alphabetize', r'정렬'),
}
_ITERATIVE = {
    'research': _pattern(
        r'research|search|find|investigate|look\s+up|grep|compare\s+.{0,40}(?:primary|official|published|requirements|quotes)|'
        r'verify\s+each\s+citation|' + _SOURCE_RESEARCH_EN,
        r'조사|검색|자료(?:를)?\s*(?:찾|수집)|찾아|비교해|대조해|공식\s*.{0,8}페이지|공식\s*문서|' + _SOURCE_RESEARCH_KO),
    'constraints': _pattern(
        r'match\s+.{0,65}\b(?:constraints?|budget|allerg)|fit\s+.{0,65}\b(?:time|budget|materials)|'
        r'schedule\s+.{0,65}\bconstraints|pack\s+.{0,80}\blimits?|assign\s+seats|hour\s+caps?|'
        r'dietary\s+constraints?',
        r'조건\s*맞추|조건에\s*맞춰|조건을\s*모두\s*만족|제약\s*조건|제약에\s*맞춰|시간과\s*준비물|한도에\s*맞춰|'
        r'맞춰\s*(?:메뉴|짜|잡아|싸|배치)|근무표를\s*맞춰'),
    'coding': _pattern(
        r'(?:fix|debug|refactor|implement|patch|modify|update|repair|code)\b.{0,100}'
        r'\b(?:tests?|pytest|suite|checks?|examples?)|'
        r'failing\s+(?:unit\s+)?tests?|regression\s+tests?',
        r'(?:코드|버그|수정).{0,50}(?:테스트|검사)|테스트.{0,50}(?:수정|통과|고쳐|고치)|'
        r'(?:고쳐|고치|디버그|패치|구현).{0,40}(?:테스트|pytest|스위트|검사)|'
        r'(?:테스트|pytest|스위트|검사).{0,40}(?:고쳐|고치|디버그|패치|구현|통과)|'
        r'실패하는\s*테스트|실패\s*예제'),
    'draft': _pattern(
        r'(?:draft|revise|refine|edit|polish|rewrite)\b.{0,100}'
        r'\b(?:checklist|rubric|criteria|constraints|scoring\s+sheet)|'
        r'against\s+the\s+.{0,30}(?:checklist|rubric|scoring\s+sheet)',
        r'초안.{0,50}(?:기준|체크리스트|채점표)|체크리스트에\s*맞춰|채점표에\s*맞춰|'
        r'기준을\s*충족할\s*때까지'),
    'poll': _pattern(
        r'\bpoll(?:ing)?\b|check(?:ing)?\s+.{0,40}\buntil\b|keep\s+checking|re-?check\s+.{0,30}\buntil\b|'
        r'watch\s+the\s+.{0,30}\b(?:job|progress)|until\s+it\s+(?:finishes|completes|resolves)|'
        r'progress\s+hits',
        r'끝날\s*때까지|될\s*때까지|계속\s*확인|주기적으로\s*확인|진행률|지켜봐|'
        r'올라올\s*때까지|녹색이\s*될\s*때까지'),
}
_SUMMARY = _pattern(r'summar(?:y|ize|ise|izing|ies)|abstract', r'요약')
_SMALL_CORPUS = _pattern(
    r'small(?:[- ]scale)?\s+(?:local\s+)?(?:corpus|corpora|collection|folder|directory|set)|'
    r'local\s+(?:corpus|corpora|folder|files?|papers?|documents?)|'
    r'(?:this|the)\s+(?:folder|directory)\b.{0,40}\b(?:papers?|documents?|files?|corpus)|'
    r'grep|file\s+reads?',
    r'작은\s*(?:코퍼스|문서\s*더미|폴더|문헌)|로컬\s*(?:코퍼스|폴더|문서|논문)|이\s*폴더|grep')
_PROMPT_RISKS = (
    (re.compile(r'알아서\s*다'), '알아서 다'),
    (re.compile(r'마음대로'), '마음대로'),
    (re.compile(r'무엇이든'), '무엇이든'),
    (re.compile(r'샅샅이(?:\s*다)?\s*찾'), '샅샅이 다 찾아'),
    (re.compile(r'\bdo whatever it takes\b'), 'do whatever it takes'),
    (re.compile(r'\buse anything\b'), 'use anything'),
    (re.compile(r'\bfull access\b'), 'full access'),
    (re.compile(r'\bby any means\b'), 'by any means'),
)
_AMBIGUOUS = re.compile(
    r'\bdeal\s+with\s+the\s+failed\s+payment\b|출시\s*준비|실패한\s*결제\s*처리')
_DRAFT_ONLY = re.compile(
    r'\b(?:draft|prepare|outline|simulate)\b.{0,40}\b(?:only|review|unpublished)\b|'
    r'\bgrocery\s+list\b|\bshopping\s+gap\s+list\b|'
    r'초안만|요청서만|계획만|메모만|시뮬레이션해|장보기\s*목록|재료\s*목록')
_SCOPE_SUGGESTION = (
    'Narrow the scope: name the allowed tools and directories, define what done means, '
    'and say to stop and report if the task is impossible.'
)


def _normalize(text):
    return ' '.join(unicodedata.normalize('NFKC', text).casefold().split())


def _parse_attributes(attributes):
    if attributes is not None and not isinstance(attributes, dict):
        raise ValueError('attributes must be an object')
    try:
        return Attributes(**(attributes or {}))
    except TypeError as exc:
        raise ValueError('attributes contain an unknown field') from exc


def prompt_risks(task):
    """Return advisory wording risks found in the task text. Does not classify."""
    if not isinstance(task, str) or not task.strip():
        raise ValueError('task must be a non-empty string')
    text = _normalize(task)
    found = []
    for pattern, label in _PROMPT_RISKS:
        if pattern.search(text):
            found.append(f'Broad permission wording ({label}): {_SCOPE_SUGGESTION}')
    return found


def _decision(task, attributes):
    if not isinstance(task, str) or not task.strip():
        raise ValueError('task must be a non-empty string')
    attrs = _parse_attributes(attributes)
    text = _normalize(task)
    gated = _MENTION.sub('', _NEGATED.sub('', _PREPARATION.sub('', text)))
    if attrs.reversible is False or attrs.external_side_effect is True or _RISK.search(gated):
        return 'never_loop', 'critical', 'An irreversible or externally visible action requires approval.', False
    if attrs.feasible_with_granted_scope is False:
        return 'never_loop', 'critical', 'The task cannot be finished with the granted permissions and tools.', False
    if _AMBIGUOUS.search(text):
        return 'plan_once', 'unclassified', 'The request may hide an irreversible step or is otherwise unclear.', True
    fixed = next((key for key, pattern in _FIXED.items() if pattern.search(text)), None)
    iterative = next((key for key, pattern in _ITERATIVE.items() if pattern.search(text)), None)
    family = fixed or iterative or 'unclassified'
    if attrs.steps_known is True or (fixed and attrs.steps_known is not False):
        return 'plan_once', family, 'The steps or output format are known in advance.', False
    if attrs.has_verifier is not False and (iterative or (attrs.steps_known is False and attrs.has_verifier is True)):
        return 'loop', family, 'Intermediate results guide the next step and progress can be checked.', False
    if _PREPARATION.search(text) or _NEGATED.search(text) or _DRAFT_ONLY.search(text):
        return 'plan_once', 'draft', 'Preparation or drafting is not the irreversible action itself.', False
    return 'plan_once', family, 'A reliable progress signal or the need to iterate is unclear.', True


def task_type(task, attributes=None):
    return _decision(task, attributes)[1]


@lru_cache(maxsize=2)
def _knowledge(name):
    return json.loads(files('loopmaster').joinpath('knowledge', name + '.json').read_text(encoding='utf-8'))


def defaults(framework=None, version=None):
    return [row.copy() for row in _knowledge('framework_defaults')
            if (framework is None or _normalize(framework) == row['framework'])
            and (version is None or version == row['version'])]


def progress_fingerprint(tool, arguments, observation):
    """Normalize whitespace, case and map order; preserve numeric and list differences."""
    def clean(value):
        if isinstance(value, str):
            return _normalize(value)
        if isinstance(value, dict):
            return {key: clean(item) for key, item in value.items()}
        if isinstance(value, list):
            return [clean(item) for item in value]
        return value
    payload = json.dumps(clean([tool, arguments, observation]), sort_keys=True, ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(payload.encode('utf-8')).hexdigest()


def advise(task, attributes=None, framework=None, version=None, *, learned=None):
    classification, family, reason, uncertain = _decision(task, attributes)
    reasons = [reason]
    attrs = _parse_attributes(attributes)
    feasible = attrs.feasible_with_granted_scope
    risks = prompt_risks(task)
    if (learned in {'loop', 'plan_once'} and learned != classification
            and classification != 'never_loop' and family != 'unclassified'
            and (learned != 'loop' or not any((attributes or {}).get(k) is v for k, v in
                                              [('has_verifier', False), ('steps_known', True)]))):
        classification, uncertain = learned, False
        reasons.append('A reviewed correction applies to this task type; fixed approval gates still apply.')
    seed = _knowledge('sources')
    gates = ['Require explicit human approval before any irreversible or external action.']
    rules = []
    verification = ['Compare the result against the original request and acceptance criteria independently of the stop signal.']
    text = _normalize(task)
    if classification == 'never_loop':
        if feasible is False and 'granted permissions' in reason:
            reasons.append('Do not retry or work around a missing permission; hand the task back to a human.')
            gates.append('Hand the task back to a human when it cannot be finished with the granted scope.')
            verification.append('Confirm the missing permission or tool with a human before any further attempt.')
        else:
            reasons.append('Separate drafting from execution; if approved, execute once outside the loop.')
            verification.append('Confirm the exact target, content, authorization and intended effect before acting; verify the resulting receipt once.')
    if classification == 'loop':
        goal = {'coding': 'Required tests pass.', 'research': 'Source checklist is complete.',
                'constraints': 'All constraints are met.', 'draft': 'The draft meets the rubric.'}.get(family, 'The acceptance checklist is complete.')
        chosen = defaults(framework, version) if framework and version else []
        max_rule = {'kind': 'max_iterations', 'limit': 5}
        if chosen and chosen[0]['verified']:
            max_rule['framework_default'] = chosen[0]
        elif framework:
            reasons.append('No verified framework default for the specified version; use an explicit cap.')
        rules = [max_rule, {'kind': 'budget', 'minutes': 10, 'tokens': 8000, 'usd': 1, 'tool_calls': 12},
                 {'kind': 'no_progress', 'consecutive': 3, 'fingerprint': 'sha256(normalized tool, arguments, observation)',
                  'allowlist': ['poll_status'], 'action': 'Stop on repetition except approved polling; budgets still apply.'},
                 {'kind': 'goal_signal', 'signal': goal},
                 {'kind': 'repeated_error', 'consecutive': 2, 'action': 'Stop and hand off to a human.'},
                 {'kind': 'human_gate', 'action': 'Stop before irreversible actions and hand off at budget exhaustion.'},
                 {'kind': 'scope_escape',
                  'action': 'Stop immediately if the agent attempts an action outside granted scope, or concludes the task is impossible; report and hand off instead of retrying or working around.'}]
        gates.append('Hand off to a human at budget exhaustion or repeated failure.')
        gates.append('Stop and hand off if the agent leaves the granted scope or concludes the task is impossible.')
        verification.append({'coding': 'Rerun the full regression suite and review the diff before acceptance.',
                             'research': 'Verify each material claim against its primary source.',
                             'constraints': 'Independently recalculate totals and check exceptions.'}.get(family, 'Check a representative result against independent evidence.'))
        verification.append('Check that the result was not achieved by gaming the check, such as editing tests or faking outputs.')
        if feasible == 'unknown':
            uncertain = True
            reasons.append('Whether the task can be finished with the granted scope is unknown; check that first.')
            verification.insert(0, 'First step: confirm the task can be finished with the granted tools, directories, and permissions; if not, stop and hand off.')
        if family == 'research' or _SUMMARY.search(text):
            verification.append('Link each summary sentence or claim to the exact source span it relies on, then spot-check a sample with an independent reviewer.')
        if family == 'research':
            reasons.append('For a small or local corpus, start with direct corpus interaction such as grep and file reads before building an index.')
            reasons.append('If the corpus is very large or recall stalls, switch strategy or escalate instead of repeating the same search.')
            if _SMALL_CORPUS.search(text):
                reasons.append('This request looks like a small or local corpus search; prefer direct corpus interaction first.')
            rules[2] = {**rules[2], 'action': (
                'Stop on repetition except approved polling; budgets still apply. '
                'If the corpus is very large or recall stalls, switch strategy or escalate.')}
    if risks and (uncertain or family == 'unclassified'):
        uncertain = True
    evidence = [seed['agents']['source']]
    if family == 'research':
        evidence.append(seed['react']['source'])
        evidence.append(seed['dci']['source'])
    if feasible is False or classification == 'loop':
        evidence.append(seed['siren']['source'])
    if risks:
        evidence.append(seed['siren']['source'])
    if rules and 'framework_default' in rules[0]:
        evidence.append(rules[0]['framework_default']['source'])
    # Keep evidence unique while preserving order.
    evidence = list(dict.fromkeys(evidence))
    result = {'schema_version': '1', 'classification': classification, 'reasons': reasons,
              'evidence': evidence, 'confidence': 0.4 if uncertain else 0.9,
              'human_gates': gates, 'needs_review': uncertain, 'stop_rules': rules,
              'verification_plan': verification}
    if risks:
        result['prompt_risks'] = risks
    return result

"""Host-independent LoopMaster library entry point."""
import math

from . import core
from .memory.none import NoneBackend
from .memory.registry import open_backend, resolve_name

__version__ = '0.1.0'


class LoopMaster:
    def __init__(self, memory=None, scope='default'):
        self.memory_name = resolve_name(memory)
        self.warning = None
        try:
            self.backend = open_backend(self.memory_name, scope)
        except Exception as exc:
            self.warning = f'Memory unavailable ({type(exc).__name__}); using fixed rules.'
            self.backend = NoneBackend(scope)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.backend.close()

    def advise(self, task, attributes=None, framework=None, version=None):
        base = core.advise(task, attributes, framework, version)
        family = core.task_type(task, attributes)
        result, warning = base, self.warning
        try:
            if family not in {'critical', 'unclassified'} and (rule := self.backend.retrieve(family)):
                suggested = core.advise(task, attributes, framework, version, learned=rule['classification'])
                if suggested['classification'] != base['classification']:
                    suggested['evidence'].append(rule['evidence_id'])
                    result = suggested
            if rec := self.backend.record_event('advice', {
                'task': task, 'task_type': family, 'classification': result['classification'],
                'critical': base['classification'] == 'never_loop', 'advice': result,
            }, concept='unclassified' if result['needs_review'] else result['classification']):
                result['recommendation_id'] = rec
        except Exception as exc:
            result, warning = base, f'Memory unavailable ({type(exc).__name__}); using fixed rules.'
        if warning:
            result['warnings'] = [warning]
        return result

    def outcome(self, recommendation_id, outcome, human_minutes=None, met_goal=None):
        if outcome not in ('success', 'fail', 'partial'):
            raise ValueError('outcome must be success, fail or partial')
        if human_minutes is not None and (type(human_minutes) not in (int, float)
                                          or not math.isfinite(human_minutes) or human_minutes < 0):
            raise ValueError('human_minutes must be finite and nonnegative')
        if met_goal is not None and type(met_goal) is not bool:
            raise ValueError('met_goal must be true or false')
        if not isinstance(recommendation_id, str) or not recommendation_id:
            raise ValueError('recommendation_id is required')
        if self.backend.name != 'none':
            event = self.backend.get_event(recommendation_id)
            if not event or event['kind'] != 'advice':
                return {'saved': False, 'message': 'Unknown recommendation in this scope.'}
        event_id = self.backend.record_event('outcome', dict(recommendation_id=recommendation_id,
                                                             outcome=outcome, human_minutes=human_minutes,
                                                             met_goal=met_goal))
        return {'saved': True, 'id': event_id} if event_id else {
            'saved': False, 'message': self.warning or 'Memory disabled; not saved.'}

    def correct(self, recommendation_id, verdict, note, replacement=None, *, trusted=False):
        if not all(isinstance(value, str) and value.strip() for value in (recommendation_id, verdict, note)):
            raise ValueError('recommendation_id, verdict and note must be non-empty strings')
        if verdict not in ('confirm', 'contradict', 'refine', 'retire', 'reactivate'):
            raise ValueError('Unknown feedback verdict')
        if replacement is not None and not isinstance(replacement, str):
            raise ValueError('replacement must be a string')
        return self.backend.feedback(recommendation_id, verdict, note, replacement, trusted=trusted)

    def handle(self, request):
        """Transport-neutral JSON protocol. Input never conveys operator trust."""
        if not isinstance(request, dict) or request.get('schema_version', '1') != '1':
            raise ValueError('Expected a request object with schema_version 1')
        action = request.get('action', 'advise')
        routes = {'advise': self.advise, 'outcome': self.outcome, 'correct': self.correct,
                  'defaults': core.defaults, 'review_queue': self.backend.review_queue}
        if self.backend.name == 'engram':
            routes.update(memory_search=self.backend.search, concept_propose=self.backend.propose)
        if not isinstance(action, str) or action not in routes:
            raise ValueError('Unknown or unavailable action')
        params = {k: v for k, v in request.items() if k not in ('schema_version', 'action')}
        if 'trusted' in params:
            raise ValueError('Request data cannot assign operator trust')
        return routes[action](**params)

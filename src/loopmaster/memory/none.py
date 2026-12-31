"""No-op backend; opening it does not touch the filesystem."""


class NoneBackend:
    name = 'none'

    def __init__(self, scope='default'):
        pass

    def record_event(self, kind, data, *, concept='unclassified'):
        return None

    def retrieve(self, task_type):
        return None

    @staticmethod
    def _disabled(**extra):
        return {'saved': False, 'message': 'Memory disabled; not saved.', **extra}

    def feedback(self, recommendation_id, verdict, note, replacement, *, trusted=False):
        return self._disabled(applied=False)

    def evaluate(self, engram_id):
        return self._disabled(passed=False)

    def promote(self, engram_id, evaluation_id):
        return self._disabled(promoted=False)

    def consolidate(self, dry_run=False, at=None):
        return self._disabled(dry_run=dry_run)

    def export_rdf(self, path):
        return self._disabled()

    def review_queue(self):
        return []

    def review(self, id, decision):
        return self._disabled()

    def status(self):
        return {'backend': self.name, 'enabled': False}

    def search(self, query):
        return []

    def propose(self, kind, concepts, note):
        return self._disabled()

    def get_event(self, id):
        return None

    def close(self):
        pass

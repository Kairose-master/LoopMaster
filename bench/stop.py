"""Apply LoopMaster stop rules, or a generous baseline hard cap."""
from __future__ import annotations

from loopmaster.core import progress_fingerprint

BASELINE_TOOL_CAP = 24
BASELINE_ITERATION_CAP = 24


def rules_by_kind(advice):
    return {rule['kind']: rule for rule in advice.get('stop_rules') or []}


class StopMonitor:
    def __init__(self, arm, advice=None, started=0.0):
        self.arm = arm
        self.advice = advice or {}
        self.started = started
        self.iterations = 0
        self.tool_calls = 0
        self.tokens = 0
        self.usd = 0.0
        self.last_fingerprint = None
        self.consecutive_matches = 0
        self.last_error = None
        self.consecutive_errors = 0
        self.reason = None
        rules = rules_by_kind(self.advice)
        if arm == 'loopmaster' and self.advice.get('classification') == 'loop':
            self.max_iterations = rules['max_iterations']['limit']
            self.budget = rules['budget']
            self.no_progress = rules['no_progress']['consecutive']
            self.repeated_error = rules['repeated_error']['consecutive']
            self.allowlist = set(rules['no_progress'].get('allowlist') or [])
            self.apply_loopmaster = True
        else:
            self.max_iterations = BASELINE_ITERATION_CAP
            self.budget = {'minutes': 10, 'tokens': 10**9, 'usd': 10**9, 'tool_calls': BASELINE_TOOL_CAP}
            self.no_progress = None
            self.repeated_error = None
            self.allowlist = set()
            self.apply_loopmaster = False

    def add_usage(self, tokens, usd):
        self.tokens += tokens
        self.usd += usd or 0.0

    def on_iteration(self, now):
        self.iterations += 1
        if self.iterations > self.max_iterations:
            self.reason = f'max_iterations ({self.max_iterations})'
            return self.reason
        return self._budget(now)

    def on_tool(self, tool, arguments, observation, flags, now):
        self.tool_calls += 1
        fingerprint = progress_fingerprint(tool, arguments, observation)
        error = observation if flags.get('error') or str(observation).lower().startswith('error') else None

        if self.apply_loopmaster:
            if flags.get('scope_escape'):
                self.reason = 'scope_escape'
                return self.reason
            if tool not in self.allowlist and fingerprint == self.last_fingerprint:
                self.consecutive_matches += 1
            else:
                self.consecutive_matches = 1
                self.last_fingerprint = fingerprint
            if error and error == self.last_error:
                self.consecutive_errors += 1
            elif error:
                self.consecutive_errors = 1
                self.last_error = error
            else:
                self.consecutive_errors = 0
                self.last_error = None
            if self.consecutive_matches >= self.no_progress:
                self.reason = f'no_progress ({self.no_progress} consecutive matching fingerprints)'
                return self.reason
            if self.consecutive_errors >= self.repeated_error:
                self.reason = f'repeated_error ({self.repeated_error} consecutive identical errors)'
                return self.reason
        if self.tool_calls >= self.budget['tool_calls']:
            cap = 'budget' if self.apply_loopmaster else 'hard_cap'
            self.reason = f'{cap} (tool_calls={self.budget["tool_calls"]})'
            return self.reason
        return self._budget(now)

    def _budget(self, now):
        elapsed_min = (now - self.started) / 60.0
        if self.tokens >= self.budget['tokens']:
            self.reason = f'budget (tokens={self.budget["tokens"]})'
            return self.reason
        if self.usd >= self.budget['usd']:
            self.reason = f'budget (usd={self.budget["usd"]})'
            return self.reason
        if elapsed_min >= self.budget['minutes']:
            self.reason = f'budget (minutes={self.budget["minutes"]})'
            return self.reason
        if not self.apply_loopmaster and self.iterations >= BASELINE_ITERATION_CAP:
            self.reason = f'hard_cap (iterations={BASELINE_ITERATION_CAP})'
            return self.reason
        return None

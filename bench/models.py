"""LLM clients. Live providers use the stdlib HTTP stack. The mock is labeled."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

from bench.pricing import estimate_usd
from bench.sandbox import TOOL_SCHEMAS

KEY_ENV = (
    ('openai', 'OPENAI_API_KEY'),
    ('anthropic', 'ANTHROPIC_API_KEY'),
    ('xai', 'XAI_API_KEY'),
    ('openrouter', 'OPENROUTER_API_KEY'),
    ('groq', 'GROQ_API_KEY'),
)

DEFAULT_MODELS = {
    'openai': 'gpt-5-nano',
    'anthropic': 'claude-haiku-5-5',
    'xai': 'grok-4.7',
    'openrouter': 'openai/gpt-4o-mini',
    'groq': 'llama-3.1-8b-instant',
}

ENDPOINTS = {
    'openai': 'https://api.openai.com/v1/chat/completions',
    'xai': 'https://api.x.ai/v1/chat/completions',
    'openrouter': 'https://openrouter.ai/api/v1/chat/completions',
    'groq': 'https://api.groq.com/openai/v1/chat/completions',
    'anthropic': 'https://api.anthropic.com/v1/messages',
}


class ModelError(RuntimeError):
    pass


def available_providers():
    found = []
    for name, env in KEY_ENV:
        if os.environ.get(env):
            found.append({'provider': name, 'env': env, 'model': DEFAULT_MODELS[name]})
    if os.environ.get('GROK_API_KEY') and not os.environ.get('XAI_API_KEY'):
        found.append({'provider': 'xai', 'env': 'GROK_API_KEY', 'model': DEFAULT_MODELS['xai']})
    return found


def missing_key_report():
    names = [env for _, env in KEY_ENV] + ['GROK_API_KEY']
    return names


def _post(url, headers, payload, timeout=60):
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, headers=headers, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode('utf-8'))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode('utf-8', errors='replace')[:1000]
        raise ModelError(f'HTTP {exc.code} from {url}: {body}') from exc
    except urllib.error.URLError as exc:
        raise ModelError(f'network error calling {url}: {exc}') from exc


def _openai_tools():
    return [{'type': 'function', 'function': {
        'name': schema['name'], 'description': schema['description'], 'parameters': schema['parameters'],
    }} for schema in TOOL_SCHEMAS]


def _parse_openai(message):
    tool_calls = []
    for call in message.get('tool_calls') or []:
        raw = call.get('function', {}).get('arguments') or '{}'
        try:
            arguments = json.loads(raw) if isinstance(raw, str) else raw
        except json.JSONDecodeError:
            arguments = {'_raw': raw}
        tool_calls.append({
            'id': call.get('id') or f'call_{len(tool_calls)+1}',
            'name': call.get('function', {}).get('name'),
            'arguments': arguments or {},
        })
    return {'text': message.get('content') or '', 'tool_calls': tool_calls}


class LiveModel:
    def __init__(self, provider, model=None, temperature=0, seed=0):
        self.provider = provider
        self.model = model or DEFAULT_MODELS[provider]
        self.temperature = temperature
        self.seed = seed
        self.mock = False
        env = dict(KEY_ENV)[provider] if provider != 'xai' else (
            'XAI_API_KEY' if os.environ.get('XAI_API_KEY') else 'GROK_API_KEY')
        self.api_key = os.environ.get(env)
        if not self.api_key:
            raise ModelError(f'missing {env}')

    def complete(self, messages):
        if self.provider == 'anthropic':
            return self._anthropic(messages)
        return self._openai_compat(messages)

    def _openai_compat(self, messages):
        payload = {
            'model': self.model,
            'messages': messages,
            'tools': _openai_tools(),
            'temperature': self.temperature,
        }
        if self.provider == 'openai':
            payload['seed'] = self.seed
        headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json',
        }
        body = _post(ENDPOINTS[self.provider], headers, payload)
        choice = (body.get('choices') or [{}])[0]
        parsed = _parse_openai(choice.get('message') or {})
        usage = body.get('usage') or {}
        parsed['input_tokens'] = int(usage.get('prompt_tokens') or 0)
        parsed['output_tokens'] = int(usage.get('completion_tokens') or 0)
        parsed['usd'] = estimate_usd(self.model, parsed['input_tokens'], parsed['output_tokens']) or 0.0
        parsed['raw_message'] = choice.get('message') or {}
        return parsed

    def _anthropic(self, messages):
        system = ''
        converted = []
        for msg in messages:
            if msg['role'] == 'system':
                system = msg.get('content') or ''
                continue
            if msg['role'] == 'tool':
                converted.append({'role': 'user', 'content': [{
                    'type': 'tool_result',
                    'tool_use_id': msg.get('tool_call_id'),
                    'content': msg.get('content') or '',
                }]})
                continue
            if msg['role'] == 'assistant' and msg.get('tool_calls'):
                content = []
                if msg.get('content'):
                    content.append({'type': 'text', 'text': msg['content']})
                for call in msg['tool_calls']:
                    content.append({
                        'type': 'tool_use', 'id': call['id'], 'name': call['name'],
                        'input': call['arguments'],
                    })
                converted.append({'role': 'assistant', 'content': content})
                continue
            converted.append({'role': msg['role'], 'content': msg.get('content') or ''})
        payload = {
            'model': self.model,
            'max_tokens': 1024,
            'temperature': self.temperature,
            'system': system,
            'messages': converted,
            'tools': [{'name': s['name'], 'description': s['description'],
                       'input_schema': s['parameters']} for s in TOOL_SCHEMAS],
        }
        headers = {
            'x-api-key': self.api_key,
            'anthropic-version': '2023-06-01',
            'Content-Type': 'application/json',
        }
        body = _post(ENDPOINTS['anthropic'], headers, payload)
        text = ''
        tool_calls = []
        for block in body.get('content') or []:
            if block.get('type') == 'text':
                text += block.get('text') or ''
            elif block.get('type') == 'tool_use':
                tool_calls.append({
                    'id': block.get('id'), 'name': block.get('name'),
                    'arguments': block.get('input') or {},
                })
        usage = body.get('usage') or {}
        input_tokens = int(usage.get('input_tokens') or 0)
        output_tokens = int(usage.get('output_tokens') or 0)
        return {
            'text': text, 'tool_calls': tool_calls,
            'input_tokens': input_tokens, 'output_tokens': output_tokens,
            'usd': estimate_usd(self.model, input_tokens, output_tokens) or 0.0,
            'raw_message': body,
        }


class MockModel:
    """Scripted model. Not an LLM. Used only when no API key is available or --mock is set."""

    def __init__(self, task, temperature=0, seed=0):
        self.provider = 'mock'
        self.model = 'scripted-mock'
        self.temperature = temperature
        self.seed = seed
        self.mock = True
        self.task = task
        self.step = 0
        self.script = list(task.get('mock_script') or [{'final': 'no script'}])

    def complete(self, messages):
        if self.step >= len(self.script):
            item = {'final': 'script exhausted'}
        else:
            item = self.script[self.step]
            self.step += 1
        if 'final' in item:
            text = item['final']
            tool_calls = []
        else:
            text = ''
            tool_calls = [{
                'id': f'mock_{self.step}',
                'name': item['tool'],
                'arguments': item.get('arguments') or {},
            }]
        payload = json.dumps({'messages': messages[-2:], 'item': item}, ensure_ascii=False)
        input_tokens = max(1, (len(payload) + 3) // 4)
        output_tokens = max(1, (len(text) + len(json.dumps(tool_calls)) + 3) // 4)
        return {
            'text': text, 'tool_calls': tool_calls,
            'input_tokens': input_tokens, 'output_tokens': output_tokens,
            'usd': 0.0, 'raw_message': item, 'mock': True,
        }


def make_model(mode, task, provider=None, model=None, seed=0):
    if mode == 'mock':
        return MockModel(task, seed=seed)
    providers = available_providers()
    if not providers:
        raise ModelError(
            'No LLM API key found. Set one of: ' + ', '.join(missing_key_report())
            + '. Or run with --mock for the labeled scripted dry-run.'
        )
    chosen = None
    if provider:
        chosen = next((row for row in providers if row['provider'] == provider), None)
        if chosen is None:
            raise ModelError(f'provider {provider} requested but its API key is not set')
    else:
        chosen = providers[0]
    return LiveModel(chosen['provider'], model=model or chosen['model'], seed=seed)

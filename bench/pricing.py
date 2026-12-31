"""Published list prices used for cost estimates. Checked 2026-12-31."""
from __future__ import annotations

# USD per 1 million tokens. Sources fetched 2026-12-31.
PRICES = {
    'gpt-5-nano': {
        'input': 0.05, 'output': 0.40,
        'source': 'https://developers.openai.com/api/docs/pricing',
        'checked': '2026-12-31',
    },
    'gpt-5-mini': {
        'input': 0.25, 'output': 2.00,
        'source': 'https://developers.openai.com/api/docs/pricing',
        'checked': '2026-12-31',
    },
    'gpt-4o-mini': {
        'input': 0.15, 'output': 0.60,
        'source': 'https://developers.openai.com/api/docs/pricing',
        'checked': '2026-12-31',
    },
    'gpt-4.1-mini': {
        'input': 0.40, 'output': 1.60,
        'source': 'https://developers.openai.com/api/docs/pricing',
        'checked': '2026-12-31',
    },
    'claude-haiku-5-5': {
        'input': 0.10, 'output': 0.50,
        'source': 'https://platform.claude.com/docs/en/about-claude/pricing',
        'checked': '2026-12-31',
        'note': 'Standard rate for prompts up to 100,000 tokens.',
    },
    'claude-haiku-4-5': {
        'input': 1.00, 'output': 5.00,
        'source': 'https://platform.claude.com/docs/en/about-claude/pricing',
        'checked': '2026-12-31',
    },
    'grok-4.7': {
        'input': 2.00, 'output': 6.00,
        'source': 'https://docs.x.ai/docs/models',
        'checked': '2026-12-31',
    },
    'scripted-mock': {
        'input': 0.0, 'output': 0.0,
        'source': 'mock model; no provider billing',
        'checked': '2026-12-31',
    },
}


def lookup(model):
    if model in PRICES:
        return PRICES[model]
    for key, row in PRICES.items():
        if model.startswith(key):
            return row
    return None


def estimate_usd(model, input_tokens, output_tokens):
    row = lookup(model)
    if row is None:
        return None
    return (input_tokens * row['input'] + output_tokens * row['output']) / 1_000_000

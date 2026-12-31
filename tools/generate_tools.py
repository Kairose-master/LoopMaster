"""Generate generic function schemas from the actual stdio MCP definitions."""
import argparse
import asyncio
import json
from pathlib import Path

from loopmaster import LoopMaster
from loopmaster.mcp_server import build_server


class DeclarationBackend:
    name = 'engram'


async def generate():
    advisor = LoopMaster('none')
    # Register all signatures without opening a real store or invoking a tool.
    advisor.backend = DeclarationBackend()
    server = build_server(advisor)
    return [{'name': t.name, 'description': t.description, 'parameters': t.inputSchema,
             'availability': 'engram' if t.name in ('loop_memory_search', 'loop_concept_propose') else 'all'}
            for t in await server.list_tools()]


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    path = Path(__file__).resolve().parents[1] / 'integrations' / 'prompts' / 'generic-tools.json'
    text = json.dumps(asyncio.run(generate()), ensure_ascii=False, indent=2) + '\n'
    if args.check:
        if path.read_text(encoding='utf-8') != text:
            raise SystemExit('Generic MCP tool schemas are out of date.')
    else:
        path.write_text(text, encoding='utf-8')

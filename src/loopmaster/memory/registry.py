"""Resolve configuration without constructing a backend or changing files."""
import json
import os
import sys
from importlib.metadata import entry_points
from pathlib import Path

from .base import MemoryBackend


def data_home() -> Path:
    if value := os.environ.get('LOOPMASTER_HOME'):
        return Path(value).expanduser()
    if sys.platform == 'darwin':
        return Path.home() / 'Library' / 'Application Support' / 'LoopMaster'
    if sys.platform == 'win32' and (value := os.environ.get('LOCALAPPDATA')):
        return Path(value) / 'LoopMaster'
    return Path(os.environ.get('XDG_DATA_HOME') or Path.home() / '.local' / 'share') / 'loopmaster'


def _configured_name():
    path = data_home() / 'config.json'
    try:
        value = json.loads(path.read_text(encoding='utf-8'))
    except FileNotFoundError:
        return 'none'
    if not isinstance(value, dict):
        raise ValueError('LoopMaster config.json must contain a JSON object')
    return value.get('memory', 'none')


def _selection(name):
    if name is None:
        name = os.environ.get('LOOPMASTER_MEMORY')
    if name is None:
        name = _configured_name()
    if not isinstance(name, str) or not name:
        raise ValueError('Memory backend must be a non-empty name')
    if name in ('none', 'engram'):
        return name, None
    matches = list(entry_points(group='loopmaster.memory', name=name))
    if len(matches) != 1:
        raise ValueError(f'{"Ambiguous" if matches else "Unknown"} memory backend: {name}')
    return name, matches[0]


def resolve_name(name: str | None) -> str:
    return _selection(name)[0]


def open_backend(name: str | None, scope: str) -> MemoryBackend:
    name, plugin = _selection(name)
    if plugin is not None:
        return plugin.load()(scope=scope)
    if name == 'engram':
        from .engram_sqlite import EngramBackend
        return EngramBackend(scope=scope, home=data_home())
    from .none import NoneBackend
    return NoneBackend(scope=scope)

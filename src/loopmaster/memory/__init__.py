"""LoopMaster memory interface and optional backend operations."""
from .base import MemoryBackend
from .registry import open_backend, resolve_name


def validate(path):
    from .rdf import validate as validate_rdf
    return validate_rdf(path)


__all__ = ['MemoryBackend', 'open_backend', 'resolve_name', 'validate']

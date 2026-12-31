# Pinned public Engram sources

Source: https://github.com/Kairose-master/engram-ontology/tree/21206791dd7e4b5d8041b9efb8ab0bb260cad5a1

`ontology/`, `shapes/`, `examples/`, `tools/` and the two license files here come from that commit. Ontology, SHACL, examples, and upstream documentation are CC BY 4.0; code is Apache-2.0. The vendored ontology and its runtime copy replace the literal creator metadata with a link to the pinned original, which preserves access to the upstream attribution. The runtime duplicates the RDF vocabulary and shapes for offline installed-package validation.

`src/loopmaster/_vendor/engram/` contains the same commit's public core `engram.py`, `bio_ext.py`, `concept_ext.py`, and `schema.sql`, with package-relative imports and no `sys.path` injection in `engram.py`. Upstream MCP and auth are not included. `src/loopmaster/memory/_export_engram.py` adapts the upstream SQLite-to-RDF exporter to read an existing scoped transaction, model approved feedback correctly, and supply concept membership for unchanged concepts across scheme versions.

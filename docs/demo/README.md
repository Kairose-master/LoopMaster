# Rebuild the terminal demos

From the repository root, with VHS, Python 3.10 or later, and LoopMaster importable from `src/`:

```sh
brew install vhs                      # macOS, if VHS is not installed
python3 docs/demo/stuck_loop.py        # print the measured simulation
vhs docs/demo/stuck-loop.tape          # before/after stuck-loop GIF
python -m pip install -e .             # in a virtual environment, for the classification demo
vhs docs/demo/loopmaster.tape
```

`stuck_loop.py` is a deterministic simulation. It makes no model or paid API calls. It runs the same wording-only `grep` loop twice: once with only a hard cap, and once with LoopMaster no-progress and budget rules. Simulated tokens are `ceil(character length / 4)` of each tool, argument, and observation. Those figures are not production spend.

`stuck-loop.tape` writes `docs/demo/stuck-loop.gif`. `loopmaster.tape` uses the real CLI with memory disabled and writes `docs/demo/loopmaster.gif`. Built with VHS 2.0.1; fonts and timing can vary with the terminal renderer.

# Rebuild the terminal demo

From the repository root, with VHS and the virtual environment containing LoopMaster:

```sh
brew install vhs                     # macOS, if VHS is not installed
python -m pip install -e .            # in the virtual environment
vhs docs/demo/loopmaster.tape
```

The tape uses the real CLI with memory disabled and runs no task. It shows `never_loop`, `plan_once`, and `loop` with stop rules. Output is `docs/demo/loopmaster.gif`. Built with VHS 2.0.1; fonts and timing can vary with the terminal renderer.

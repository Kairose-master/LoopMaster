# Releasing LoopMaster

This repository is prepared for a PyPI release. Nothing in the default branch publishes a package, creates a tag, or opens a GitHub release by itself. The owner performs the steps below.

PyPI name check on 2026-12-31: `https://pypi.org/pypi/loopmaster/json` returned HTTP 404, including the normalized forms `loop-master`, `loop_master`, and `loop.master`. The name looked available at that time. A pending trusted publisher does **not** reserve the name. Recheck immediately before registering.

If `loopmaster` is taken by then, stop and choose a new name before publishing. Do not rename in metadata without an explicit decision.

## One-time setup

1. Create or sign in to a PyPI account: https://pypi.org/account/register/
2. Open account publishing settings: https://pypi.org/manage/account/publishing/
3. Add a **pending** GitHub trusted publisher with these exact values:
   - PyPI project name: `loopmaster`
   - Owner: `Kairose-master`
   - Repository name: `LoopMaster`
   - Workflow name: `release.yml`
   - Environment name: `pypi`
4. In the GitHub repository, create the environment `pypi` (Settings → Environments). Require a reviewer before the publish job can run.
5. Confirm `pyproject.toml` still has `name = "loopmaster"` and the version you intend to ship.

The release workflow lives at `.github/workflows/release.yml`. It runs only when a GitHub release is **published**. Push, pull request, and tag creation alone do not upload to PyPI.

## Release a version

1. Update `version` in `pyproject.toml` and `src/loopmaster/__init__.py` to the version you intend to ship.
2. Run the same checks as CI, plus packaging:

```sh
python -m pip install '.[test,mcp,rdf]' build twine
python -m pytest -q
python tools/generate_prompts.py --check
python tools/generate_tools.py --check
python eval/run.py --check
python docs/demo/stuck_loop.py
python -m build
python -m twine check dist/*
```

3. Commit the version bump if needed, then tag and push the tag:

```sh
git tag v0.2.0
git push origin v0.2.0
```

4. On GitHub, draft a release for that tag and **publish** it. Publishing the release starts `release.yml`.
5. Approve the `pypi` environment deployment if GitHub asks.
6. Confirm https://pypi.org/project/loopmaster/ shows the new version.
7. Confirm `python -m pip install loopmaster` works in a clean virtual environment.

Do not upload with a personal API token unless trusted publishing is unavailable. Do not publish from a laptop as part of this launch prep.

## After the first publish

The pending publisher becomes a normal publisher for `loopmaster`. Later versions still require a published GitHub release. Keep the workflow filename `release.yml` unless you also update the trusted publisher on PyPI.

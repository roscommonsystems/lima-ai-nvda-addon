# Portable test gate

This suite covers portable logic without installing NVDA. It is **not** a Windows/NVDA
certification. Existing tests exercise real auth/vision/usage parsing with injected HTTP
openers, capture geometry, narration state and selected plugin/settings methods extracted
from the candidate source and supplied with NVDA/wx/registry boundary fakes.

## Clean checkout

Use Python 3.12 or 3.13 (the supported `>=3.12,<3.14` range):

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-test.txt
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m SCons dev=1
.venv/bin/python -B -m pytest tests/ -q --timeout=30 --disable-socket --allow-unix-socket
```

On Windows use `.venv\Scripts\python.exe` instead of `.venv/bin/python`.
Build before running: all four package tests inspect a real `.nvda-addon`; none is skipped
or replaced with a synthetic ZIP. Do not install or publish this CI dev artifact.
The existing root README's Test command assumes the Build step has already completed;
`requirements-test.txt` supplies its missing pytest dependency. The root README and
`tests/test_auth.py` are intentionally untouched because PR #36 owns those files.

Run local code only in an approved disposable environment without production credentials.
`--disable-socket` is defence in depth, not a collection/build sandbox.

## Exact hosted-runner command

```sh
python -m venv "$RUNNER_TEMP/test-venv"
"$RUNNER_TEMP/test-venv/bin/python" -m pip install -r requirements-test.txt
bash tests/run_offline.sh
```

The GitHub-hosted Ubuntu gate covers both supported Python minor versions. Each job runs
seeds **1, 42, 12345 sequentially**, with global order shuffling in separate pytest processes.
Every seed gets a fresh HOME/TMPDIR/XDG tree and an explicit environment allowlist with no
cloud/GitHub/API credentials. No application environment keys are required: all tested HTTP
paths inject an opener, and shared configuration denies unsubstituted urllib calls before
collection. Tests use controlled clocks where needed and a manual timer boundary instead of
long-lived real daemon timers; lifecycle tests still execute the real worker methods.

Before build or collection, `offline_runner.py` requires non-root execution, a distinct
kernel network namespace with no routes, zero effective capabilities and no-new-privileges.
Missing isolation fails the job; there is no unsafe fallback. The Python socket guard also
runs before collection. Dependency installation is the sole online phase, on the disposable
runner without service secrets. Checkout credentials are not persisted. No repository
workflow publishes, deploys or uses a release token.

Each seed retains JUnit XML, its full log and JSON with exact checkout SHA, Python version,
seed, isolation facts and pytest exit code. Failures halt that job's sequence and upload the
available evidence; three seeds are stability checks, **not retries**. The workflow checks
out the exact PR head, not GitHub's synthetic merge revision. Candidate module paths are
checked so an installed copy cannot stand in for the checkout. Repeated seeds are not
additional distinct coverage. See the PR for actual counts/run links and the source-only
unmodified baseline; historical October counts are not current execution evidence.

## Native Windows/NVDA validation still required

AJ must independently run the final SHA from a clean checkout and record command/outcome.
On Windows with a supported NVDA version, validate separately:

- Install the built add-on and exercise actual plugin load/unload, gesture registration,
  NVDA GUI-thread dispatch, speech language/priority and braille output.
- Real wx capture and PNG encoding across monitors, scaling and off-screen controls.
- Real COM/UI Automation enumeration and single/double/right mouse clicks.
- Settings and results-dialog focus, keyboard navigation, reading, copying and teardown.
- Real registry device identity and browser OAuth loopback/cancellation. Any real service
  round trip requires a separately approved non-production account/data/cost boundary.

The stubs/AST methods cannot validate NVDA's embedded Python, actual focus/speech timing,
Windows APIs or real authentication. No native acceptance, human sign-off, merge or
whole-stack completion is claimed by a green portable gate. Callum reviews/merges.

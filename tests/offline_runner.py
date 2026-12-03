"""CI-only entry point: verify isolation before executing any repository build or test code."""

import json
import os
from pathlib import Path
import subprocess
import sys


def preflight():
	assert os.geteuid() != 0, "tests must not run as root"
	namespace = os.readlink("/proc/self/ns/net")
	assert namespace != os.environ["OUTER_NET_NS"], "network namespace was not isolated"
	routes = Path("/proc/self/net/route").read_text().splitlines()[1:]
	assert not any(row.strip() for row in routes), "isolated process has network routes"
	status = dict(line.split(":", 1) for line in Path("/proc/self/status").read_text().splitlines() if ":" in line)
	assert int(status["CapEff"].strip(), 16) == 0, "effective capabilities remain"
	assert status["NoNewPrivs"].strip() == "1", "no-new-privileges is not set"
	allowed = {
		"PATH", "HOME", "TMPDIR", "XDG_CACHE_HOME", "XDG_DATA_HOME", "XDG_CONFIG_HOME",
		"LANG", "TZ", "USERNAME", "USERDOMAIN", "PYTHONDONTWRITEBYTECODE", "PYTHONHASHSEED",
		"PYTEST_DISABLE_PLUGIN_AUTOLOAD", "EXPECTED_SHA", "OUTER_NET_NS", "LC_CTYPE",
	}
	assert not set(os.environ) - allowed, f"unexpected environment keys: {sorted(set(os.environ) - allowed)}"
	assert not (Path.home() / ".config/gcloud").exists(), "ambient cloud configuration"
	return {"network_namespace": namespace, "uid": os.geteuid(), "cap_eff": 0, "no_new_privs": True}


def main():
	isolation = preflight()
	seed, report_dir = sys.argv[1:]
	reports = Path(report_dir)
	repo = Path(__file__).resolve().parents[1]
	sha = subprocess.check_output(["/usr/bin/git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
	assert sha == os.environ["EXPECTED_SHA"], "checkout differs from published head"
	metadata = {"sha": sha, "seed": int(seed), "python": sys.version, "isolation": isolation}
	(reports / f"seed-{seed}.json").write_text(json.dumps(metadata, indent=2))
	print(json.dumps(metadata), flush=True)
	os.chdir(repo)
	# Build an actual dev package, without publishing or installing it into NVDA.
	subprocess.run([sys.executable, "-B", "-m", "SCons", "dev=1"], check=True, timeout=120)
	# Kernel isolation also covers imports, build hooks and subprocess/native network calls.
	# Deny Python sockets before pytest imports/collection as an additional guard.
	import pytest_socket
	pytest_socket.disable_socket(allow_unix_socket=True)
	import pytest
	result = pytest.main([
		"-p", "pytest_socket", "-p", "random_order.plugin", "-p", "pytest_timeout",
		"tests/", "-q", "--strict-markers", "--timeout=30", "--disable-socket", "--allow-unix-socket",
		"--random-order-bucket=global", f"--random-order-seed={seed}",
		f"--junitxml={reports / f'seed-{seed}.xml'}",
	])
	metadata["pytest_exit_code"] = int(result)
	(reports / f"seed-{seed}.json").write_text(json.dumps(metadata, indent=2))
	return int(result)


if __name__ == "__main__":
	raise SystemExit(main())

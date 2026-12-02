"""Run pip-audit and gate findings against the documented ChromaDB baseline."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


# See docs/dependency-security.md for the scope and removal criteria.
CHROMADB_BASELINE = {
    "PYSEC-2026-311",
    "PYSEC-2026-3813",
    "PYSEC-2026-3814",
    "PYSEC-2026-3815",
}


def gate_report(report, returncode):
    if returncode not in (0, 1):
        raise ValueError(f"pip-audit failed with exit code {returncode}")

    dependencies = report["dependencies"]
    if not isinstance(dependencies, list) or not dependencies:
        raise ValueError("pip-audit reported no dependency inventory")

    findings = 0
    blocked = 0
    for dependency in dependencies:
        name = dependency["name"]
        if "skip_reason" in dependency:
            raise ValueError(f"pip-audit skipped {name}: {dependency['skip_reason']}")
        version = dependency["version"]
        vulnerabilities = dependency["vulns"]
        if not isinstance(vulnerabilities, list):
            raise ValueError(f"invalid vulnerability list for {name}")
        for vulnerability in vulnerabilities:
            advisory = vulnerability["id"]
            aliases = vulnerability["aliases"]
            if not isinstance(aliases, list):
                raise ValueError(f"invalid aliases for {advisory}")
            known_ids = CHROMADB_BASELINE.intersection([advisory, *aliases])
            accepted = name.lower() == "chromadb" and version == "1.5.9" and len(known_ids) == 1
            status = "KNOWN" if accepted else "BLOCKING"
            identifiers = ", ".join(sorted(set([advisory, *aliases])))
            print(f"{status}: {name} {version}: {identifiers}")
            findings += 1
            blocked += not accepted

    if returncode != int(findings > 0):
        raise ValueError("pip-audit exit status disagrees with its report")

    print(f"pip-audit: {findings} findings, {blocked} blocking")
    return int(blocked > 0)


def main(site_packages):
    try:
        with TemporaryDirectory() as directory:
            report_path = Path(directory) / "audit.json"
            result = subprocess.run(
                [
                    sys.executable, "-m", "pip_audit", "--strict",
                    "--path", site_packages, "--format", "json",
                    "--output", str(report_path),
                ],
                check=False,
            )
            if result.returncode not in (0, 1):
                raise ValueError(f"pip-audit failed with exit code {result.returncode}")
            return gate_report(json.loads(report_path.read_text(encoding="utf-8")), result.returncode)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"pip-audit gate failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: check-pip-audit.py SITE_PACKAGES")
    sys.exit(main(sys.argv[1]))

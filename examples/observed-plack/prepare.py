"""Prepare an isolated Perl workload and inspect real local preflight evidence.

No telemetry/SBOM gateway, CAMEL execution, tenant policy or live remediation is
created here. Each execution gets a fresh local dependency tree and output path.
"""

import argparse
import gzip
import hashlib
import json
import os
import re
import shutil
import subprocess
import tarfile
import time
from pathlib import Path

PROJECT = Path(__file__).resolve().parent
MODULE_FIELDS = {
    "Plack/Middleware/Session.pm": ("software", "loaded_module"),
    "Plack/Session/State.pm": ("software", "state_module"),
    "Crypt/SysRandom.pm": ("entropy", "loaded_module"),
}
TECHNICAL_CAPABILITIES = [
    "sid_generator_override_supported",
    "system_entropy_available",
    "secure_generator_implementation_verified",
    "configuration_activation_verified",
]


def sha256(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_json(path, payload):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(payload, stream, indent=2)
        stream.write("\n")


def install(output, lock, perl, *, archive_cache=None, offline=False, install_base=None):
    install_base = output / "local" if install_base is None else install_base.resolve()
    mirror = output / "mirror"
    for archive in [lock["bootstrap"], *lock["distributions"]]:
        relative = Path(archive["path"])
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("Invalid locked archive path")
        target = mirror / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        cached = archive_cache / relative if archive_cache is not None else None
        if cached is not None and cached.is_file():
            shutil.copyfile(cached, target)
        elif offline:
            raise ValueError(f"Missing offline archive: {relative}")
        else:
            subprocess.run(
                [
                    "curl",
                    "--fail",
                    "--location",
                    "--silent",
                    "--show-error",
                    "--max-time",
                    "120",
                    lock["mirror"] + relative.as_posix(),
                    "--output",
                    str(target),
                ],
                check=True,
                timeout=130,
            )
        if sha256(target) != archive["sha256"]:
            raise ValueError(f"Archive digest mismatch: {relative}")
    entries = lock["index_entries"]
    index = "\n".join(
        [
            "File: 02packages.details.txt",
            "Description: frozen observed-plack subset",
            f"Line-Count: {len(entries)}",
            "",
            *entries,
            "",
        ]
    )
    (mirror / "modules").mkdir()
    (mirror / "modules/02packages.details.txt.gz").write_bytes(
        gzip.compress(index.encode(), mtime=0)
    )
    # Read one known member; do not extract an archive into the filesystem.
    with tarfile.open(mirror / lock["bootstrap"]["path"]) as archive:
        (output / "cpanm").write_bytes(archive.extractfile("App-cpanminus-1.7048/bin/cpanm").read())
    env = os.environ.copy()
    for name in (
        "PERL5LIB",
        "PERL5OPT",
        "PERL_LOCAL_LIB_ROOT",
        "PERL_MM_OPT",
        "PERL_MB_OPT",
        "PERL_CPANM_OPT",
        "PERL_CPANM_HOME",
    ):
        env.pop(name, None)
    env["PERL_CPANM_HOME"] = str(output / "cpanm-home")
    env["PERL_CPANM_OPT"] = ""
    command = [
        perl,
        str(output / "cpanm"),
        "--local-lib-contained",
        str(install_base),
        "--notest",
        "--no-man-pages",
        "--mirror",
        mirror.as_uri(),
        "--mirror-only",
        *[str(mirror / target) for target in lock["targets"]],
    ]
    run_logged(command, output / "install.log", env, timeout=900)
    env["PERL5LIB"] = os.pathsep.join(
        [str(install_base / "lib/perl5"), str(output / "application/lib")]
    )
    return env, command


def run_logged(command, logfile, env, *, timeout=30):
    with logfile.open("x") as stream:
        subprocess.run(
            command, stdout=stream, stderr=subprocess.STDOUT, env=env, check=True, timeout=timeout
        )


def inspect_report(report, output, lock, start, end, expected_mode, *, expected_version="0.34"):
    """Reject stale, mismatched, modified or inactive local evidence."""
    if report["contract"] != "observed-plack-workload-v1" or report["mode"] != expected_mode:
        raise ValueError("Wrong report contract/mode")
    first, last = report["started_time_unix_nano"], report["finished_time_unix_nano"]
    if not start <= first < last <= end:
        raise ValueError("Observation outside the current process window")
    if not re.fullmatch(r"plack-[0-9a-f]{32}", report["service_instance_id"]):
        raise ValueError("Invalid application instance")
    software = report["software"]
    if (report["service_name"], software["package"], software["version"]) != (
        "observed-plack-session",
        "Plack::Middleware::Session",
        expected_version,
    ):
        raise ValueError("Wrong observed application/version")
    loaded = {row["module"]: row for row in report["loaded_modules"]}
    if len(loaded) != len(report["loaded_modules"]):
        raise ValueError("Duplicate loaded module")
    for identity in loaded.values():
        path = Path(identity["path"])
        if sha256(path) != identity["sha256"] or path.stat().st_size != identity["size_bytes"]:
            raise ValueError("Loaded module inventory differs from files on disk")
    for module, fields in MODULE_FIELDS.items():
        identity = report[fields[0]][fields[1]]
        path = Path(identity["path"]).resolve()
        if not path.is_relative_to(output / "local"):
            raise ValueError("Critical dependency was loaded outside the isolated installation")
        if (
            sha256(path) != lock["verified_module_sources"][module]
            or identity["sha256"] != sha256(path)
            or loaded[module]["sha256"] != identity["sha256"]
            or Path(loaded[module]["path"]).resolve() != path
        ):
            raise ValueError("Loaded module differs from the locked source archive")
    for field, path in [
        ("application_module", output / "application/lib/ObservedPlack.pm"),
        ("observer_script", output / "application/observe.pl"),
    ]:
        identity = report["configuration"][field]
        if Path(identity["path"]).resolve() != path or identity["sha256"] != sha256(path):
            raise ValueError("Observed application differs from its captured source")
    if (
        report["configuration"]["activation"] != "fresh-process-start"
        or report["configuration"]["mode"] != expected_mode
    ):
        raise ValueError("Unexpected activation procedure")
    entropy = report["entropy"]
    if (
        entropy["module_version"] != "0.007"
        or entropy["xs_loaded"] is not False
        or entropy["win32_loaded"] is not False
        or entropy["probe_bytes"] != 20
        or entropy["device"] != "/dev/urandom"
        or entropy["device_probe_bytes"] != 20
        or entropy["device_is_character"] is not True
        or "Crypt/SysRandom/XS.pm" in loaded
        or "Win32/API.pm" in loaded
    ):
        raise ValueError("System entropy/backend evidence is incomplete")
    requests = report["requests"]
    if [(r["session"], r["visit"], r["status"]) for r in requests] != [
        (session, visit, 200) for session in range(1, 4) for visit in (1, 2)
    ]:
        raise ValueError("Expected three new sessions and their cookie round trips")
    for request in requests:
        if not first <= request["observed_time_unix_nano"] <= last:
            raise ValueError("Request outside the application execution")
        if not re.fullmatch(r"[0-9a-f]{64}", request["sid_sha256"]):
            raise ValueError("Invalid session hash")
    created = [r["sid_sha256"] for r in requests[::2]]
    if len(set(created)) != 3 or created != [r["sid_sha256"] for r in requests[1::2]]:
        raise ValueError("Session creation/continuity mismatch")
    if report["generator_calls"] != (created if expected_mode == "workaround" else []):
        raise ValueError("Configured callback did not generate the session cookies")


def prepare(output, *, perl="perl", archive_cache=None, offline=False):
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(PROJECT / "cpan-lock.json", output / "cpan-lock.json")
    shutil.copyfile(PROJECT / "prepare.py", output / "prepare.py")
    (output / "application").mkdir()
    for name in ("lib", "t"):
        shutil.copytree(PROJECT / name, output / "application" / name)
    shutil.copyfile(PROJECT / "observe.pl", output / "application/observe.pl")
    lock = json.loads((output / "cpan-lock.json").read_text())
    perl = str(Path(shutil.which(perl) or perl).resolve(strict=True))
    env, install_command = install(output, lock, perl, archive_cache=archive_cache, offline=offline)
    test_command = [perl, str(output / "application/t/generator.t")]
    run_logged(test_command, output / "generator-tests.tap", env)
    reports, executions = {}, {}
    for mode in ("baseline", "workaround"):
        command = [perl, str(output / "application/observe.pl"), mode, str(output / f"{mode}.json")]
        start = time.time_ns()
        run_logged(command, output / f"{mode}.log", env)
        end = time.time_ns()
        report = json.loads((output / f"{mode}.json").read_text())
        inspect_report(report, output, lock, start, end, mode)
        reports[mode] = report
        executions[mode] = {"command": command, "start": start, "end": end}
    if reports["baseline"]["service_instance_id"] == reports["workaround"]["service_instance_id"]:
        raise ValueError("Configuration runs must use separate fresh instances")
    if reports["baseline"]["software"] != reports["workaround"]["software"]:
        raise ValueError("Workaround must retain the exact same installed component")
    installed = {
        p.relative_to(output / "local").as_posix(): sha256(p)
        for p in sorted((output / "local").rglob("*"))
        if p.is_file()
    }
    write_json(
        output / "installation-inventory.json",
        {
            "kind": "local-cpan-installation-inventory-v1",
            "origin": "locked CPAN archives, successful local installation, filesystem hashes",
            "locked_distributions": lock["distributions"],
            "installed_files": installed,
            "limitations": ["Not a CycloneDX SBOM or an inventory of the whole host."],
        },
    )
    write_json(
        output / "capabilities.json",
        {
            "scope": "local preflight of this captured workload and fresh-process activation only",
            "verified_preflight_capabilities": TECHNICAL_CAPABILITIES,
            "configuration_change_permitted": {
                "status": "unknown",
                "basis": "Tenant/operator policy required; not a runtime fact",
            },
            "evidence": {
                "sid_generator_override_supported": [
                    "workaround.json#/generator_calls",
                    "workaround.json#/requests",
                ],
                "system_entropy_available": ["baseline.json#/entropy", "workaround.json#/entropy"],
                "secure_generator_implementation_verified": [
                    "cpan-lock.json",
                    "generator-tests.tap",
                    "application/lib/ObservedPlack.pm",
                ],
                "configuration_activation_verified": [
                    "baseline.json#/configuration",
                    "workaround.json#/configuration",
                ],
            },
            "entropy_backend_basis": (
                "Crypt::SysRandom 0.007 verified source selects /dev/urandom when XS and Win32 "
                "backends are absent. Source-branch inference and successful entropy reads; "
                "the anonymous callback name alone does not identify a backend."
            ),
            "limitations": [
                "Baseline still uses the original vulnerable default generator.",
                "Workaround is active only in a separate throwaway demonstration process.",
                "Fresh process required; hot reload and restart authorization are unverified.",
                "Implementation review and fault tests are not cryptographic certification.",
            ],
        },
    )
    write_json(
        output / "source_manifest.json",
        {
            "status": "local-preflight-validated",
            "executions": executions,
            "install_command": install_command,
            "test_command": test_command,
            "upstream_tests_executed": False,
            "perl": reports["baseline"]["perl"],
            "perl_executable_sha256": sha256(perl),
            "observed_package": reports["baseline"]["software"]["package"],
            "observed_version": reports["baseline"]["software"]["version"],
            "files": {
                name: sha256(output / name)
                for name in [
                    "prepare.py",
                    "cpan-lock.json",
                    "application/observe.pl",
                    "application/lib/ObservedPlack.pm",
                    "application/t/generator.t",
                    "baseline.json",
                    "workaround.json",
                    "generator-tests.tap",
                    "installation-inventory.json",
                    "capabilities.json",
                    "install.log",
                ]
            },
            "limitations": [
                "HTTP objects pass through Plack::Test::MockHTTP in process; no listener.",
                "Native application JSON observations, not OpenTelemetry SDK exports.",
                "Frozen local CPAN mirror; upstream package tests were skipped.",
                "No tenant authorization, gateways, CAMEL, ledger writes or live mitigation.",
                "Hashes and timestamps are local harness checks, not remote attestation.",
            ],
        },
    )
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--perl", default="perl")
    parser.add_argument("--archive-cache", type=Path)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    print(
        prepare(args.output, perl=args.perl, archive_cache=args.archive_cache, offline=args.offline)
    )

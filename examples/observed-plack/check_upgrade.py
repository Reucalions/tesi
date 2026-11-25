"""Perform one real 0.34 -> 0.36 CPAN upgrade in a fresh local installation.

Snapshots retain before/after installed files because the actual upgrade uses
the same prefix. The original observed workload and live services are untouched.
"""

import argparse
import importlib.util
import json
import os
import re
import shutil
import time
from pathlib import Path

PROJECT = Path(__file__).resolve().parent
CAPABILITIES = ("package_upgrade", "upgrade_compatibility_verified")


def helpers():
    spec = importlib.util.spec_from_file_location("plack_prepare", PROJECT / "prepare.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def prepare(output, reference_workload, archive_cache, *, perl="perl"):
    helper = helpers()
    old = json.loads((PROJECT / "cpan-lock.json").read_text())
    new = json.loads((PROJECT / "cpan-upgrade-lock.json").read_text())
    old_dist = {Path(d["path"]).name: d["sha256"] for d in old["distributions"]}
    new_dist = {Path(d["path"]).name: d["sha256"] for d in new["distributions"]}
    removed, added = set(old_dist) - set(new_dist), set(new_dist) - set(old_dist)
    if (
        removed != {"Plack-Middleware-Session-0.34.tar.gz"}
        or added != {"Plack-Middleware-Session-0.36.tar.gz"}
        or any(old_dist[n] != new_dist[n] for n in old_dist.keys() & new_dist.keys())
    ):
        raise ValueError("Only the session distribution may change in the upgrade lock")
    reference_workload = reference_workload.resolve()
    reference = json.loads((reference_workload / "source_manifest.json").read_text())
    for name, expected in reference["files"].items():
        path = (reference_workload / name).resolve()
        if not path.is_relative_to(reference_workload) or helper.sha256(path) != expected:
            raise ValueError("Reference workload source digest/path differs")
    # Compatibility is scoped to the exact application module previously observed.
    if (
        helper.sha256(PROJECT / "lib/ObservedPlack.pm")
        != reference["files"]["application/lib/ObservedPlack.pm"]
    ):
        raise ValueError("Application differs from the reference observed workload")
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    environment = output / "environment"
    environment.mkdir()
    shutil.copytree(PROJECT / "lib", environment / "application/lib")
    shutil.copytree(PROJECT / "t", environment / "application/t")
    shutil.copyfile(PROJECT / "observe.pl", environment / "application/observe.pl")
    sources = output / "sources"
    sources.mkdir()
    for name in ("prepare.py", "check_upgrade.py", "cpan-lock.json", "cpan-upgrade-lock.json"):
        shutil.copyfile(PROJECT / name, sources / name)
    perl = str(Path(shutil.which(perl) or perl).resolve(strict=True))
    executions, phase_reports, inventories = {}, {}, {}
    install_commands = {}
    for phase, version, lock in [("before", "0.34", old), ("after", "0.36", new)]:
        target = output / phase
        target.mkdir()
        installer = target / "installer"
        installer.mkdir()
        env, command = helper.install(
            installer,
            lock,
            perl,
            archive_cache=archive_cache,
            offline=True,
            install_base=environment / "local",
        )
        env["PERL5LIB"] = os.pathsep.join(
            [str(environment / "local/lib/perl5"), str(environment / "application/lib")]
        )
        install_commands[phase] = command
        if phase == "before":
            helper.run_logged(
                [perl, str(environment / "application/t/generator.t")],
                target / "generator-tests.tap",
                env,
            )
        else:
            helper.run_logged(
                [perl, str(environment / "application/t/upgrade.t")],
                target / "upgrade-tests.tap",
                env,
            )
        phase_reports[phase] = {}
        executions[phase] = {}
        for mode in ("baseline", "workaround"):
            report_file = target / f"{mode}.json"
            command = [perl, str(environment / "application/observe.pl"), mode, str(report_file)]
            start = time.time_ns()
            helper.run_logged(command, target / f"{mode}.log", env)
            end = time.time_ns()
            report = json.loads(report_file.read_text())
            helper.inspect_report(
                report, environment, lock, start, end, mode, expected_version=version
            )
            phase_reports[phase][mode] = report
            executions[phase][mode] = {
                "command": command,
                "start": start,
                "end": end,
                "inspection_passed_before_next_mutation": True,
            }
        if phase_reports[phase]["baseline"]["perl"] != reference["perl"]:
            raise ValueError("Upgrade runtime differs from the reference workload runtime")
        snapshot = target / "installed-snapshot"
        shutil.copytree(environment / "local", snapshot)
        inventories[phase] = {
            p.relative_to(snapshot).as_posix(): helper.sha256(p)
            for p in sorted(snapshot.rglob("*"))
            if p.is_file()
        }
        helper.write_json(target / "inventory.json", inventories[phase])
    before, after = phase_reports["before"]["baseline"], phase_reports["after"]["baseline"]
    if (
        before["configuration"]["application_module"]["sha256"]
        != after["configuration"]["application_module"]["sha256"]
        or before["perl"] != after["perl"]
        or before["software"]["plack_version"] != after["software"]["plack_version"]
    ):
        raise ValueError("Upgrade comparison changed the application or interpreter")
    changed_files = sorted(
        n
        for n in inventories["before"].keys() | inventories["after"].keys()
        if inventories["before"].get(n) != inventories["after"].get(n)
    )
    tap = (output / "after/upgrade-tests.tap").read_text()
    if (
        re.search(r"^not ok", tap, re.M)
        or not re.search(r"^1\.\.8$", tap, re.M)
        or len(re.findall(r"^ok \d+", tap, re.M)) != 8
    ):
        raise ValueError("Expected the eight native-default compatibility checks")
    helper.write_json(
        output / "upgrade-evidence.json",
        {
            "contract": "plack-local-upgrade-evidence-v1",
            "status": "verified-local-preflight",
            "source_version": "0.34",
            "target_version": "0.36",
            "reference_manifest_sha256": helper.sha256(reference_workload / "source_manifest.json"),
            "reference_observation_sha256": helper.sha256(reference_workload / "baseline.json"),
            "application_module_sha256": before["configuration"]["application_module"]["sha256"],
            "scope": "same captured application; isolated CPAN local-lib prefix",
            "perl": after["perl"],
            "capabilities": list(CAPABILITIES),
            "same_install_prefix": True,
            "installation_prefix": str(environment / "local"),
            "source_archive_sha256": old_dist["Plack-Middleware-Session-0.34.tar.gz"],
            "target_archive_sha256": new_dist["Plack-Middleware-Session-0.36.tar.gz"],
            "unchanged_other_distributions": len(old_dist.keys() & new_dist.keys()),
            "changed_installed_files": changed_files,
            "install_commands": install_commands,
            "executions": executions,
            "session_requests": 24,
            "tests": {"source_generator_fault_checks": 19, "fixed_default_checks": 8},
            "default_system_entropy_used": True,
            "activation": "fresh-process-start",
            "session_continuity_across_restart": "not-verified; demonstration store is volatile",
            "upstream_tests_executed": False,
            "live_services_reconfigured": False,
            "fabric_access": "none",
            "limitations": [
                "Local preflight does not grant tenant permission or attest remote hosts.",
                "Reports retain runtime paths; snapshots preserve bytes before replacement.",
                "MockHTTP sessions only; no external listener, hot reload or downtime claim.",
                "No DBI/persistent-store migration or whole-application security certification.",
            ],
            "files": {
                p.relative_to(output).as_posix(): helper.sha256(p)
                for folder in (
                    output / "before",
                    output / "after",
                    sources,
                    environment / "application",
                )
                for p in sorted(folder.rglob("*"))
                if p.is_file() and "cpanm-home" not in p.parts and "mirror" not in p.parts
            },
        },
    )
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--reference-workload", type=Path, required=True)
    parser.add_argument("--archive-cache", type=Path, required=True)
    parser.add_argument("--perl", default="perl")
    print(prepare(**vars(parser.parse_args())))

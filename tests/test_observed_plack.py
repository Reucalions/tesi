"""Offline integrity tests; the real Perl execution is a separate example run."""

import importlib.util
from pathlib import Path

import pytest


@pytest.fixture
def prepare_module():
    path = Path(__file__).resolve().parents[1] / "examples/observed-plack/prepare.py"
    spec = importlib.util.spec_from_file_location("observed_plack_prepare", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def captured(tmp_path, prepare_module):
    def identity(path, content):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return {
            "path": str(path),
            "sha256": prepare_module.sha256(path),
            "size_bytes": len(content),
        }

    report = {
        "contract": "observed-plack-workload-v1",
        "mode": "workaround",
        "service_name": "observed-plack-session",
        "service_instance_id": "plack-" + "a" * 32,
        "started_time_unix_nano": 10,
        "finished_time_unix_nano": 90,
        "software": {"package": "Plack::Middleware::Session", "version": "0.34"},
        "configuration": {"mode": "workaround", "activation": "fresh-process-start"},
        "entropy": {
            "module_version": "0.007",
            "xs_loaded": False,
            "win32_loaded": False,
            "probe_bytes": 20,
            "device": "/dev/urandom",
            "device_probe_bytes": 20,
            "device_is_character": True,
        },
        "loaded_modules": [],
        "requests": [],
        "generator_calls": [],
    }
    lock = {"verified_module_sources": {}}
    for module, fields in prepare_module.MODULE_FIELDS.items():
        observed = identity(tmp_path / "local/lib/perl5" / module, module.encode())
        report[fields[0]][fields[1]] = observed
        report["loaded_modules"].append({"module": module, **observed})
        lock["verified_module_sources"][module] = observed["sha256"]
    for field, name in [
        ("application_module", "lib/ObservedPlack.pm"),
        ("observer_script", "observe.pl"),
    ]:
        report["configuration"][field] = identity(tmp_path / "application" / name, b"test code")
    for session in range(1, 4):
        sid_hash = str(session) * 64
        report["generator_calls"].append(sid_hash)
        for visit in (1, 2):
            report["requests"].append(
                {
                    "session": session,
                    "visit": visit,
                    "status": 200,
                    "sid_sha256": sid_hash,
                    "observed_time_unix_nano": 50,
                }
            )
    return report, tmp_path, lock, 0, 100, "workaround"


def test_current_coherent_capture_is_accepted(prepare_module, captured):
    prepare_module.inspect_report(*captured)


def test_fixed_version_requires_an_explicit_expected_version(prepare_module, captured):
    captured[0]["software"]["version"] = "0.36"
    with pytest.raises(ValueError, match="version"):
        prepare_module.inspect_report(*captured)
    prepare_module.inspect_report(*captured, expected_version="0.36")


@pytest.mark.parametrize(
    "fault",
    [
        "old",
        "version",
        "callback",
        "cookie",
        "request_time",
        "source",
        "duplicate",
        "global_dependency",
        "config_mode",
        "no_entropy",
        "other_backend",
        "app_source",
    ],
)
def test_incoherent_or_unverified_capture_is_rejected(prepare_module, captured, fault):
    report, output, *_ = captured
    if fault == "old":
        report["started_time_unix_nano"] = -10
    elif fault == "version":
        report["software"]["version"] = "0.35"
    elif fault == "callback":
        report["generator_calls"] = []
    elif fault == "cookie":
        report["requests"][1]["sid_sha256"] = "f" * 64
    elif fault == "request_time":
        report["requests"][0]["observed_time_unix_nano"] = 101
    elif fault == "source":
        Path(report["software"]["loaded_module"]["path"]).write_bytes(b"different source")
    elif fault == "duplicate":
        report["loaded_modules"].append(report["loaded_modules"][0])
    elif fault == "global_dependency":
        original = Path(report["software"]["loaded_module"]["path"])
        other = output / "global-module.pm"
        other.write_bytes(original.read_bytes())
        report["software"]["loaded_module"]["path"] = str(other)
        report["loaded_modules"][0]["path"] = str(other)
    elif fault == "config_mode":
        report["configuration"]["mode"] = "baseline"
    elif fault == "no_entropy":
        report["entropy"]["device_probe_bytes"] = 0
    elif fault == "other_backend":
        report["entropy"]["xs_loaded"] = True
    elif fault == "app_source":
        Path(report["configuration"]["application_module"]["path"]).write_bytes(b"new code")
    with pytest.raises(ValueError):
        prepare_module.inspect_report(*captured)


def test_bad_archive_is_rejected_before_build_or_network(prepare_module, tmp_path, monkeypatch):
    relative = Path("authors/id/T/TE/TEST/package.tar.gz")
    cached = tmp_path / "cache" / relative
    cached.parent.mkdir(parents=True)
    cached.write_bytes(b"corrupt archive")
    lock = {"bootstrap": {"path": str(relative), "sha256": "a" * 64}, "distributions": []}

    def forbidden(*args, **kwargs):
        pytest.fail("Corrupt offline archive must not reach an installer or network command")

    monkeypatch.setattr(prepare_module.subprocess, "run", forbidden)
    with pytest.raises(ValueError, match="digest mismatch"):
        prepare_module.install(
            tmp_path / "out", lock, "perl", archive_cache=tmp_path / "cache", offline=True
        )


def test_existing_evidence_directory_is_preserved(prepare_module, tmp_path):
    evidence = tmp_path / "source_manifest.json"
    evidence.write_text("existing evidence")
    with pytest.raises(FileExistsError):
        prepare_module.prepare(tmp_path)
    assert evidence.read_text() == "existing evidence"

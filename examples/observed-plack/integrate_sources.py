"""Fresh Perl observations -> external OTel SDK observer + scoped CycloneDX SBOM.

The Perl process is not instrumented with a Perl SDK. This observer emits SDK logs
from its verified native report, after the requests complete. No HTTP listener,
tenant permissions, CTI result, remediation or Fabric transaction is created here.
"""

import argparse
import hashlib
import importlib.util
import json
import re
import shutil
import tarfile
import time
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from uuid import uuid4

from jsonschema import Draft7Validator

PROJECT = Path(__file__).resolve().parent
SCHEMA_SHA256 = "3e92dddbc30cf7f6a02b80f0942b1a4cfd4fb1c26f1dfc4310afa9d613cafb93"


def helpers():
    spec = importlib.util.spec_from_file_location("plack_source_prepare", PROJECT / "prepare.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify_installation(workload):
    helper = helpers()
    manifest = json.loads((workload / "source_manifest.json").read_text())
    for relative, expected in manifest["files"].items():
        if helper.sha256(workload / relative) != expected:
            raise ValueError("Workload source manifest mismatch")
    inventory = json.loads((workload / "installation-inventory.json").read_text())
    actual = {
        p.relative_to(workload / "local").as_posix(): helper.sha256(p)
        for p in (workload / "local").rglob("*")
        if p.is_file()
    }
    if actual != inventory["installed_files"]:
        raise ValueError("Installed inventory mismatch")
    lock = json.loads((workload / "cpan-lock.json").read_text())
    if inventory["locked_distributions"] != lock["distributions"]:
        raise ValueError("Installation inventory differs from dependency lock")
    for mode, execution in manifest["executions"].items():
        report = json.loads((workload / f"{mode}.json").read_text())
        helper.inspect_report(report, workload, lock, execution["start"], execution["end"], mode)
    return manifest, lock


def generate_sbom(workload, schema):
    """Inventory locked installations; do not infer an unobserved dependency graph."""
    helper = helpers()
    manifest, lock = verify_installation(workload)
    if helper.sha256(schema) != SCHEMA_SHA256:
        raise ValueError("Expected the pinned official CycloneDX 1.6 schema")
    report = json.loads((workload / "baseline.json").read_text())
    components, critical = [], {}
    for dist in lock["distributions"]:
        archive_path = workload / "mirror" / dist["path"]
        if helper.sha256(archive_path) != dist["sha256"]:
            raise ValueError("Installed archive differs from lock")
        match = re.fullmatch(r"(.+)-(\d[^/]*)\.tar\.gz", archive_path.name)
        if not match:
            raise ValueError("Unsupported CPAN distribution filename")
        name, dist_version = match.groups()
        ref = f"pkg:cpan/{name}@{dist_version}"
        properties = [{"name": "costa:inventory-scope", "value": "locked-local-installation"}]
        with tarfile.open(archive_path) as archive:
            for module, fields in helper.MODULE_FIELDS.items():
                entries = [m for m in archive.getmembers() if m.name.endswith("/lib/" + module)]
                if not entries:
                    continue
                if len(entries) != 1 or not entries[0].isfile():
                    raise ValueError("Ambiguous module in source archive")
                source_hash = hashlib.sha256(archive.extractfile(entries[0]).read()).hexdigest()
                identity = report[fields[0]][fields[1]]
                if module in critical:
                    raise ValueError("Module occurs in multiple distribution archives")
                if (
                    source_hash != identity["sha256"]
                    or helper.sha256(identity["path"]) != source_hash
                ):
                    raise ValueError("Loaded module differs from distribution archive")
                critical[module] = {
                    "component_ref": ref,
                    "source_member": entries[0].name,
                    "loaded_module": identity,
                    "archive_sha256": dist["sha256"],
                }
                properties.append(
                    {
                        "name": "costa:loaded-module",
                        "value": json.dumps({"module": module, **identity}, sort_keys=True),
                    }
                )
        components.append(
            {
                "type": "library",
                "bom-ref": ref,
                "name": name,
                "version": dist_version,
                "purl": ref,
                "properties": properties,
                # This hash describes the source distribution, not the loaded .pm file.
                "externalReferences": [
                    {
                        "type": "distribution",
                        "url": lock["mirror"] + dist["path"],
                        "hashes": [{"alg": "SHA-256", "content": dist["sha256"]}],
                    }
                ],
            }
        )
    if set(critical) != set(helper.MODULE_FIELDS):
        raise ValueError("Missing critical module/distribution binding")
    document = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.6",
        "serialNumber": "urn:uuid:" + str(uuid4()),
        "version": 1,
        "metadata": {
            "timestamp": datetime.now(UTC).isoformat(),
            "tools": {
                "components": [
                    {"type": "application", "name": "costa-plack-inventory", "version": "1"}
                ]
            },
            "properties": [
                {
                    "name": "costa:installation-manifest-sha256",
                    "value": helper.sha256(workload / "source_manifest.json"),
                },
                {
                    "name": "costa:scope",
                    "value": "Local CPAN distributions including build/test "
                    "dependencies; excludes Perl core, OS, observer and dependency relationships",
                },
            ],
        },
        "components": components,
    }
    Draft7Validator(json.loads(schema.read_text())).validate(document)
    return document, critical, manifest


def export_observations(report, report_sha256, target):
    """Use the real SDK and its OTLP protobuf encoder, with an NDJSON file exporter."""
    from google.protobuf.json_format import MessageToDict
    from opentelemetry.exporter.otlp.proto.common._log_encoder import encode_logs
    from opentelemetry.sdk._logs import LoggerProvider
    from opentelemetry.sdk._logs.export import (
        LogRecordExporter,
        LogRecordExportResult,
        SimpleLogRecordProcessor,
    )
    from opentelemetry.sdk.resources import Resource

    class Exporter(LogRecordExporter):
        count = 0

        def export(self, batch):
            document = MessageToDict(encode_logs(batch))
            stream.write(json.dumps(document, separators=(",", ":")) + "\n")
            self.count += len(batch)
            return LogRecordExportResult.SUCCESS

        def shutdown(self):
            pass

        def force_flush(self, timeout_millis=10000):
            stream.flush()
            return True

    with target.open("x") as stream:
        exporter = Exporter()
        provider = LoggerProvider(
            resource=Resource.create(
                {
                    "service.name": report["service_name"],
                    "service.instance.id": report["service_instance_id"],
                    "thesis.software.name": report["software"]["package"],
                    "thesis.software.version": report["software"]["version"],
                    "costa.observation.origin": "external-python-sdk-observer-of-perl-report",
                    "costa.native_report.sha256": report_sha256,
                    "costa.loaded_module.sha256": report["software"]["loaded_module"]["sha256"],
                    "costa.plack.mode": report["mode"],
                }
            )
        )
        provider.add_log_record_processor(SimpleLogRecordProcessor(exporter))
        logger = provider.get_logger("costa.plack.external-observer", "1")
        started = time.time_ns()
        try:
            for index, request in enumerate(report["requests"]):
                logger.emit(
                    timestamp=request["observed_time_unix_nano"],
                    observed_timestamp=time.time_ns(),
                    body="Verified native Plack request result; collected after process completion",
                    attributes={
                        "costa.native_report.pointer": f"/requests/{index}",
                        "http.response.status_code": request["status"],
                        "costa.session.visit": request["visit"],
                    },
                )
            if not provider.force_flush() or exporter.count != len(report["requests"]):
                raise ValueError("Incomplete SDK export")
        finally:
            provider.shutdown()
        return started, time.time_ns()


def prepare(output, archive_cache, schema, *, perl="perl"):
    helper = helpers()
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    started = time.time_ns()
    workload = helper.prepare(
        output / "workload", perl=perl, archive_cache=archive_cache.resolve(), offline=True
    )
    document, critical, manifest = generate_sbom(workload, schema)
    helper.write_json(output / "sbom.cdx.json", document)
    helper.write_json(
        output / "asset-binding.json",
        {
            "service_name": "observed-plack-session",
            "runtime_package": "Plack::Middleware::Session",
            "component_ref": critical["Plack/Middleware/Session.pm"]["component_ref"],
        },
    )
    modes = {}
    for mode in ("baseline", "workaround"):
        folder = output / mode
        folder.mkdir()
        report_path = workload / f"{mode}.json"
        report = json.loads(report_path.read_text())
        if report["started_time_unix_nano"] < started:
            raise ValueError("Cannot present historical observations as a fresh acquisition")
        first, last = export_observations(
            report, helper.sha256(report_path), folder / "otel.ndjson"
        )
        helper.write_json(
            folder / "telemetry-input.json",
            {
                "source": "opentelemetry",
                "service_name": report["service_name"],
                "service_instance_id": report["service_instance_id"],
                "package_name": report["software"]["package"],
                "start_time": datetime.fromtimestamp(first // 10**9, UTC).isoformat(),
                "end_time": datetime.fromtimestamp(last // 10**9 + 1, UTC).isoformat(),
                "available_capabilities": [],
                "prohibited_actions": [],
            },
        )
        modes[mode] = {
            "instance": report["service_instance_id"],
            "native_report_sha256": helper.sha256(report_path),
            "observer_start_ns": first,
            "observer_end_ns": last,
            "records": 6,
        }
    shutil.copyfile(schema, output / "bom-1.6.schema.json")
    shutil.copyfile(PROJECT / "integrate_sources.py", output / "integrate_sources.py")
    shutil.copyfile(PROJECT / "requirements-otel.lock", output / "requirements-otel.lock")
    helper.write_json(
        output / "source-manifest.json",
        {
            "contract": "plack-otel-sbom-sources-v1",
            "schema_sha256": SCHEMA_SHA256,
            "workload_manifest_sha256": helper.sha256(workload / "source_manifest.json"),
            "critical_module_bindings": critical,
            "modes": modes,
            "reference_application_sha256": manifest["files"]["application/lib/ObservedPlack.pm"],
            "sdk_versions": {
                p: version(p)
                for p in [
                    "opentelemetry-sdk",
                    "opentelemetry-api",
                    "opentelemetry-exporter-otlp-proto-common",
                    "opentelemetry-proto",
                    "opentelemetry-semantic-conventions",
                    "protobuf",
                    "typing-extensions",
                ]
            },
            "limitations": [
                "External observer SDK, not Perl SDK instrumentation or OTLP collector.",
                "MockHTTP in process; exposure and deserialization remain unknown.",
                "CPAN OSV coverage unsupported; authoritative CVEs come from CTI.",
                "Fresh instances; previous tenant ontology contexts are not rebound here.",
                "No tenant permissions, ledger writes, CAMEL or remediation execution.",
            ],
            "files": {
                p.relative_to(output).as_posix(): helper.sha256(p)
                for p in sorted(output.rglob("*"))
                if p.is_file() and "cpanm-home" not in p.parts and "mirror" not in p.parts
            },
        },
    )
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--archive-cache", type=Path, required=True)
    parser.add_argument("--schema", type=Path, required=True)
    parser.add_argument("--perl", default="perl")
    args = parser.parse_args()
    print(prepare(args.output, args.archive_cache, args.schema, perl=args.perl))

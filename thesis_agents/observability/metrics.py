"""Per-run observations: monotonic spans, sampled process RSS and shared peer counters.

This module never changes domain inputs, retries operations or supplies a fallback.
Metrics are separate local evidence. Fabric samples describe the whole peer window.
"""

import json
import math
import os
import re
import threading
import time
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal
from uuid import uuid4

import httpx
import psutil
from pydantic import BaseModel, ConfigDict, Field

_ACTIVE = ContextVar("run_observer", default=None)
_PHASE = ContextVar("run_observer_phase", default=None)
SOURCE_PHASES = {"telemetry", "vulnerability", "countermeasure"}
ROLE_PHASES = {
    "TelemetryAgent": "telemetry",
    "VulnerabilityAgent": "vulnerability",
    "CountermeasureAgent": "countermeasure",
}
FABRIC_METRICS = {
    "ledger_blockchain_height",
    "ledger_transaction_count",
    "ledger_block_processing_time_sum",
    "ledger_block_processing_time_count",
    "endorser_proposals_received",
    "endorser_successful_proposals",
}


class ObservationConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    contract: Literal["plack-run-observation-v1"] = "plack-run-observation-v1"
    resource_interval_seconds: float = Field(default=1, ge=0.05, le=60)
    fabric_interval_seconds: float = Field(default=5, ge=0.05, le=300)
    fabric_timeout_seconds: float = Field(default=2, gt=0, le=10)
    channel: str = Field(default="consortium", min_length=1)
    fabric_endpoints: dict[str, str] = Field(default_factory=dict, max_length=8)


def current_observer():
    return _ACTIVE.get()


def bind_run_id(run_id):
    observer = current_observer()
    if observer:
        observer.bind(run_id)


def parse_peer_metrics(text, channel):
    """Read only finite whitelist samples; preserve all labels as part of the series."""
    result = {}
    for line in text.splitlines():
        if not line or line.startswith("#"):
            continue
        series, _, raw = line.partition(" ")
        name = series.partition("{")[0]
        if name not in FABRIC_METRICS:
            continue
        labels = {}
        if "{" in series:
            body = series.split("{", 1)[1].removesuffix("}")
            for key, encoded in re.findall(r'(\w+)=("(?:[^"\\]|\\.)*")', body):
                labels[key] = json.loads(encoded)
        if labels.get("channel", channel) != channel:
            continue
        value = float(raw.split()[0])
        if not math.isfinite(value) or value < 0:
            raise ValueError("Invalid peer metric value")
        if series in result:
            raise ValueError("Duplicate peer metric series")
        result[series] = dict(name=name, labels=labels, value=value)
    if not any(row["name"] == "ledger_blockchain_height" for row in result.values()):
        raise ValueError("Peer metrics lack the requested channel height")
    return result


def sample_process_tree():
    root = psutil.Process(os.getpid())
    root_rss = root.memory_info().rss
    rss, processes, incomplete = root_rss, 1, False
    for child in root.children(recursive=True):
        try:
            rss += child.memory_info().rss
            processes += 1
        except psutil.NoSuchProcess:
            continue
        except psutil.AccessDenied:
            incomplete = True
    return dict(
        root_rss_bytes=root_rss, tree_rss_bytes=rss, processes=processes, incomplete=incomplete
    )


class RunObserver:
    def __init__(self, output, *, tenant, mode, scope, config, registry=None):
        self.output = Path(output)
        self.tenant, self.mode, self.scope = tenant, mode, scope
        if mode not in {"camel", "deterministic"}:
            raise ValueError("Unknown observed mode")
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", scope):
            raise ValueError("Invalid metrics scope")
        self.config = ObservationConfig.model_validate(config)
        self.registry = Path(registry) if registry else None
        self.observer_id = "obs-" + uuid4().hex
        self.run_id = None
        self.events, self.resources, self.fabric = [], [], []
        self._phases, self._attempts = {}, {}
        self._lock = threading.RLock()
        self._stop = threading.Event()
        self._thread = None
        self._origin = time.monotonic()
        self.started_at = datetime.now(UTC).isoformat()

    def event(self, kind, **details):
        with self._lock:
            row = dict(
                event=kind,
                observer_id=self.observer_id,
                run_id=self.run_id,
                tenant_id=self.tenant,
                mode=self.mode,
                scope=self.scope,
                at=datetime.now(UTC).isoformat(),
                elapsed_seconds=time.monotonic() - self._origin,
                **details,
            )
            self.events.append(row)
            with (self.output / "events.jsonl").open("a") as stream:
                stream.write(json.dumps(row, allow_nan=False) + "\n")
            return row

    def bind(self, run_id):
        with self._lock:
            if self.run_id is not None and self.run_id != run_id:
                raise ValueError("Observer cannot cross run identities")
            self.run_id = run_id
            self.event("run_bound")

    def phase_name(self, role=None):
        with self._lock:
            if _PHASE.get():
                return _PHASE.get()
            if role in ROLE_PHASES:
                return ROLE_PHASES[role]
            return next(iter(self._phases)) if len(self._phases) == 1 else "orchestration"

    def begin_phase(self, phase, origin):
        with self._lock:
            if phase in self._phases:
                raise ValueError("Overlapping attempts of the same observed phase")
            self._attempts[phase] = self._attempts.get(phase, 0) + 1
            self._phases[phase] = (time.monotonic(), origin)
            self.event("phase_started", phase=phase, attempt=self._attempts[phase], origin=origin)

    def end_phase(self, phase, status, error_type=None):
        with self._lock:
            started = self._phases.pop(phase, None)
            if started is None:
                self.event("phase_unpaired_result", phase=phase, status=status)
                return
            self.event(
                "phase_finished",
                phase=phase,
                attempt=self._attempts[phase],
                origin=started[1],
                status=status,
                duration_seconds=time.monotonic() - started[0],
                error_type=error_type,
            )

    def sample_resources(self):
        try:
            sample = sample_process_tree()
            with self._lock:
                sample = self.event("resource_sample", active_phases=sorted(self._phases), **sample)
                self.resources.append(sample)
        except (OSError, psutil.Error) as error:
            self.event("resource_sample_error", error_type=type(error).__name__)

    def sample_fabric(self, client):
        for peer, url in self.config.fabric_endpoints.items():
            try:
                response = client.get(url)
                response.raise_for_status()
                metrics = parse_peer_metrics(response.text, self.config.channel)
                row = self.event(
                    "fabric_sample",
                    peer=peer,
                    metrics=metrics,
                    attribution="all_peer_traffic_in_observation_window",
                )
                self.fabric.append(row)
            except (httpx.HTTPError, ValueError) as error:
                self.event("fabric_sample_error", peer=peer, error_type=type(error).__name__)

    def _sample(self):
        next_fabric = time.monotonic() + self.config.fabric_interval_seconds
        with httpx.Client(timeout=self.config.fabric_timeout_seconds, trust_env=False) as client:
            while not self._stop.wait(self.config.resource_interval_seconds):
                self.sample_resources()
                if time.monotonic() >= next_fabric:
                    self.sample_fabric(client)
                    next_fabric = time.monotonic() + self.config.fabric_interval_seconds

    def __enter__(self):
        if current_observer() is not None:
            raise ValueError("Nested run observations are not supported")
        self.output.mkdir(parents=True, exist_ok=False)
        self.event("observation_started", config=self.config.model_dump())
        self.sample_resources()
        with httpx.Client(timeout=self.config.fabric_timeout_seconds, trust_env=False) as client:
            self.sample_fabric(client)
        self._token = _ACTIVE.set(self)
        self._started = time.monotonic()
        self._thread = threading.Thread(
            target=self._sample, name="run-metrics-sampler", daemon=True
        )
        self._thread.start()
        return self

    def __exit__(self, exc_type, exc, traceback):
        elapsed = time.monotonic() - self._started
        self._stop.set()
        self._thread.join(timeout=30)
        if self._thread.is_alive():
            raise RuntimeError("Metrics sampler did not stop")
        self.sample_resources()
        with httpx.Client(timeout=self.config.fabric_timeout_seconds, trust_env=False) as client:
            self.sample_fabric(client)
        self.event(
            "observation_finished",
            status="failed" if exc_type else "completed",
            duration_seconds=elapsed,
            error_type=exc_type.__name__ if exc_type else None,
        )
        _ACTIVE.reset(self._token)
        from thesis_agents.observability.summary import summarize_observation, write_summary

        summary = summarize_observation(self)
        write_summary(summary, self.output / "summary.json", registry=self.registry)


@contextmanager
def metric_phase(phase, origin="guarded_dag_operation"):
    observer = current_observer()
    if observer is None:
        yield
        return
    observer.begin_phase(phase, origin)
    token = _PHASE.set(phase)
    try:
        yield
    except BaseException as error:
        observer.end_phase(phase, "failed", type(error).__name__)
        raise
    else:
        observer.end_phase(phase, "completed")
    finally:
        _PHASE.reset(token)


@contextmanager
def observed_call(kind, *, name, role=None, call_id=None):
    observer = current_observer()
    details = {"status": "completed", "usage": None}
    if observer is None:
        yield details
        return
    started = time.monotonic()
    phase = observer.phase_name(role)
    try:
        yield details
    except BaseException as error:
        details.update(status="failed", error_type=type(error).__name__)
        raise
    finally:
        observer.event(
            kind,
            name=name,
            phase=phase,
            role=role,
            call_id=call_id,
            duration_seconds=time.monotonic() - started,
            **details,
        )


def record_controller_call(stage, name, duration, status):
    observer = current_observer()
    if observer:
        observer.event(
            "tool_call",
            name=name,
            phase=observer.phase_name(),
            controller_stage=stage,
            status=status,
            duration_seconds=duration,
            role="deterministic-controller",
            usage=None,
        )


def model_usage(result):
    usage = getattr(result, "usage", None)
    if usage is None:
        return None
    value = usage.model_dump() if hasattr(usage, "model_dump") else usage
    if not isinstance(value, dict):
        return None
    keys = ["prompt_tokens", "completion_tokens", "total_tokens"]
    if not all(type(value.get(k)) is int and value[k] >= 0 for k in keys):
        return None
    return {key: value[key] for key in keys}

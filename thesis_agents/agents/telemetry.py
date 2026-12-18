# Role that transforms static input into RuntimeEvidence. PROMPT is sent to the model; developer
# comments are documentation only. Normalization performs no CVE lookup: this agent publishes facts
# that the other three roles read independently.
PROMPT = """You are TelemetryAgent. Read get_context. Publish with publish_runtime_evidence
using the source-specific JSON schema. Your RuntimeEvidence remains a distinct artifact for
VulnerabilityAgent's lookup, CountermeasureAgent and StrategicAgent. Only publish
runtime evidence; do not produce vulnerability reports or strategies.
Do not infer a confirmed exploit from deserialization_observed.
Finish only after publication succeeded. Do no other domain stage.
"""

STATIC_PROMPT = (
    PROMPT
    + """This run uses STATIC INPUT, with no OTel acquisition.
Normalize artifacts.input into RuntimeEvidence, preserving service, software version
and both boolean facts. Use evidence_id E1. Set telemetry to JSON null or omit it.
Do not generate source IDs, timestamps, hashes or an OpenTelemetry reference.
The optional telemetry field does not apply to this static source.
"""
)

OTEL_PROMPT = (
    PROMPT
    + """This run uses OpenTelemetry input.
Call collect_runtime_evidence with {} and publish its exact response, including the
required telemetry reference. Copy all fields unchanged; never generate hashes or IDs.
Preserve unknown flags as null, not false. Recorded observations are not made current
by reading them now. Failed collection is not permission to invent evidence.
"""
)

# ArtifactSession methods registered as tools for this ChatAgent. The agent can read context and
# publish evidence, but cannot publish reports or decisions.
TOOLS = ("get_context", "collect_runtime_evidence", "publish_runtime_evidence")

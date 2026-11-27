"""Executable native DAG: dependencies, publication boundaries and failure blocking."""

import pytest

from thesis_agents.orchestration.native_dag import NativeArtifactDAG


def test_successful_prose_without_valid_publication_does_not_release_descendants(tmp_path):
    dag = NativeArtifactDAG(tmp_path, run_id="run-test", workflow="pipeline")
    for task in ("telemetry", "vulnerability", "countermeasure"):
        dag.complete_source(task, lambda: None)

    def unpublished():
        raise ValueError("canonical_preparation unpublished")

    with pytest.raises(ValueError, match="unpublished"):
        dag.execute("semantic_preparation", lambda: "Everything is done", unpublished)
    assert dag.state["nodes"]["semantic_preparation"]["status"] == "failed"
    assert dag.state["nodes"]["strategic_native_selection"]["status"] == "blocked"


def test_changed_prerequisite_is_rechecked_before_downstream_inference(tmp_path):
    dag = NativeArtifactDAG(tmp_path, run_id="run-test", workflow="pipeline")
    valid = [True]

    def check():
        if not valid[0]:
            raise ValueError("source changed")

    dag.complete_source("telemetry", check)
    dag.complete_source("vulnerability", lambda: None)
    dag.complete_source("countermeasure", lambda: None)
    valid[0] = False
    calls = []
    with pytest.raises(ValueError, match="source changed"):
        dag.execute("semantic_preparation", lambda: calls.append(1), lambda: None)
    assert not calls

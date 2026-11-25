"""Service preparation must preserve organization, storage and endpoint separation."""

import copy
import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest


@pytest.fixture
def compiler():
    p = Path(__file__).resolve().parents[1] / "examples/observed-plack/prepare_services.py"
    spec = importlib.util.spec_from_file_location("plack_service_compiler", p)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def inputs():
    services = {}
    for index, port in [(1, 7041), (2, 7061)]:
        services[f"saas-node-org{index}"] = {
            "build": {"context": "unused"},
            "image": "old-image",
            "environment": [
                f"MSP_ID=Org{index}MSP",
                "CHANNEL_NAME=consortium",
                f"DISCOVERY_URLS=grpcs://peer0.org{index}.costa.test:{port}",
            ],
            "ports": [f"127.0.0.1:{8800 + index}:8800"],
            "volumes": [f"saas-org{index}-data:/usr/src/app/data"],
        }
    return (
        {"services": services, "networks": {"fablo": {}}},
        {
            "tenant-a": SimpleNamespace(ontology_key="context-a"),
            "tenant-b": SimpleNamespace(ontology_key="context-b"),
        },
        "sha256:" + "a" * 64,
    )


def test_compose_pins_image_and_separates_contexts_without_mutating_source(compiler, inputs):
    base, scopes, image = inputs
    original = copy.deepcopy(base)
    rendered = compiler.saas_config(base, scopes, image)
    assert base == original
    assert rendered["networks"]["fablo"]["name"] == "costa_cti_consortium_basic"
    for index, key in [(1, "context-a"), (2, "context-b")]:
        service = rendered["services"][f"saas-node-org{index}"]
        assert service["image"] == image and "build" not in service
        assert service["environment"]["SEMANTIC_ONTOLOGY_KEY"] == key


@pytest.mark.parametrize(
    "fault", ["mutable-image", "msp", "channel", "historical-peer", "port", "volume", "context"]
)
def test_divergent_service_binding_fails_before_deployment(compiler, inputs, fault):
    base, scopes, image = inputs
    org2 = base["services"]["saas-node-org2"]
    if fault == "mutable-image":
        image = "costa-fablo-rest:latest"
    elif fault in ("msp", "channel", "historical-peer"):
        index, value = {
            "msp": (0, "MSP_ID=Org1MSP"),
            "channel": (1, "CHANNEL_NAME=my-channel"),
            "historical-peer": (2, "DISCOVERY_URLS=grpc://peer0.org1.example.com:7041"),
        }[fault]
        org2["environment"][index] = value
    elif fault == "port":
        org2["ports"] = ["8802:8800"]
    elif fault == "volume":
        org2["volumes"] = ["saas-org1-data:/usr/src/app/data"]
    else:
        scopes["tenant-b"] = scopes["tenant-a"]
    with pytest.raises(ValueError):
        compiler.saas_config(base, scopes, image)

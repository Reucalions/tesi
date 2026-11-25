"""Instantiate public templates in a bounded, operator-configured Plack case."""

import copy
import hashlib
import json

from thesis_agents.canonical.camel_catalog import CaseCatalogSettings
from thesis_agents.mcp.strategy_registry import StrategyResponse


def materialize_registry_catalog(catalog, responses, profile, destination):
    """Use fetched requirements; keep consumer capabilities/policy outside the template."""
    original = json.loads(catalog.path.read_bytes())
    catalog.load_candidates()
    checked = [StrategyResponse.model_validate(row) for row in responses]
    records = {row.record.strategy_id: row.record for row in checked}
    if len(records) != len(checked) or set(records) != {r["id"] for r in original["candidates"]}:
        raise ValueError("Registry responses must cover exactly the configured Plack remedies")
    result = copy.deepcopy(original)
    for candidate in result["candidates"]:
        record = records[candidate["id"]]
        template = record.template
        binding = next(
            b for b in profile.preparation_scope.bindings if b.strategy_id == candidate["id"]
        )
        validation = next(
            b for b in profile.validation.bindings if b.strategy_id == candidate["id"]
        )
        if (
            record.cve_id != binding.cve_id
            or record.cve_id != validation.cve_id
            or template.ontology_individual != binding.ontology_individual
            or template.countermeasure_iri != validation.countermeasure_iri
            or template.taxonomy_annotations != binding.taxonomy_annotations
        ):
            raise ValueError("Registry template differs from configured semantic scope")
        candidate.update(
            action=template.action,
            prerequisites=template.prerequisites,
            constraints=template.constraints,
            addressed_vulnerabilities=[record.cve_id],
            taxonomy_annotations=template.taxonomy_annotations.model_dump(mode="json"),
        )
    result["registry_versions"] = [records[k].model_dump(mode="json") for k in sorted(records)]
    result["origin"] = "shared-strategy-registry-v1"
    destination.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    settings = CaseCatalogSettings(
        path=destination.resolve(), sha256=hashlib.sha256(destination.read_bytes()).hexdigest()
    )
    settings.load_candidates()
    return settings

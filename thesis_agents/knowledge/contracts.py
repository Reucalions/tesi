"""Independent informational contract; no tenant policy or case-specific CVE bindings."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, create_model

Catalog = Literal["attack", "d3fend", "all"]
SERVER_NAME = "thesis-mitre-knowledge"
Domain = Literal["enterprise", "mobile", "ics", "d3fend", "all"]


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class SearchQuery(Model):
    query: str = Field(min_length=1, max_length=512)
    catalog: Catalog = "all"
    domain: Domain = "all"
    kind: str | None = Field(default=None, max_length=100)
    include_inactive: bool = False
    offset: int = Field(default=0, ge=0)
    limit: int = Field(default=10, ge=1, le=25)


class ReadQuery(Model):
    identifier: str = Field(min_length=1, max_length=1200)
    catalog: Catalog = "all"
    domain: Domain = "all"
    offset: int = Field(default=0, ge=0)
    limit: int = Field(default=6000, ge=1, le=12000)


class RelationsQuery(Model):
    identifier: str = Field(min_length=1, max_length=1200)
    catalog: Catalog = "all"
    domain: Domain = "all"
    direction: Literal["incoming", "outgoing", "both"] = "both"
    predicate: str | None = Field(default=None, min_length=1, max_length=1200)
    offset: int = Field(default=0, ge=0)
    limit: int = Field(default=10, ge=1, le=25)


class DefensesQuery(Model):
    attack_id: str = Field(pattern=r"^T[0-9]{4}(\.[0-9]{3})?$")
    domain: Literal["enterprise", "mobile", "ics"] = "enterprise"
    offset: int = Field(default=0, ge=0)
    limit: int = Field(default=10, ge=1, le=25)


class KnowledgeReply(Model):
    contract: Literal["mitre-knowledge-v1"] = "mitre-knowledge-v1"
    backend_kind: Literal["real"] = "real"
    snapshot_id: str = Field(pattern=r"^sha256:[0-9a-f]{64}$")
    query_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    operation: Literal["status", "search", "read", "relations", "defenses"]
    items: list[dict[str, Any]] = Field(default_factory=list)
    total: int = Field(ge=0)
    offset: int = Field(default=0, ge=0)
    next_offset: int | None = Field(default=None, ge=0)
    content: str | None = None
    record_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    interpretation: Literal["reference-information-only"] = "reference-information-only"


QUERIES = {
    "taxonomy_search": SearchQuery,
    "taxonomy_read": ReadQuery,
    "taxonomy_relations": RelationsQuery,
    "taxonomy_defenses": DefensesQuery,
}


def knowledge_contracts():
    contracts = {
        "taxonomy_status": (
            {"type": "object", "properties": {}, "additionalProperties": False},
            KnowledgeReply.model_json_schema(),
        )
    }
    for name, query in QUERIES.items():
        arguments = create_model(name + "Arguments", __base__=Model, request=(query, ...))
        contracts[name] = (arguments.model_json_schema(), KnowledgeReply.model_json_schema())
    return contracts

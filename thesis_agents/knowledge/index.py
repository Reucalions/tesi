"""Lossless records, RDF triples and published mappings in an offline SQLite index."""

import json
import re
import sqlite3
from collections import Counter, defaultdict
from contextlib import contextmanager
from pathlib import Path

from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.compare import to_canonical_graph
from rdflib.namespace import OWL, RDF, RDFS

from thesis_agents.knowledge.acquire import (
    canonical,
    safe_path,
    sha256,
    snapshot_id,
    verify_sources,
)
from thesis_agents.knowledge.contracts import KnowledgeReply

D3 = Namespace("http://d3fend.mitre.org/ontologies/d3fend.owl#")


def term(value):
    if isinstance(value, Literal):
        return {
            "type": "literal",
            "value": str(value),
            "language": value.language,
            "datatype": str(value.datatype) if value.datatype else None,
        }
    return {"type": "bnode" if isinstance(value, BNode) else "uri", "value": str(value)}


def node_id(value):
    return "_:" + str(value) if isinstance(value, BNode) else str(value)


def build_index(root, lock):
    root = Path(root)
    verify_sources(root, lock)
    target = root / "catalog.sqlite3"
    if target.exists() or (root / "manifest.json").exists():
        raise ValueError("Index output already exists; use a new snapshot directory")
    db = sqlite3.connect(target)
    db.executescript("""
        CREATE TABLE records(catalog TEXT, domain TEXT, id TEXT, external_id TEXT,
          name TEXT, kind TEXT, inactive INTEGER, payload TEXT, source_file TEXT,
          PRIMARY KEY(catalog,domain,id));
        CREATE INDEX external_ids ON records(catalog,domain,external_id);
        CREATE VIRTUAL TABLE search USING fts5(text, tokenize='unicode61');
        CREATE TABLE edges(catalog TEXT, domain TEXT, source TEXT, target TEXT,
          predicate TEXT, record_id TEXT, value TEXT, source_file TEXT);
        CREATE INDEX outgoing ON edges(catalog,domain,source);
        CREATE INDEX incoming ON edges(catalog,domain,target);
        CREATE TABLE mappings(domain TEXT, attack_id TEXT, record_id TEXT, payload TEXT);
        CREATE INDEX mapping_attack ON mappings(domain,attack_id);
    """)
    counts = Counter()

    def record(catalog, domain, identifier, external, name, kind, inactive, payload, source):
        raw = canonical(payload).decode()
        cursor = db.execute(
            "INSERT INTO records VALUES(?,?,?,?,?,?,?,?,?)",
            (catalog, domain, identifier, external, name, kind, int(inactive), raw, source),
        )
        db.execute(
            "INSERT INTO search(rowid,text) VALUES(?,?)",
            (cursor.lastrowid, " ".join((identifier, external or "", name, raw))),
        )
        counts[f"{catalog}:{domain}:records"] += 1

    for source in lock["sources"]:
        file, domain = source["file"], source["domain"]
        if source["format"] == "stix":
            bundle = json.loads((root / file).read_bytes())
            if bundle.get("type") != "bundle" or not bundle.get("objects"):
                raise ValueError("Expected a complete STIX bundle")
            for obj in sorted(bundle["objects"], key=lambda o: o["id"]):
                external = next(
                    (
                        r.get("external_id")
                        for r in obj.get("external_references", [])
                        if r.get("source_name", "").startswith("mitre-attack")
                    ),
                    None,
                )
                inactive = obj.get("revoked", False) or obj.get("x_mitre_deprecated", False)
                record(
                    "attack",
                    domain,
                    obj["id"],
                    external,
                    obj.get("name", obj["id"]),
                    obj["type"],
                    inactive,
                    obj,
                    file,
                )
                if obj["type"] == "relationship":
                    db.execute(
                        "INSERT INTO edges VALUES(?,?,?,?,?,?,?,?)",
                        (
                            "attack",
                            domain,
                            obj["source_ref"],
                            obj["target_ref"],
                            obj["relationship_type"],
                            obj["id"],
                            None,
                            file,
                        ),
                    )
                    counts[f"attack:{domain}:relationships"] += 1
            # Preserve bundle metadata as well as every STIX object.
            record(
                "attack",
                domain,
                bundle["id"],
                None,
                "STIX bundle metadata",
                "bundle",
                False,
                {k: v for k, v in bundle.items() if k != "objects"},
                file,
            )
        elif source["format"] == "turtle":
            original = Graph().parse(root / file, format="turtle")
            if str(original.value(URIRef(str(D3).split("#")[0]), OWL.versionInfo)) not in (
                source["release"],
                "None",
            ):
                raise ValueError("D3FEND ontology version differs from lock")
            graph = to_canonical_graph(original)
            subjects = defaultdict(list)
            for s, p, o in graph:
                subjects[s].append((p, o))
            for subject in sorted(subjects, key=node_id):
                triples = sorted(
                    subjects[subject],
                    key=lambda po: canonical({"predicate": str(po[0]), "object": term(po[1])}),
                )
                external = next((str(o) for p, o in triples if p == D3["d3fend-id"]), None)
                label = next((str(o) for p, o in triples if p == RDFS.label), node_id(subject))
                inactive = any(p == OWL.deprecated and str(o).lower() == "true" for p, o in triples)
                types = {o for p, o in triples if p == RDF.type}
                kind = "class" if OWL.Class in types else "rdf-node"
                payload = {
                    "subject": node_id(subject),
                    "triples": [{"predicate": str(p), "object": term(o)} for p, o in triples],
                }
                record(
                    "d3fend",
                    "d3fend",
                    node_id(subject),
                    external,
                    label,
                    kind,
                    inactive,
                    payload,
                    file,
                )
                for p, o in triples:
                    db.execute(
                        "INSERT INTO edges VALUES(?,?,?,?,?,?,?,?)",
                        (
                            "d3fend",
                            "d3fend",
                            node_id(subject),
                            None if isinstance(o, Literal) else node_id(o),
                            str(p),
                            node_id(subject),
                            canonical(term(o)).decode(),
                            file,
                        ),
                    )
            counts["d3fend:triples"] = len(graph)
        elif source["format"] == "sparql-json":
            data = json.loads((root / file).read_bytes())
            record(
                "d3fend",
                "d3fend",
                "mapping-columns",
                None,
                "Published mapping columns",
                "mapping-metadata",
                False,
                data["head"],
                file,
            )
            for number, row in enumerate(data["results"]["bindings"]):
                identifier = f"mapping:{number:06d}"
                framework = row.get("framework_key", {}).get("value", "unknown")
                offensive = row.get("off_tech_id", {}).get("value", "")
                name = row.get("query_def_tech_label", {}).get("value", identifier)
                record(
                    "d3fend", "d3fend", identifier, None, name, "inferred-mapping", False, row, file
                )
                db.execute(
                    "INSERT INTO mappings VALUES(?,?,?,?)",
                    (framework, offensive, identifier, canonical(row).decode()),
                )
                counts["d3fend:inferred_mappings"] += 1
    db.commit()
    if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
        raise ValueError("SQLite integrity check failed")
    db.close()
    manifest = {
        "contract": "mitre-index-v1",
        "snapshot_id": snapshot_id(lock),
        "lock": lock,
        "counts": dict(sorted(counts.items())),
        "index_sha256": sha256(target.read_bytes()),
    }
    (root / "manifest.json").write_bytes(canonical(manifest))
    return manifest


class KnowledgeStore:
    def __init__(self, root, expected_snapshot=None):
        self.root = Path(root).resolve()
        self.manifest = json.loads((self.root / "manifest.json").read_bytes())
        self.lock = self.manifest["lock"]
        self.snapshot = snapshot_id(self.lock)
        if self.manifest["snapshot_id"] != self.snapshot or (
            expected_snapshot is not None and self.snapshot != expected_snapshot
        ):
            raise ValueError("Knowledge snapshot identity mismatch")
        verify_sources(self.root, self.lock)
        index = safe_path(self.root, "catalog.sqlite3")
        if sha256(index.read_bytes()) != self.manifest["index_sha256"]:
            raise ValueError("Knowledge index integrity mismatch")
        self.sources = {s["file"]: s for s in self.lock["sources"]}

    @contextmanager
    def connect(self):
        # A fresh read-only connection per request supports concurrent tenant clients.
        db = sqlite3.connect((self.root / "catalog.sqlite3").as_uri() + "?mode=ro", uri=True)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA query_only=ON")
        try:
            yield db
        finally:
            db.close()

    def reply(self, operation, query, items, total, **kwargs):
        return KnowledgeReply(
            snapshot_id=self.snapshot,
            operation=operation,
            query_sha256=sha256(canonical(query)),
            items=items,
            total=total,
            **kwargs,
        )

    def summary(self, row):
        return {
            k: row[k]
            for k in ("catalog", "domain", "id", "external_id", "name", "kind", "inactive")
        } | {"source": self.sources[row["source_file"]]}

    def status(self):
        return self.reply(
            "status",
            {},
            [
                {
                    "counts": self.manifest["counts"],
                    "index_sha256": self.manifest["index_sha256"],
                    "sources": self.lock["sources"],
                    "network_required": False,
                    "read_only": True,
                }
            ],
            1,
        )

    def _resolve(self, db, request, *, allow_object=False):
        where, params = ["(id=? OR external_id=?)"], [request.identifier, request.identifier]
        for key in ("catalog", "domain"):
            if (value := getattr(request, key)) != "all":
                where.append(key + "=?")
                params.append(value)
        rows = db.execute("SELECT * FROM records WHERE " + " AND ".join(where), params).fetchall()
        if not rows and request.catalog in ("all", "attack"):
            # Older Mobile/ICS releases used other official source_name spellings.
            rows = db.execute(
                "SELECT * FROM records r WHERE r.catalog='attack' AND "
                "(?='all' OR r.domain=?) AND EXISTS (SELECT 1 FROM "
                "json_each(r.payload,'$.external_references') ref WHERE "
                "json_extract(ref.value,'$.external_id')=? AND "
                "json_extract(ref.value,'$.source_name') IN "
                "('mitre-mobile-attack','mitre-ics-attack','mitre-pre-attack'))",
                (request.domain, request.domain, request.identifier),
            ).fetchall()
        if rows and re.fullmatch(r"T[0-9]{4}(\.[0-9]{3})?", request.identifier):
            # Historic mitigation objects reuse T IDs. Read them by STIX ID;
            # T identifiers resolve to techniques within the requested domain.
            techniques = [
                r for r in rows if r["catalog"] == "attack" and r["kind"] == "attack-pattern"
            ]
            if techniques:
                rows = techniques
        if not rows and allow_object:
            # RDF objects may have incoming edges without their own subject description.
            locations = db.execute(
                "SELECT DISTINCT catalog,domain FROM edges WHERE target=?",
                (request.identifier,),
            ).fetchall()
            locations = [
                r
                for r in locations
                if request.catalog in ("all", r["catalog"])
                and request.domain in ("all", r["domain"])
            ]
            if len(locations) == 1:
                return {
                    "catalog": locations[0]["catalog"],
                    "domain": locations[0]["domain"],
                    "id": request.identifier,
                }
        if len(rows) != 1:
            raise ValueError("Identifier missing or ambiguous; specify catalog/domain or a STIX ID")
        return rows[0]

    def search(self, request):
        tokens = re.findall(r"\w+", request.query, flags=re.UNICODE)
        if not tokens or len(tokens) > 32:
            raise ValueError("Search requires between one and 32 words or identifier fragments")
        match = " AND ".join('"' + t.replace('"', '""') + '"' for t in tokens)
        where, params = ["search MATCH ?"], [match]
        for key in ("catalog", "domain", "kind"):
            if (value := getattr(request, key)) not in (None, "all"):
                where.append("r." + key + "=?")
                params.append(value)
        if not request.include_inactive:
            where.append("r.inactive=0")
        clause = " FROM search JOIN records r ON r.rowid=search.rowid WHERE " + " AND ".join(where)
        with self.connect() as db:
            total = db.execute("SELECT count(*)" + clause, params).fetchone()[0]
            rows = db.execute(
                "SELECT r.*"
                + clause
                + " ORDER BY bm25(search),r.catalog,r.domain,r.id LIMIT ? OFFSET ?",
                [*params, request.limit, request.offset],
            ).fetchall()
        end = request.offset + len(rows)
        return self.reply(
            "search",
            request.model_dump(),
            [self.summary(row) for row in rows],
            total,
            offset=request.offset,
            next_offset=end if end < total else None,
        )

    def read(self, request):
        with self.connect() as db:
            row = self._resolve(db, request)
        content = row["payload"]
        end = min(request.offset + request.limit, len(content))
        return self.reply(
            "read",
            request.model_dump(),
            [self.summary(row)],
            len(content),
            content=content[request.offset : end],
            offset=request.offset,
            next_offset=end if end < len(content) else None,
            record_sha256=sha256(content.encode()),
        )

    def relations(self, request):
        with self.connect() as db:
            row = self._resolve(db, request, allow_object=True)
            pairs = {
                "outgoing": "source=?",
                "incoming": "target=?",
                "both": "(source=? OR target=?)",
            }
            where = ["catalog=?", "domain=?", pairs[request.direction]]
            params = [row["catalog"], row["domain"], row["id"]]
            if request.direction == "both":
                params.append(row["id"])
            if request.predicate:
                where.append("predicate=?")
                params.append(request.predicate)
            clause = " FROM edges WHERE " + " AND ".join(where)
            total = db.execute("SELECT count(*)" + clause, params).fetchone()[0]
            edges = db.execute(
                "SELECT *"
                + clause
                + " ORDER BY source,predicate,target,record_id,value LIMIT ? OFFSET ?",
                [*params, request.limit, request.offset],
            ).fetchall()
        items = []
        for edge in edges:
            item = dict(edge)
            item["source_citation"] = self.sources[item.pop("source_file")]
            # Long literal content remains losslessly available through taxonomy_read.
            if item["value"] is not None:
                value = json.loads(item["value"])
                value["truncated"] = len(value["value"]) > 500
                value["value"] = value["value"][:500]
                item["value"] = value
            items.append(item)
        end = request.offset + len(items)
        return self.reply(
            "relations",
            request.model_dump(),
            items,
            total,
            offset=request.offset,
            next_offset=end if end < total else None,
        )

    def defenses(self, request):
        with self.connect() as db:
            # No inference across ATT&CK domains or from a parent technique to a child.
            known = db.execute(
                "SELECT count(*) FROM records WHERE catalog='attack' "
                "AND domain=? AND external_id=? AND kind='attack-pattern'",
                (request.domain, request.attack_id),
            ).fetchone()[0]
            if known != 1:
                raise ValueError("Unknown ATT&CK technique in requested domain")
            params = (request.domain, request.attack_id)
            total = db.execute(
                "SELECT count(*) FROM mappings WHERE domain=? AND attack_id=?", params
            ).fetchone()[0]
            rows = db.execute(
                "SELECT * FROM mappings WHERE domain=? AND attack_id=? "
                "ORDER BY record_id LIMIT ? OFFSET ?",
                (*params, request.limit, request.offset),
            ).fetchall()
        source = next(s for s in self.lock["sources"] if s["format"] == "sparql-json")
        items = []
        for row in rows:
            values = {k: v["value"] for k, v in json.loads(row["payload"]).items()}
            items.append(
                {
                    "mapping_id": row["record_id"],
                    "catalog": "d3fend",
                    "domain": "d3fend",
                    "attack_id": request.attack_id,
                    "defense": values.get("def_tech"),
                    "defense_label": values.get("def_tech_label"),
                    "query_defense_label": values.get("query_def_tech_label"),
                    "defensive_artifact": values.get("def_artifact"),
                    "offensive_artifact": values.get("off_artifact"),
                    "defensive_relation": values.get("def_artifact_rel"),
                    "offensive_relation": values.get("off_artifact_rel"),
                    "relation_origin": "mitre-published-inference",
                    "applicability": "not-assessed",
                    "source": source,
                }
            )
        end = request.offset + len(items)
        return self.reply(
            "defenses",
            request.model_dump(),
            items,
            total,
            offset=request.offset,
            next_offset=end if end < total else None,
        )

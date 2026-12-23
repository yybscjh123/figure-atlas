"""Retrieve reference candidates from fixed public gallery shards. All ranking is local."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from http.client import HTTPException
from itertools import zip_longest
import json
import math
from pathlib import Path
import re
from urllib.request import urlopen

ROOT = "https://daydayup-xq.github.io/cns-paper-figure-gallery/api/v1/search/"
# Snapshot of public slugs. Never interpolate the user's prose into a URL.
TOPICS = frozenset("""schematic protein cancer immune tem-sem pathway brain tumor genomics neuron rna membrane single-cell t-cell behavior heatmap dna metabolism virus network quantum epigenetics microbiome transcriptomics spectra benchmark plant umap aging photonics climate confocal stem-cell clinical water urban food cortex neural-network antibody earthquake proteomics mitochondria semiconductor volcano crispr solar structure cryo-em microscopy vaccine ocean enzyme catalysis perovskite spatial battery laser robot graphene llm synapse omics organoid mental-health nanoparticle galaxy foundation-model superconductor polymer lithium imaging diffusion glacier xrd-xps astronomy alphafold electrocatalysis metasurface hydrogel carbon-capture photovoltaic ferroelectric phase-diagram ablation mof survival roc transformer""".split())
DISC = set("bio-med mat-chem energy-env phys-eng ai-comp inter-soc".split())
PAT = {
    "hero": "graphical-abstract mechanism pipeline multipanel characterization".split(),
    "results": ("quantitative-benchmark omics-matrix imaging-characterization "
                "structural-molecular spatial-system mechanism-validation").split(),
}
SECT = {p: k for k, values in PAT.items() for p in values}
MAX_BYTES = 2_000_000


def validate(plan):
    if not isinstance(plan, dict) or not isinstance(plan.get("roles"), list):
        raise ValueError("Expected a plan with a roles array")
    if not 1 <= len(plan["roles"]) <= 8:
        raise ValueError("Use 1–8 roles")
    seen = set()
    for r in plan["roles"]:
        if not isinstance(r, dict) or not isinstance(r.get("role"), str):
            raise ValueError("Each role needs an ASCII label")
        name = r["role"]
        if not re.fullmatch(r"[a-z][a-z0-9-]{0,31}", name) or name in seen:
            raise ValueError("Role labels must be unique lower-case slugs")
        seen.add(name)
        if not isinstance(r.get("need"), str) or not r["need"].strip():
            raise ValueError(f"{name}: describe the visual decision in 'need'")
        for k, limit in (("topics", 5), ("patterns", 4), ("terms", 20), ("cues", 20),
                         ("avoid", 20), ("colors", 5), ("public_terms", 4)):
            a = r.get(k, [])
            if not isinstance(a, list) or len(a) > limit or not all(
                    isinstance(s, str) and 0 < len(s.strip()) <= 100 for s in a):
                raise ValueError(f"{name}: invalid {k} (use a list of up to {limit} strings)")
        if not r.get("patterns") or set(r["patterns"]) - SECT.keys():
            raise ValueError(f"{name}: choose valid gallery patterns, see --catalog")
        if set(r.get("topics", [])) - TOPICS or r.get("discipline", "bio-med") not in tuple(DISC):
            raise ValueError(f"{name}: unknown topic/discipline, see --catalog")
        concepts = r.get("concepts", [])
        if not isinstance(concepts, list) or len(concepts) > 5 or any(
                not isinstance(group, list) or not 1 <= len(group) <= 12 or
                not all(isinstance(s, str) and 0 < len(s.strip()) <= 100 for s in group)
                for group in concepts):
            raise ValueError(f"{name}: concepts should be up to five groups of synonyms")
        for term in r.get("public_terms", []):
            if not re.fullmatch("[a-z]{3,32}", term):
                raise ValueError("public_terms accepts simple lower-case public words")
        if "aspect" in r and (type(r["aspect"]) not in (float, int) or not 0.1 <= r["aspect"] <= 10):
            raise ValueError("aspect is the desired width divided by height")
        if not r.get("terms") and not r.get("cues") and not concepts:
            raise ValueError(f"{name}: supply domain terms or visual cues")
    return plan["roles"]


class Shards:
    """Use stable source paths as cache keys. Never use URLs supplied by a shard."""
    def __init__(self, cache, offline=False, refresh=False, timeout=8):
        self.cache = Path(cache)
        self.offline, self.refresh, self.timeout = offline, refresh, timeout
        self.log = {}
        self.data = {}

    def get(self, key):
        path = self.cache / key
        record = {"url": ROOT + key}
        try:
            cached = path.exists() and (self.offline or not self.refresh)
            if cached:
                with path.open("rb") as f:
                    raw = f.read(MAX_BYTES + 1)
            elif self.offline:
                raise ValueError("offline cache miss")
            else:
                with urlopen(ROOT + key, timeout=self.timeout) as f:
                    raw = f.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                raise ValueError("shard too large")
            data = json.loads(raw.decode("utf-8-sig"))
            field, typ = ("terms", dict) if key.startswith("terms/") else ("items", list)
            if not isinstance(data, dict) or not isinstance(data.get(field), typ):
                raise ValueError("unexpected gallery format")
            if key.startswith("topics/") and data.get("topic") != Path(key).stem:
                raise ValueError("wrong gallery topic")
            if not cached:
                path.parent.mkdir(exist_ok=True, parents=True)
                path.write_bytes(raw)
            record.update(status="cache" if cached else "fetched", count=len(data[field]))
        except (OSError, ValueError, HTTPException) as e:
            data = {}
            record.update(status="failed", reason=str(e)[:200])
        return key, data, record

    def load(self, keys):
        missing = sorted(set(keys) - self.log.keys())
        with ThreadPoolExecutor(max_workers=4) as workers:
            for key, data, record in workers.map(self.get, missing):
                self.log[key] = record
                self.data[key] = data


def initial(role, deep):
    keys = ["topics/" + t + ".json" for t in role.get("topics", [])]
    for pat in role["patterns"]:
        disc = "-disc-" + role["discipline"] if "discipline" in role else ""
        keys.append(f"facets/{SECT[pat]}{disc}-pat-{pat}.json")
    if deep:
        keys.extend("terms/" + t[:2] + ".json" for t in role.get("public_terms", []))
    return keys


def chunks(role, source, cap):
    # Prefer shared documents, then interleave terms so one word cannot starve others.
    lists = []
    for term in role.get("public_terms", []):
        shard = source.data.get("terms/" + term[:2] + ".json", {})
        if shard.get("chunk_size") != 200:
            continue
        docs = shard.get("terms", {}).get(term, [])
        if isinstance(docs, list):
            lists.append(list(dict.fromkeys(n for n in docs[:24] if type(n) is int and 0 <= n < 200000)))
    hits = Counter(n for group in zip_longest(*lists) for n in group if n is not None)
    best = {}
    for doc, n in hits.most_common():
        best.setdefault(doc // 200, {})[doc] = n
    return {f"docs/{i:02d}.json": set(best[i]) for i in list(best)[:cap]}


def words(s):
    return " " + " ".join(re.findall(r"[a-z0-9]+", str(s).casefold())) + " "


def matches(terms, content):
    return [t for t in dict.fromkeys(terms) if words(t).strip() and words(t) in content]


def score(row, role, origins):
    """Rank metadata. A high score is still only a reason to open the image."""
    pattern = row.get("pat")
    section = row.get("sec")
    if section not in {SECT[p] for p in role["patterns"]}:
        return
    title = words(row.get("title", ""))
    extra = words(row.get("cap") or "") + words(row.get("tags", []))
    if matches(role.get("avoid", []), title + extra):
        return
    terms = role.get("terms", []) + role.get("public_terms", [])
    tm = matches(terms, title)
    cm = [t for t in matches(terms, extra) if t not in tm]
    cues = matches(role.get("cues", []), title + extra)
    topical = sorted({Path(k).stem for k in origins if k.startswith("topics/")})
    pts = {}
    pts["structure"] = (36 - 4 * role["patterns"].index(pattern)
                        if pattern in role["patterns"] else 0)
    pts["cues"] = min(24, 8 * len(cues))
    # Reward distinct concepts together, not repeated synonyms for the same thing.
    groups = role.get("concepts", [])
    concepts = [matches(g, title + extra) for g in groups]
    coverage = sum(bool(c) for c in concepts)
    if groups:
        pts["concepts"] = round(30 * coverage / len(groups)) if coverage else -16
    pts["subject"] = min(26, 9 * len(tm) + 4 * len(cm) + min(8, 4 * len(topical)))
    pts["discipline"] = 5 if "discipline" in role and row.get("disc") == role["discipline"] else 0
    pts["aspect"] = 0
    try:
        if "aspect" in role and row["w"] > 0 and row["h"] > 0:
            distance = abs(math.log2((row["w"] / row["h"]) / role["aspect"]))
            pts["aspect"] = max(0, round(6 * (1 - distance)))
    except (KeyError, ValueError, TypeError, OverflowError, ZeroDivisionError):
        pass
    families = row.get("colors")
    colors = {x for x in families if isinstance(x, str)} if isinstance(families, list) else set()
    pts["color"] = min(3, len(set(role.get("colors", [])) & colors) * 2)
    if not (pts["structure"] or pts["cues"] or pts["subject"] or coverage):
        return
    structural = pts["structure"] or pts["cues"]
    fit = "mixed" if structural and (pts["subject"] or coverage) else (
        "structure-only" if structural else "topic-only")
    return dict(score=sum(pts.values()), breakdown=pts, fit=fit, matched_terms=tm+cm,
                matched_cues=cues, matched_topics=topical, matched_concepts=concepts)


def rank(role, keys, deep_keys, source, limit):
    records, origins = {}, {}
    for key in dict.fromkeys(keys + list(deep_keys)):
        for x in source.data.get(key, {}).get("items", []):
            if not isinstance(x, dict) or not isinstance(x.get("id"), str) or not x["id"]:
                continue
            if key in deep_keys and x.get("doc") not in deep_keys[key]:
                continue
            records.setdefault(x["id"], x)
            origins.setdefault(x["id"], []).append(key)
    scored = []
    for uid, row in records.items():
        reasons = score(row, role, origins[uid])
        if reasons:
            # Never allow upstream fields to assign a local path or a review status.
            item = {k: row.get(k) for k in (
                "id", "doi", "title", "fig", "page", "img", "hd", "pat", "sec", "disc",
                "j", "w", "h", "colors", "pal")}
            item.update(reasons, role=role["role"], source="cns-gallery",
                        shards=origins[uid], status="candidate")
            scored.append(item)
    seen, out = set(), []
    for item in sorted(scored, key=lambda x: (-x["score"], x["id"])):
        paper = str(item.get("doi") or item["id"]).lower()
        if paper not in seen:
            seen.add(paper)
            out.append(item)
        if len(out) == limit:
            break
    return out, len(records)


def retrieve(plan, source, limit=8, deep=False, max_chunks=3):
    roles = validate(plan)
    base = [initial(r, deep) for r in roles]
    source.load(k for group in base for k in group)
    details = [chunks(r, source, max_chunks) if deep else {} for r in roles]
    source.load(k for ds in details for k in ds)
    output, report = [], []
    for role, keys, ds in zip(roles, base, details):
        items, inspected = rank(role, keys, ds, source, limit)
        output.extend(items)
        report.append(dict(role=role["role"], need=role["need"], pool=inspected,
                           retrieved=len(items), mixed=sum(x["fit"] == "mixed" for x in items),
                           shards=list(dict.fromkeys(keys + list(ds)))))
    return {"schema": 1, "generated": datetime.now(timezone.utc).isoformat(),
            "roles": report, "requests": source.log, "items": output}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan", type=Path, nargs="?")
    p.add_argument("--out", type=Path, default=Path("candidates.json"))
    p.add_argument("--cache", type=Path, default=Path(".atlas-cache"))
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--refresh", action="store_true")
    mode.add_argument("--offline", action="store_true")
    p.add_argument("--deep", action="store_true", help="Use explicit public_terms prefixes and bounded doc chunks")
    p.add_argument("--chunks", type=int, default=3)
    p.add_argument("--limit", type=int, default=8, help="Candidates per role")
    p.add_argument("--timeout", type=float, default=8)
    p.add_argument("--catalog", action="store_true")
    a = p.parse_args()
    if a.catalog:
        print(json.dumps(dict(topics=sorted(TOPICS), disciplines=sorted(DISC), patterns=PAT), indent=2))
        return 0
    if not a.plan or not 1 <= a.limit <= 50 or not 1 <= a.chunks <= 8 or not 0 < a.timeout <= 60:
        p.error("Supply plan.json, limit 1–50, chunks 1–8 and a timeout of at most 60 seconds")
    if a.out.resolve() == a.plan.resolve():
        p.error("Keep the input plan separate from the output")
    try:
        plan = json.loads(a.plan.read_text(encoding="utf-8-sig"))
        doc = retrieve(plan, Shards(a.cache, a.offline, a.refresh, a.timeout), a.limit, a.deep, a.chunks)
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (ValueError, OSError) as e:
        p.error(str(e))
    for r in doc["roles"]:
        print(f"{r['role']}: {r['retrieved']} candidates, {r['mixed']} structure + topic, {r['pool']} in pool")
    failed = sum(v["status"] == "failed" for v in doc["requests"].values())
    print(f"{len(doc['requests'])} shards, {failed} unavailable. See {a.out}")
    return 0 if doc["items"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

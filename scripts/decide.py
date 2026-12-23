"""Bind a reviewer's observations to a specific board. No automated approval."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path


def template(board, digest):
    return {"board_sha256": digest, "decisions": [
        dict(code=item["code"], role=item["role"], decision="unseen",
             observed="", borrow="", avoid="")
        for item in board["items"] if item.get("plate_status") == "ready"
    ]}


def ledger(board, digest, choices):
    if choices.get("board_sha256") != digest:
        raise ValueError("Board changed. Review the new sheet before reusing codes.")
    available = {r["code"]: r for r in board["items"] if r.get("plate_status") == "ready"}
    needed = {r["role"] for r in board.get("roles", board["items"])}
    examined, accepted, decisions = set(), set(), []
    for note in choices["decisions"]:
        code, role, label = note["code"], note["role"], note["decision"]
        if code not in available or label not in ("unseen", "use", "reject"):
            raise ValueError("Unknown code or decision (use unseen, use, reject)")
        if label == "unseen":
            continue
        row = available[code]
        if not isinstance(role, str) or not role.strip() or (code, role) in examined:
            raise ValueError(f"{code}: supply one decision per target role")
        for key in (["observed", "avoid", "borrow"] if label == "use" else ["observed", "avoid"]):
            if not isinstance(note.get(key), str) or not note[key].strip():
                raise ValueError(f"{code}: describe {key}")
        examined.add((code, role))
        if label == "use":
            accepted.add(role)
        origin = {k: row.get(k) for k in ("id", "role", "source", "filename", "doi", "fig",
                                          "page", "resolved_url", "sha256", "pixel_sha256")}
        decisions.append(dict(note, origin=origin))
    return dict(board_sha256=digest, self_reported=True, decisions=decisions, roles=sorted(needed),
                reported_originals=len({code for code, _ in examined}),
                distinct_used=len({n["code"] for n in decisions if n["decision"] == "use"}),
                unfilled_roles=sorted(needed - accepted),
                availability=dict(Counter(x.get("status", "unknown") for x in board["items"])))


def checked(board_path, choices_path):
    raw = board_path.read_bytes()
    return ledger(json.loads(raw.decode("utf-8-sig")), sha256(raw).hexdigest(),
                  json.loads(choices_path.read_text(encoding="utf-8-sig")))


def combine(reports):
    """Keep codes local to their batch. Count repeated images only once."""
    boards, rows, needed, accepted, counts = [], [], set(), set(), Counter()
    for doc in reports:
        key = doc["board_sha256"]
        if key in boards:
            raise ValueError("Duplicate board. Combine its choices before reporting.")
        boards.append(key)
        needed.update(doc["roles"])
        counts.update(doc["availability"])
        for note in doc["decisions"]:
            rows.append(dict(note, board_sha256=key, batch=len(boards)))
            if note["decision"] == "use":
                accepted.add(note["role"])
    def identity(row):
        return row["origin"].get("pixel_sha256") or (row["batch"], row["code"])
    return dict(boards=boards, self_reported=True, decisions=rows, roles=sorted(needed),
                reported_originals=len({identity(r) for r in rows}),
                distinct_used=len({identity(r) for r in rows if r["decision"] == "use"}),
                unfilled_roles=sorted(needed - accepted), availability=dict(counts))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("board", type=Path)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--init", type=Path)
    mode.add_argument("--choices", type=Path)
    p.add_argument("--batch", type=Path, action="append", nargs=2, default=[],
                   metavar=("BOARD", "CHOICES"), help="also check this board and its choices")
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    if bool(a.choices) != bool(a.out) or (a.init and a.batch):
        p.error("Use --out with --choices only")
    try:
        if a.init:
            raw = a.board.read_bytes()
            doc, target = template(json.loads(raw.decode("utf-8-sig")), sha256(raw).hexdigest()), a.init
        else:
            doc = checked(a.board, a.choices)
            if a.batch:
                doc = combine([doc] + [checked(b, c) for b, c in a.batch])
            target = a.out
        inputs = [a.board, a.choices] + [x for pair in a.batch for x in pair]
        if target.resolve() in {x.resolve() for x in inputs if x is not None}:
            p.error("Use a separate output file")
        with target.open("x" if a.init else "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, indent=2)
            f.write("\n")
        print(target)
        if a.choices:
            print("Used:", doc["distinct_used"], "Unfilled:", ", ".join(doc["unfilled_roles"]) or "-")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        p.error(str(e))


if __name__ == "__main__":
    main()

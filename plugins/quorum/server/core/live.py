"""The session as it forms: the saved record the finished page draws, built from the reports that are in,
so each section looks exactly as it will once the session is saved."""
import copy
import json
import re

KEYS = ("POSITION", "REASONING", "CONFIDENCE", "SOURCES", "FROM YOUR NOTES", "OPEN QUESTIONS",
        "LANDSCAPE", "WORKS", "GAPS", "MAP", "REPORTED NUMBERS", "CONFIRMED", "FLAGGED")
HEAD = re.compile(r"^\s*[#*_\s]*(" + "|".join(KEYS) + r")[*_\s]*(?::[*_\s]*(.*)|$)")  # "MAP:", "**MAP:**" or a bare "**MAP**"
ART = re.compile(r"^(IDEA|CLOSEST PRIOR WORK|LINK|ALREADY DOES|DIFFERENT|VERDICT)(?:\s*\d+)?\s*:\s*(.*)$", re.I)
BULLET = re.compile(r"^([-*•]|\d+[.)])\s+")


def parts(text: str) -> dict:
    """A report split at its headings; what comes before the first one is under "_"."""
    out, key = {}, "_"
    for line in str(text or "").split("\n"):
        m = HEAD.match(line)
        if m:
            key = m.group(1)
            out[key] = m.group(2) or ""
        else:
            out[key] = out.get(key, "") + "\n" + line
    return {k: v.strip() for k, v in out.items()}


def items(text: str):
    """A block with bullets as a list (an opening line its first item, wrapped lines joined); anything else as its text."""
    lines = [x.strip() for x in str(text or "").split("\n") if x.strip()]
    if not any(BULLET.match(x) for x in lines):
        return str(text or "").strip()
    out = []
    for line in lines:
        if BULLET.match(line) or not out:
            out.append(BULLET.sub("", line))
        else:
            out[-1] += " " + line
    return out


def works(text: str) -> list:
    """Lexi's WORKS lines: citation | link | what it did | verified."""
    out = []
    for line in str(text or "").split("\n"):
        cells = [c.strip() for c in BULLET.sub("", line.strip()).split("|")]
        if len(cells) >= 2 and cells[0]:
            out.append({"citation": cells[0], "link": cells[1], "what_it_did": cells[2] if len(cells) > 2 else "",
                        "verified": len(cells) > 3 and cells[3].lower().startswith("verified")})
    return out


def _json(text: str):
    text = str(text or "")
    try:
        found = json.loads(text[text.index("{"):text.rindex("}") + 1])
    except ValueError:
        return None
    return found if isinstance(found, dict) else None


def prior_art(text: str) -> list:
    out, cur, key = [], None, ""
    for line in str(text or "").split("\n"):
        m = ART.match(BULLET.sub("", line.strip()).replace("**", ""))
        if m:
            key = m.group(1).upper()
            if key == "IDEA":
                cur = {}
                out.append(cur)
            if cur is not None:
                cur[key] = m.group(2)
        elif cur is not None and key and line.strip() and not re.match(r"^-{3,}$", line.strip()):
            cur[key] += "\n" + line.strip()
    joined = lambda v: "; ".join(v) if isinstance(v, list) else v
    return [{"idea": c.get("IDEA", "").strip(), "closest_prior_work": joined(items(c.get("CLOSEST PRIOR WORK", ""))),
             "link": c.get("LINK", "").strip(), "overlap": joined(items(c.get("ALREADY DOES", ""))),
             "difference": joined(items(c.get("DIFFERENT", ""))), "verdict": c.get("VERDICT", "").strip()} for c in out]


def record(events: list, base: dict = None) -> dict:
    """The saved record so far (base), with the reports in these events added the way the Orchestrator saves them."""
    rec = copy.deepcopy(base or {})
    rounds, cur = list(rec.get("rounds") or []), None
    for e in events:
        if e.get("k") != "agent" or e.get("state") != "done" or e.get("failed") or not str(e.get("text") or "").strip():
            continue
        who, text, stage = str(e.get("who", "")).capitalize(), e["text"], e.get("stage")
        if stage == "literature":
            p = parts(text)
            rec["literature"] = {"landscape": p.get("LANDSCAPE") or p.get("_", ""), "gaps": items(p.get("GAPS", "")), "works": works(p.get("WORKS", ""))}
            graph = _json(p.get("MAP"))
            if graph:
                rec["knowledge_graph"] = graph
        elif stage in ("takes", "discussion", "review"):
            if cur is None or (stage == "takes" and cur["discussion"]):  # takes after a discussion open a new round
                cur = {"n": len(rounds) + 1, "takes": [], "discussion": []}
                rounds.append(cur)
            if stage == "takes":
                p = parts(text)
                cur["takes"].append({"persona": who, "position": p.get("POSITION") or p.get("_", ""), "reasoning": p.get("REASONING", ""),
                                     "confidence": (p.get("CONFIDENCE") or "").split("\n")[0], "sources": items(p.get("SOURCES", "")),
                                     "notes_used": items(p.get("FROM YOUR NOTES", "")), "open_questions": items(p.get("OPEN QUESTIONS", ""))})
            else:
                cur["discussion"].append({"persona": who, "text": text})
        elif stage == "checks" and who == "Lexi":
            rec["prior_art"] = prior_art(text) or rec.get("prior_art")
        elif stage == "checks":
            p = parts(text)
            rec["fact_check"] = {"verified": items(p.get("CONFIRMED", "")), "flagged": items(p.get("FLAGGED", ""))}
        elif stage == "plan":
            rec["benchmark_plan"] = _json(text) or rec.get("benchmark_plan")
    if rounds:
        rec["rounds"] = rounds
    return rec

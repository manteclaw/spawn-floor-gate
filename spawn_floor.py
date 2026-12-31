#!/usr/bin/env python3
"""Spawn-floor gate: refuse subagent spawns that don't clear a cost floor.

Rule: no spawn estimated under the floor (default ~15 min) unless a named
exception applies. `parallel` requires --items "a;b;c" naming >=2 genuinely
parallel items and --count matching; other exceptions (long, context,
money, browser, operator) require --note naming the reason. An unnamed
exception is blocked. Every decision is appended to an audit log.

Usage:
  spawn_floor.py check --est-min 20
  spawn_floor.py check --est-min 5 --exception parallel --items "x;y" --count 2
  spawn_floor.py check --est-min 5 --exception money --note "claim cycle"
  spawn_floor.py audit [--days 7]
Exit 0 = allowed, 10 = blocked. Log: $SPAWN_FLOOR_LOG or
./spawn-floor-log.jsonl. Floor: --floor-min or $SPAWN_FLOOR_MIN.
"""
import argparse, collections, datetime, json, os, sys, uuid

LOG = os.environ.get("SPAWN_FLOOR_LOG") or "spawn-floor-log.jsonl"
EXCEPTIONS = {"parallel", "long", "context", "money", "browser", "operator"}

def verdict(est, exc, items, count, note, floor=15):
    if est >= floor and not exc:
        return True, ""
    if exc and exc not in EXCEPTIONS:
        return False, f"unknown exception {exc!r}"
    if exc == "parallel":
        named = [i.strip() for i in (items or "").split(";") if i.strip()]
        if len(named) < 2:
            return False, "parallel needs --items naming >=2 items (semicolon-separated)"
        if count != len(named):
            return False, f"--count {count} != named items {len(named)}"
        return True, ""
    if exc:
        if len((note or "").strip()) < 4:
            return False, f"{exc} exception needs --note naming the reason"
        return True, ""
    return False, f"<{floor:g}min no exception: do it direct or batch it"

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    s = p.add_subparsers(dest="cmd", required=True)
    c = s.add_parser("check")
    c.add_argument("--est-min", type=float, required=True)
    c.add_argument("--exception", default="")
    c.add_argument("--count", type=int, default=1)
    c.add_argument("--note", default="")
    c.add_argument("--items", default="")
    c.add_argument("--floor-min", type=float,
                   default=float(os.environ.get("SPAWN_FLOOR_MIN", 15)))
    a = s.add_parser("audit"); a.add_argument("--days", type=int, default=7)
    x = p.parse_args(argv); today = datetime.date.today()
    if x.cmd == "check":
        ok, why = verdict(x.est_min, x.exception, x.items, x.count, x.note,
                          x.floor_min)
        d = os.path.dirname(os.path.abspath(LOG)); os.makedirs(d, exist_ok=True)
        sid = uuid.uuid4().hex[:12]
        with open(LOG, "a") as f:
            f.write(json.dumps({
                "spawn_id": sid, "date": str(today), "est_min": x.est_min,
                "exception": x.exception or None, "count": x.count, "ok": ok,
                "note": x.note[:120],
                "items": [i.strip() for i in x.items.split(";") if i.strip()][:8],
                "blocked_reason": why or None}) + "\n")
        print(f"OK spawn spawn_id={sid}" if ok else f"BLOCKED {why}")
        return 0 if ok else 10
    rows = []
    if os.path.exists(LOG):
        for line in open(LOG):
            try: r = json.loads(line)
            except Exception: continue
            if (today - datetime.date.fromisoformat(r["date"])).days < x.days:
                rows.append(r)
    exc = collections.Counter(r["exception"] for r in rows if r.get("exception"))
    print(f"spawn-floor {x.days}d: decisions={len(rows)} "
          f"spawns={sum(r.get('count', 1) for r in rows if r.get('ok'))} "
          f"blocked={sum(1 for r in rows if not r.get('ok'))} "
          f"exceptions={sum(exc.values())} by_exception={dict(exc)}")
    return 0

if __name__ == "__main__":
    sys.exit(main())

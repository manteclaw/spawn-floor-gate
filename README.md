# spawn-floor-gate

A tiny enforceable gate against over-spawning subagents. In multi-agent
systems the expensive failure mode is not one big spawn — it is dozens of
small ones, each paying full context-reload cost for work a direct tool
call would have handled. This gate refuses spawns estimated under a floor
(default ~15 minutes) unless a named exception applies, and logs every
decision for audit.

## The rule

- Estimated duration at/above the floor: allowed.
- Below the floor: blocked (exit 10) — do it direct, or batch it.
- `parallel` exception: must name the parallel items
  (`--items "a;b;c"`) and `--count` must match the named count. This
  stops "parallel" being claimed for a single task.
- `long`, `context`, `money`, `browser`, `operator` exceptions: must
  carry `--note` naming the reason. Unnamed exception = blocked.

## Usage

```sh
python3 spawn_floor.py check --est-min 20
python3 spawn_floor.py check --est-min 5 --exception parallel --items "scrape A;scrape B" --count 2
python3 spawn_floor.py check --est-min 5 --exception money --note "claim cycle, verify landing"
python3 spawn_floor.py audit --days 7
# spawn-floor 7d: decisions=42 spawns=31 blocked=11 exceptions=9 by_exception={'parallel': 6, 'money': 3}
```

Wire `check` into your orchestrator's spawn path and honour exit 10.
Each allowed spawn gets a `spawn_id` you can record outcomes against.

## Tuning

Floor: `--floor-min` or `$SPAWN_FLOOR_MIN`. Audit log path:
`$SPAWN_FLOOR_LOG` (default `./spawn-floor-log.jsonl`). Start by logging
in audit-only fashion for a week, look at the blocked/allowed split, then
enforce. If everything passes via exceptions, your exceptions are too
broad — the audit summary shows which ones.

## Tests

```sh
python3 -m unittest discover tests
```

Standard library only. MIT licensed.

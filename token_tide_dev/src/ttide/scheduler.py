from datetime import datetime, timedelta
from typing import NamedTuple

from .models import Decision, Observation

FIVE_HOURS = 5 * 3600
WEEK = 7 * 86400


class Slot(NamedTuple):
    start: int
    hold: int
    target: int
    label: str


def calendar(config, now, provider="all"):
    """Resolve local wall-clock targets, then do window arithmetic in elapsed seconds."""
    day = datetime.fromtimestamp(now).date()
    slots = []
    warnings = set()
    targets = [target for target in config.targets if target.provider == provider]
    if not targets:
        targets = [target for target in config.targets if target.provider == "all"]
    targets.sort(key=lambda target: target.time)
    for offset in range(-2, 10):
        for target in targets:
            at = datetime.combine(day + timedelta(days=offset), target.time)
            start = int(at.timestamp()) + target.desired_remaining - FIVE_HOURS
            if slots and start < slots[-1].start + FIVE_HOURS:
                warnings.add(
                    f"{at:%H:%M} conflicts with the earlier target {slots[-1].label}."
                )
                continue
            slots.append(
                Slot(
                    start,
                    start - target.hold_before,
                    int(at.timestamp()),
                    at.strftime("%H:%M"),
                )
            )
    return slots, sorted(warnings)


def due_time(config, slots, earliest):
    for slot in slots:
        if slot.start <= earliest <= slot.target:
            return earliest
        if earliest < slot.start:
            if earliest >= slot.hold or not config.retrigger_5h_on_expiry:
                return slot.start
            break
    return earliest if config.retrigger_5h_on_expiry else None


def decide(provider, group, config, slots, state, now):
    if any(b.reset_time is None and b.remaining_fraction < 1 for b in group.buckets):
        if not group.model:
            return Decision(action="no matching model")
        # A used bucket without a reset timestamp may still be in an active window.
        return decision("observe", now + config.poll_interval_minutes * 60)

    times = {}
    observe = False
    exhausted_until = now
    for bucket in group.buckets:
        key = f"{provider}/{bucket.id}"
        reset = int(bucket.reset_time.timestamp()) if bucket.reset_time else 0
        prev = state.observations.get(key)
        until = prev.triggered_until if prev else 0
        fresh = reset <= now or bucket.remaining_fraction == 1
        if provider == "codex" and fresh and reset > now:
            if prev is None:
                fresh = False
                observe = True
            else:
                fresh = reset > prev.reset or prev.reset <= now
        if prev and bucket.remaining_fraction == 1 and prev.remaining < 1:
            fresh = True
            until = 0
        if bucket.remaining_fraction < 1 and reset > now:
            until = 0  # Provider now confirms a running window.
        state.observations[key] = Observation(
            reset=reset, remaining=bucket.remaining_fraction, triggered_until=until
        )
        times[bucket.window] = max(until, now if fresh else reset)
        if bucket.remaining_fraction == 0:
            exhausted_until = max(exhausted_until, reset)
    earliest = max(now, exhausted_until)
    if "5h" in times:
        due = due_time(config, slots, max(earliest, times["5h"]))
        # A fresh weekly window may be started during an already active 5h cycle.
        if config.retrigger_weekly_immediately and "weekly" in times:
            weekly_due = max(earliest, times["weekly"])
            if weekly_due < times["5h"] and not observe:
                due = min(due, weekly_due) if due is not None else weekly_due
    else:
        due = (
            max(earliest, times["weekly"])
            if config.retrigger_weekly_immediately
            else None
        )
    if not group.model:
        return Decision(action="no matching model")
    if observe and (due is None or due > now):
        recheck = now + config.poll_interval_minutes * 60
        return decision("observe", min(recheck, due) if due else recheck)
    if due is None:
        return Decision(action="disabled")
    return decision("trigger" if due <= now else "wait", due)


def decision(action, timestamp):
    return Decision(
        action=action, next_check=datetime.fromtimestamp(timestamp).astimezone()
    )

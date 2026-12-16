"""FocusForge core: pomodoro sessions, history, streaks, daily stats (offline-first)."""
import json, time
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

PRESETS = {"pomodoro": 25, "short": 15, "deep": 50, "sprint": 10}

class FocusLog:
    """Persisted focus sessions. A session counts toward a day when completed."""
    def __init__(self, path):
        self.path = Path(path); self.sessions = []
        if self.path.exists():
            self.sessions = json.loads(self.path.read_text(encoding="utf-8"))
    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.sessions, indent=2), encoding="utf-8")
    def record(self, minutes, label="", completed=True, when=None):
        if minutes <= 0: raise ValueError("Session minutes must be positive")
        s = {"minutes": minutes, "label": label.strip(), "completed": bool(completed),
             "date": (when or date.today()).isoformat(), "recorded_at": time.time()}
        self.sessions.append(s); self._save(); return s
    def daily_minutes(self):
        totals = defaultdict(int)
        for s in self.sessions:
            if s["completed"]: totals[s["date"]] += s["minutes"]
        return dict(totals)
    def stats(self, today=None):
        today = today or date.today()
        daily = self.daily_minutes()
        streak, day = 0, today
        if daily.get(day.isoformat(), 0) == 0: day -= timedelta(days=1)
        while daily.get(day.isoformat(), 0) > 0:
            streak += 1; day -= timedelta(days=1)
        week = sum(daily.get((today - timedelta(days=i)).isoformat(), 0) for i in range(7))
        done = [s for s in self.sessions if s["completed"]]
        return {"today_minutes": daily.get(today.isoformat(), 0),
                "week_minutes": week, "streak_days": streak,
                "total_sessions": len(done),
                "total_minutes": sum(s["minutes"] for s in done)}
    def history(self, limit=20):
        return list(reversed(self.sessions[-limit:]))

class Timer:
    """Countdown state machine; the GUI/CLI drive it with tick()."""
    def __init__(self, minutes):
        if minutes <= 0: raise ValueError("Timer minutes must be positive")
        self.total_seconds = minutes * 60; self.remaining = self.total_seconds
        self.running = False
    @property
    def finished(self): return self.remaining <= 0
    @property
    def display(self):
        m, s = divmod(max(self.remaining, 0), 60); return f"{m:02d}:{s:02d}"
    def start(self): self.running = True
    def pause(self): self.running = False
    def tick(self, seconds=1):
        if self.running and not self.finished:
            self.remaining -= seconds
            if self.finished: self.running = False
        return self.finished

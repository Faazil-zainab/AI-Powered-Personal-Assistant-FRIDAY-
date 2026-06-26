"""scheduler.py
Simple local scheduler helpers for FRIDAY.
"""

import threading
import time
from datetime import datetime, timedelta


class SimpleScheduler:
    """Run callback functions at specific local datetimes in background."""

    def __init__(self, poll_seconds: int = 1):
        self.poll_seconds = max(1, poll_seconds)
        self._jobs = []
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread = None

    def add_job(self, run_at: datetime, callback, *args, **kwargs):
        """Add a one-time job."""
        with self._lock:
            job_id = len(self._jobs) + 1
            self._jobs.append(
                {
                    "id": job_id,
                    "run_at": run_at,
                    "callback": callback,
                    "args": args,
                    "kwargs": kwargs,
                    "done": False,
                }
            )
            return job_id

    def run_after_seconds(self, seconds: int, callback, *args, **kwargs):
        """Schedule a callback after N seconds and return job id."""
        delay = max(1, int(seconds))
        run_at = datetime.now() + timedelta(seconds=delay)
        return self.add_job(run_at, callback, *args, **kwargs)

    def pending_jobs_count(self) -> int:
        """Return number of pending jobs."""
        with self._lock:
            return sum(1 for job in self._jobs if not job["done"])

    def start(self):
        """Start scheduler loop in daemon thread."""
        if self._thread and self._thread.is_alive():
            return

        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        """Stop scheduler loop."""
        self._stop.set()

    def _loop(self):
        while not self._stop.is_set():
            now = datetime.now()

            with self._lock:
                for job in self._jobs:
                    if job["done"]:
                        continue
                    if now >= job["run_at"]:
                        try:
                            job["callback"](*job["args"], **job["kwargs"])
                        finally:
                            job["done"] = True

            time.sleep(self.poll_seconds)


_GLOBAL_SCHEDULER = SimpleScheduler(poll_seconds=1)


def get_scheduler() -> SimpleScheduler:
    """Return started singleton scheduler instance."""
    _GLOBAL_SCHEDULER.start()
    return _GLOBAL_SCHEDULER

"""Rate limiter: a simple in-memory counter. No extra library.

Two rules, both over the same sliding window (for example 60 seconds):
  - each IP may make at most `per_ip` requests
  - all IPs together may make at most `global_limit` requests

Only requests that are let through are counted. An IP whose request times
have all expired is removed, so memory cannot grow forever.

The counter lives in this process only. It resets when the server restarts.
"""

import time
from collections import deque


class RateLimiter:
    def __init__(self, per_ip, global_limit, window_seconds, clock=time.monotonic):
        self.per_ip = per_ip
        self.global_limit = global_limit
        self.window = window_seconds
        self.clock = clock  # a test can pass its own clock
        self._by_ip = {}        # ip -> deque of request times
        self._everyone = deque()  # request times from all IPs

    def _forget_old(self, now):
        """Drop request times older than the window, and empty IPs."""
        cutoff = now - self.window
        while self._everyone and self._everyone[0] <= cutoff:
            self._everyone.popleft()
        for ip in list(self._by_ip):
            times = self._by_ip[ip]
            while times and times[0] <= cutoff:
                times.popleft()
            if not times:
                del self._by_ip[ip]

    def allow(self, ip):
        """True if this request may go ahead. Counts it if so."""
        now = self.clock()
        self._forget_old(now)

        if len(self._everyone) >= self.global_limit:
            return False
        if len(self._by_ip.get(ip, ())) >= self.per_ip:
            return False

        self._everyone.append(now)
        self._by_ip.setdefault(ip, deque()).append(now)
        return True

    def tracked_ips(self):
        """How many IPs are being remembered right now (for tests)."""
        return len(self._by_ip)

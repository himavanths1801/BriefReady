from rate_limit import RateLimiter


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def make(per_ip=10, global_limit=60, window=60):
    clock = Clock()
    return RateLimiter(per_ip, global_limit, window, clock=clock), clock


def test_eleventh_request_from_one_ip_is_refused():
    limiter, _ = make()
    assert all(limiter.allow("1.1.1.1") for _ in range(10))
    assert limiter.allow("1.1.1.1") is False


def test_other_ips_are_counted_separately():
    limiter, _ = make()
    for _ in range(10):
        limiter.allow("1.1.1.1")
    assert limiter.allow("2.2.2.2") is True


def test_window_slides():
    limiter, clock = make()
    for _ in range(10):
        limiter.allow("1.1.1.1")
    clock.now += 59
    assert limiter.allow("1.1.1.1") is False
    clock.now += 2
    assert limiter.allow("1.1.1.1") is True


def test_global_limit_applies_across_ips():
    limiter, _ = make()
    assert all(limiter.allow(f"10.0.0.{i}") for i in range(60))
    assert limiter.allow("10.0.1.1") is False


def test_global_limit_frees_up_after_the_window():
    limiter, clock = make()
    for i in range(60):
        limiter.allow(f"10.0.0.{i}")
    clock.now += 61
    assert limiter.allow("10.0.1.1") is True


def test_refused_requests_are_not_counted():
    limiter, clock = make(per_ip=2, global_limit=5)
    limiter.allow("a")
    limiter.allow("a")
    for _ in range(20):
        assert limiter.allow("a") is False
    # the 20 refused requests did not use up the global limit
    assert limiter.allow("b") and limiter.allow("c") and limiter.allow("d")


def test_ips_with_only_expired_times_are_removed():
    limiter, clock = make()
    for i in range(30):
        limiter.allow(f"10.0.0.{i}")
    assert limiter.tracked_ips() == 30
    clock.now += 61
    limiter.allow("9.9.9.9")
    assert limiter.tracked_ips() == 1


def test_ip_stays_while_it_has_a_recent_request():
    limiter, clock = make()
    limiter.allow("old")
    clock.now += 40
    limiter.allow("recent")
    clock.now += 30
    limiter.allow("new")
    assert limiter.tracked_ips() == 2  # "old" expired; "recent" and "new" stay

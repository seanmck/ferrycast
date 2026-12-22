"""Requests that arrive together, which is how a shared link and every crawler arrive.

FastAPI runs a sync dependency's setup, the endpoint and the dependency's teardown as three
separate trips through a thread pool. One request at a time they nearly always land on the
same idle thread, so the suite passed for months while production answered bursts with 500s.
"""

from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from ferrycast.db import connect
from ferrycast.web.app import create_app


def test_a_web_connection_survives_changing_threads(config, conn):
    """The handover itself, without relying on the pool to be unlucky."""
    shared = connect(config.db_path, create=False, check_same_thread=False)
    failures: list[Exception] = []

    def elsewhere():
        try:
            shared.execute("SELECT 1").fetchone()
            shared.close()
        except Exception as exc:  # noqa: BLE001 - whatever it was, the test wants to see it
            failures.append(exc)

    worker = threading.Thread(target=elsewhere)
    worker.start()
    worker.join()

    assert failures == []


def test_a_burst_of_requests_is_answered(config, conn):
    # Raised rather than returned: a connection that fails on *close* does so after the 200
    # has gone out, so the status code alone would miss half of it.
    with TestClient(create_app(str(config.source_path))) as client:
        with ThreadPoolExecutor(max_workers=16) as pool:
            codes = list(pool.map(lambda _: client.get("/api/health").status_code, range(120)))

    assert set(codes) == {200}

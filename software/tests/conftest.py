import os
import pathlib
import sys
import time

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
os.environ["COCKTAIL_SIM"] = "1"


# The real machine boots with the bar CLOSED (paused). Almost every existing test assumes an open bar, so tests get the
# bar opened right after start unless they opt out with @pytest.mark.boot_closed (tests/test_boot_closed.py).
def pytest_configure(config):
    config.addinivalue_line("markers", "boot_closed: leave the bar closed on boot (the real default)")


@pytest.fixture(autouse=True)
def _open_bar_for_tests(request, monkeypatch):
    if request.node.get_closest_marker("boot_closed"):
        yield
        return
    from cocktail.machine import Machine
    orig = Machine.start

    def start(self):
        orig(self)
        self.set_paused(False)
    monkeypatch.setattr(Machine, "start", start)
    yield


@pytest.fixture
def app_client(tmp_path):
    from fastapi.testclient import TestClient
    from cocktail.app import create_app
    app = create_app(db_path=str(tmp_path / "t.db"),
                     overrides={"sim_speed": 50.0, "admin_pin": "1234", "glass_settle_s": 0.5})
    with TestClient(app) as c:
        yield c


def wait_for(fn, timeout=15.0, step=0.05):
    t0 = time.time()
    while time.time() - t0 < timeout:
        v = fn()
        if v:
            return v
        time.sleep(step)
    raise AssertionError("timed out waiting for condition")

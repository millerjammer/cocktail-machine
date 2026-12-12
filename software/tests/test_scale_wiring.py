"""The S and N HX711s are wired crosswise: pins are swapped in config (stations stay put) and the per-position
calibration / tare / empty-puck settings move with the load cell, once."""
import json

from cocktail.config import load_config
from cocktail.machine import Machine

ADMIN = {"X-Admin-Pin": "1234"}


class FakeStore:
    def __init__(self, d=None):
        self.d = {k: json.dumps(v) for k, v in (d or {}).items()}

    def get_setting(self, k, default=None):
        return json.loads(self.d[k]) if k in self.d else default

    def set_setting(self, k, v):
        self.d[k] = json.dumps(v)

    def del_setting(self, k):
        self.d.pop(k, None)


def test_stations_unchanged_and_hx711_pins_swapped_in_config():
    cfg = load_config()
    assert cfg["carousel"]["stations"] == {"load": 0, "pour": 3, "mix": 4}
    sc = {int(s["pos"]): s for s in cfg["hardware"]["scales"]}
    assert (sc[0]["dout_gpio"], sc[0]["sck_gpio"]) == (20, 21)          # under S (load / pickup)
    assert (sc[3]["dout_gpio"], sc[3]["sck_gpio"]) == (5, 6)            # under N (pour)


def test_admin_shows_pins_and_roles(app_client):
    rows = {r["pos"]: r for r in app_client.get("/api/admin/scales", headers=ADMIN).json()}
    assert rows[0]["role"] == "load" and rows[0]["pins"] == {"dout": 20, "sck": 21}
    assert rows[3]["role"] == "pour" and rows[3]["pins"] == {"dout": 5, "sck": 6}


def test_calibration_moves_with_the_load_cell_once():
    st = FakeStore({"scale0_factor": 111.0, "scale0_offset": 1000, "scale3_factor": 333.0, "puck_g_by_pos": {"0": 50.0, "4": 7.0}})
    Machine._migrate_scale_wiring_swap(st)
    assert st.get_setting("scale0_factor") == 333.0 and st.get_setting("scale3_factor") == 111.0
    assert st.get_setting("scale0_offset") is None and st.get_setting("scale3_offset") == 1000
    assert st.get_setting("puck_g_by_pos") == {"3": 50.0, "4": 7.0}
    Machine._migrate_scale_wiring_swap(st)                             # idempotent: second start does nothing
    assert st.get_setting("scale0_factor") == 333.0 and st.get_setting("puck_g_by_pos") == {"3": 50.0, "4": 7.0}

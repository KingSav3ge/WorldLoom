# F-7 / Q-4: an engine update starts the new host on a second port, switches the proxy, then stops the old one,
# with zero failed requests; a host that fails its start leaves the old host serving.
import json
import subprocess
import sys
from pathlib import Path


def test_zero_downtime_switch_and_failed_trial():
    out = subprocess.run([sys.executable, str(Path(__file__).with_name("engine_swap_scenarios.py"))],
                         capture_output=True, text=True, timeout=280)
    res = json.loads(out.stdout.strip().splitlines()[-1])
    assert res["started"] and res["start_port"] == 8865
    g = res["good"]
    assert g["switched"] and g["port"] == 8866 and g["saved_port"] == "8866"
    assert g["new_serves"] and g["old_stopped"]
    assert g["failed"] == [] and g["ok"] > 0 and g["ports"] == [8865, 8866]
    b = res["broken"]
    assert b["switched"] is False and b["port"] == 8866 and b["old_serves"] and b["trial_stopped"]
    assert b["status"] == "failed" and b["failed"] == [] and b["ports"] == [8866]

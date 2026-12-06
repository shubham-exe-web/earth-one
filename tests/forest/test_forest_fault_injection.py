from __future__ import annotations

from earth_one.forest.fault_injection import run_fault_scenario, FaultType


def test_fault_optical_cloud_burst():
    res = run_fault_scenario(FaultType.OPTICAL_CLOUD_BURST)
    assert res.graceful_handling is True
    assert res.pipeline_stalled is False


def test_fault_missing_sar():
    res = run_fault_scenario(FaultType.MISSING_SAR)
    assert res.graceful_handling is True
    assert res.pipeline_stalled is False


def test_fault_corrupted_qa():
    res = run_fault_scenario(FaultType.CORRUPTED_QA)
    assert res.graceful_handling is True
    assert res.false_alarms_triggered is False


def test_fault_alert_duplication():
    res = run_fault_scenario(FaultType.ALERT_DUPLICATION)
    assert res.graceful_handling is True
    assert res.pipeline_stalled is False

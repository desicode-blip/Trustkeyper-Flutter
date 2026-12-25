"""Exercise the production diagnostic with fake HTTP only."""
import importlib.util
from pathlib import Path
from unittest.mock import Mock

import pytest


@pytest.mark.parametrize("status, body, expected, calls", [
    (200, b'{"entity":"collection","items":[{"id":"private-test-data"}]}', True, 2),
    (200, b'{"entity":"other","items":[]}', False, 1),
    (302, b'private-test-data', False, 1),
    (403, b'private-test-data', False, 1),
])
def test_read_only_probe(monkeypatch, capsys, status, body, expected, calls):
    source = Path(__file__).resolve().parents[3] / "scripts/razorpay-live-read.py"
    spec = importlib.util.spec_from_file_location("probe", source)
    probe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(probe)
    monkeypatch.setenv("RAZORPAY_LIVE_KEY_ID", "rzp_live_synthetic")
    monkeypatch.setenv("RAZORPAY_LIVE_KEY_SECRET", "fake-input-for-test")
    constructor = Mock()
    connection = constructor.return_value
    response = connection.getresponse.return_value
    response.status = status
    response.read.return_value = body
    monkeypatch.setattr(probe.http.client, "HTTPSConnection", constructor)
    assert probe.check_reads(None) is expected
    assert constructor.call_count == connection.close.call_count == calls
    assert all(call.args == ("api.razorpay.com",) for call in constructor.call_args_list)
    assert [call.args for call in connection.request.call_args_list] == [
        ("GET", "/v1/orders?count=1&skip=0"), ("GET", "/v1/transfers?count=1&skip=0")
    ][:calls]
    captured = capsys.readouterr()
    assert not captured.err
    assert captured.out.splitlines() == [
        f"Live read {path} {status}" for path in ("orders", "transfers")[:calls]
    ]

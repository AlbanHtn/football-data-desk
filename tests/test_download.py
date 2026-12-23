import httpx
import pytest

from football_desk import download as module


def client(answers, calls):
    def handler(request):
        calls.append(request.url.path)
        return answers.pop(0)

    return httpx.Client(transport=httpx.MockTransport(handler))


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch):
    monkeypatch.setattr(module.time, "sleep", lambda _: None)


def test_a_file_already_there_is_not_fetched_again(tmp_path):
    calls, log = [], tmp_path / "manifest.jsonl"
    source = client([httpx.Response(200, json=[1])], calls)
    assert module.store(source, tmp_path, "events/1.json", log)
    assert not module.store(source, tmp_path, "events/1.json", log)
    assert len(calls) == 1
    assert module.read_raw(tmp_path, "events/1.json") == [1]


def test_a_server_error_is_retried(tmp_path):
    calls = []
    source = client([httpx.Response(503), httpx.Response(200, json=[])], calls)
    module.store(source, tmp_path, "events/1.json", tmp_path / "manifest.jsonl")
    assert len(calls) == 2


def test_a_truncated_file_is_never_kept(tmp_path):
    source = client([httpx.Response(200, content=b'[{"id": 1')], [])
    with pytest.raises(ValueError):
        module.store(source, tmp_path, "events/1.json", tmp_path / "manifest.jsonl")
    assert not module.local_path(tmp_path, "events/1.json").exists()

import csv
from types import SimpleNamespace

import batch_prompts as bp


class FakeClient:
    """Stands in for the OpenAI client so tests run without an API key."""

    def __init__(self, fail_times=0):
        self.calls = 0
        self.fail_times = fail_times
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, model, temperature, messages):
        self.calls += 1
        if self.calls <= self.fail_times:
            raise RuntimeError("rate limited")
        text = "echo: " + messages[-1]["content"]
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=text))])


def test_load_inputs_skips_blanks_and_comments(tmp_path):
    f = tmp_path / "in.txt"
    f.write_text("# comment\n\nfirst\n  second  \n")
    assert bp.load_inputs(f) == ["first", "second"]


def test_build_prompt():
    assert bp.build_prompt("Ticket: {input}!", "VPN down") == "Ticket: VPN down!"


def test_ask_retries_then_succeeds(monkeypatch):
    monkeypatch.setattr(bp.time, "sleep", lambda s: None)
    client = FakeClient(fail_times=2)
    assert bp.ask(client, "m", "sys", "hi") == "echo: hi"
    assert client.calls == 3


def test_ask_gives_up_after_retries(monkeypatch):
    monkeypatch.setattr(bp.time, "sleep", lambda s: None)
    client = FakeClient(fail_times=5)
    assert bp.ask(client, "m", "sys", "hi", retries=2).startswith("ERROR")


def test_run_writes_csv(tmp_path):
    out = tmp_path / "out" / "r.csv"
    bp.run(["a", "b"], "Q: {input}", "sys", "m", FakeClient(), out)
    rows = list(csv.reader(out.open()))
    assert rows[0] == ["#", "input", "response"]
    assert rows[1] == ["1", "a", "echo: Q: a"]
    assert len(rows) == 3

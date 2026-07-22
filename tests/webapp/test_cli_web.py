from samm_tool import cli


class _DummyApp:
    def __init__(self):
        self.run_kwargs = None

    def run(self, **kwargs):
        self.run_kwargs = kwargs


def test_web_command_creates_and_runs_the_app(monkeypatch):
    dummy = _DummyApp()
    monkeypatch.setattr("samm_tool.webapp.create_app", lambda **kwargs: dummy)

    parser = cli.build_parser()
    args = parser.parse_args(["web", "--host", "0.0.0.0", "--port", "8080"])
    args.func(args)

    assert dummy.run_kwargs == {"host": "0.0.0.0", "port": 8080, "debug": False}

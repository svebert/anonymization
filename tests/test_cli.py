from argparse import Namespace

import pytest

from anonymization import cli


def test_main_exits_non_zero_for_unknown_engine(monkeypatch) -> None:
    monkeypatch.setattr(
        cli,
        "_parse_args",
        lambda: Namespace(
            texts=10,
            json=False,
            gpu="auto",
            engine="missing",
            text=None,
            textfile_in=None,
            textfile_out=None,
            benchmark_resultfile=None,
        ),
    )
    monkeypatch.setattr(cli, "probe_engines", lambda: [])
    monkeypatch.setattr(cli, "build_available_engines", lambda gpu_mode: [])

    with pytest.raises(SystemExit) as exc:
        cli.main()

    assert exc.value.code == "Keine verfügbare Engine mit Namen 'missing'."

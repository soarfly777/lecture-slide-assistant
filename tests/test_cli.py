import pytest

from lsa.cli import main


@pytest.mark.parametrize("command", ["research", "sources", "refdoc"])
def test_subcommands_are_registered(command, capsys):
    with pytest.raises(SystemExit) as exc:
        main([command, "--help"])
    assert exc.value.code == 0
    assert "--topic" in capsys.readouterr().out
    
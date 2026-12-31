from xword.cli import main


def test_the_demo_runs_offline(capsys, tmp_path):
    assert main(["demo"]) == 0
    out = capsys.readouterr().out
    assert out.count("| 2099-01-0") == 5
    assert not list(tmp_path.rglob("*.json"))  # nothing left in the cache folder

import pytest
from fastapi.testclient import TestClient

from ornaments.app import app
from ornaments.cli import main

client = TestClient(app)


def test_an_ornament_comes_with_its_names() -> None:
    answer = client.get("/api/ornament", params={"layout": "rug", "centre": 4, "border": 9}).json()
    assert answer["svg"].startswith("<svg")
    assert set(answer["names"]) == {"centre", "border", "corner", "wave"}
    assert answer["names"]["wave"][0] == "Irek"


def test_a_file_has_the_chosen_felts() -> None:
    response = client.get("/api/ornament.svg", params={"palette": "sky", "width": 60})
    assert response.headers["content-type"].startswith("image/svg+xml")
    assert 'width="600mm"' in response.text
    assert "#12395f" in response.text


def test_cutting_lines_have_no_colour() -> None:
    text = client.get("/api/ornament.svg", params={"lines": True}).text
    assert 'fill="none"' in text
    assert "<rect" not in text


@pytest.mark.parametrize(
    "wrong", ["layout=sock", "count=0", "count=99", "centre=-1", "border=x", "width=0", "width=nan", "size=4"]
)
def test_nonsense_is_refused(wrong: str) -> None:
    assert client.get(f"/api/ornament.svg?{wrong}").status_code == 422


def test_the_command_line_saves_a_file(tmp_path, monkeypatch, capsys) -> None:
    file = tmp_path / "band.svg"
    monkeypatch.setattr("sys.argv", ["kazakh-ornaments", str(file), "--layout", "border", "--border", "7"])
    main()
    assert file.read_text().startswith("<svg")
    assert "--border 7" in capsys.readouterr().out

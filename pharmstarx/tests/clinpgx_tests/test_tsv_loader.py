import io
import pytest
from pgx_search_app.clinpgx.tsv_loader import load_tsv


# check the file returns records
def test_load_returns_records():
    records = load_tsv("drugLabels.tsv")

    assert len(records) > 0
    assert records



# check if file is empty, raise error. had Copilot Fusion (gpt-6-luna)
# to help create a mock empty file to catch raise value error.
def test_load_empty_tsv(monkeypatch):
    monkeypatch.setattr("builtins.open", lambda *args, **kwargs: io.StringIO(""))

    with pytest.raises(ValueError):
        load_tsv("empty.tsv")



#check if file is missing
def test_load_file_not_found():
    with pytest.raises(FileNotFoundError):
        load_tsv("fake.tsv")



# check each file is read once and the same rows are returned after that
def test_load_reads_each_file_once(monkeypatch):
    opened = []

    def fake_open(path, *args, **kwargs):
        opened.append(path.name)
        return io.StringIO("Name\tSource\nlabel\tFDA\n")

    monkeypatch.setattr("builtins.open", fake_open)
    load_tsv.cache_clear()
    try:
        first = load_tsv("cached.tsv")
        second = load_tsv("cached.tsv")
    finally:
        # do not leave the fake rows cached for other tests
        load_tsv.cache_clear()

    assert first is second
    assert first == [{"Name": "label", "Source": "FDA"}]
    assert opened == ["cached.tsv"]

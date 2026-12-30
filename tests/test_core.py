import pytest

from scpr import Instance, covered, is_cover, prune
from scpr.io import read_header, read_instance, write_instance


@pytest.fixture
def small():
    return Instance.build([({1}, {1}), ({2}, {1, 2}), ({2}, {3, 4})])


def test_a_pair_counts_only_when_all_its_reasons_are_chosen(small):
    assert covered(small, {1}) == {1}
    assert covered(small, {1, 3}) == {1}
    assert is_cover(small, {1, 2}) and not is_cover(small, {1, 3})


def test_a_cover_must_use_known_reasons(small):
    assert not is_cover(small, {1, 2, 99})


def test_prune_keeps_coverage(small):
    assert prune(small, {1, 2, 3}) == {1, 2}


def test_bad_instances_are_refused():
    with pytest.raises(ValueError):
        Instance.build([({1}, {1})], universe={2})
    with pytest.raises(ValueError):
        Instance.build([({1}, {1})], costs={1: -1})


def test_file_round_trip(tmp_path, small):
    path = tmp_path / "small.txt"
    write_instance(small, path)
    assert set(read_instance(path).pairs) == set(small.pairs)
    assert read_header(path) == small.sizes


def test_a_wrong_count_in_a_file_is_caught(tmp_path):
    path = tmp_path / "bad.txt"
    path.write_text("1\n2\n1\n1\n1\n3\n1 2\n")
    with pytest.raises(ValueError, match="count"):
        read_instance(path)

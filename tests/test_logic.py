import pytest
from logic import binary_search_trace

ARRAY = [3, 8, 12, 17, 23, 31, 38, 42, 56]

def test_target_found():
    steps, index = binary_search_trace(ARRAY, 31)
    assert index == 5
    assert [s["mid"] for s in steps] == [4, 6, 5]

def test_target_absent():
    steps, index = binary_search_trace(ARRAY, 25)
    assert index is None

def test_first_element():
    steps, index = binary_search_trace(ARRAY, 3)
    assert index == 0

def test_last_element():
    steps, index = binary_search_trace(ARRAY, 56)
    assert index == 8

def test_empty_array():
    steps, index = binary_search_trace([], 10)
    assert index is None
    assert steps == []

def test_single_element():
    steps, index = binary_search_trace([7], 7)
    assert index == 0

def test_unsorted_array():
    with pytest.raises(ValueError):
        binary_search_trace([3, 1, 2], 1)

from __future__ import annotations

from nhs_processing.loader import load_and_combine_folder


def test_loader_function_exists():
    assert callable(load_and_combine_folder)
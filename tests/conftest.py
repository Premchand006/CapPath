import pytest

from cappath import load_atlas


@pytest.fixture(scope="session")
def atlas():
    return load_atlas()

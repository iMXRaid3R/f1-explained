from pathlib import Path

import pytest

from f1explained import api
from f1explained.models import Pit, Stint

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def data_dir():
    return FIXTURES


@pytest.fixture
def fetch():
    return api.file_fetch(FIXTURES)


@pytest.fixture
def ver_stints(fetch):
    return [Stint.from_api(s) for s in fetch("stints", session_key=1001, driver_number=1)]


@pytest.fixture
def nor_stints(fetch):
    return [Stint.from_api(s) for s in fetch("stints", session_key=1001, driver_number=4)]


@pytest.fixture
def nor_pits(fetch):
    return [Pit.from_api(p) for p in fetch("pit", session_key=1001, driver_number=4)]

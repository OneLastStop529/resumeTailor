from pathlib import Path

import pytest

from resume_tailor.io import read
from resume_tailor.models import Resume, Rules, Source

FIXTURES = Path(__file__).parent / "fixtures"

@pytest.fixture
def source():
    return read(FIXTURES / "source.json", Source)

@pytest.fixture
def resume():
    return read(FIXTURES / "resume.json", Resume)

@pytest.fixture
def rules():
    return Rules()

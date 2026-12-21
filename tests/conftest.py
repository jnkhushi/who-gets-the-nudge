import json

import pandas as pd
import pytest

from nudge import config as c, data


@pytest.fixture(scope="session")
def df():
    if not c.RAW_CSV.exists():
        pytest.fail("Raw data missing: run `python src/get_data.py` first.")
    return data.load()


@pytest.fixture(scope="session")
def results():
    return json.loads(c.RESULTS_JSON.read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def cells():
    return pd.read_csv(c.CELLS_CSV)

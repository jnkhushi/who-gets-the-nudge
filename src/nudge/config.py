"""Paths, constants and the assumptions that are NOT in the data."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW_CSV = ROOT / "data" / "raw" / "hillstrom.csv"
SQL_DIR = ROOT / "sql"
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"
RESULTS_JSON = REPORTS / "results.json"
CELLS_CSV = REPORTS / "policy_cells.csv"

SOURCE_URL = (
    "http://www.minethatdata.com/"
    "Kevin_Hillstrom_MineThatData_E-MailAnalytics_DataMiningChallenge_2008.03.20.csv"
)
SOURCE_SHA256 = "0e5893329d8b93cefecc571777672028290ab69865718020c78c7284f291aece"

SEED = 20080320
N_BOOT = 10_000
ALPHA = 0.05

CONTROL = "none"
ARMS = {"none": "No email", "mens": "Men's email", "womens": "Women's email"}
EMAILS = ["mens", "womens"]
METRICS = {"spend": "Spend per customer", "visit": "Visit rate", "conversion": "Conversion rate"}
PRIMARY = "spend"
AFFINITY = {"mens_only": "Men's only", "womens_only": "Women's only", "both": "Both"}

# Assumptions: the experiment file contains no margin or cost information.
BASE_MARGIN = 0.40
BASE_COST = 0.10
MARGIN_GRID = [0.10, 0.20, 0.30, 0.40, 0.50, 0.60]
COST_GRID = [0.01, 0.05, 0.10, 0.25, 0.50, 1.00]

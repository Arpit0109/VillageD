"""
Automated Unit and Regression Tests for Nagpur Census Data Processing (Phase 2).
"""

import os
import pandas as pd
import pytest

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(BASE_DIR, "datasets", "processed", "nagpur_villages.csv")
XLSX_PATH = os.path.join(BASE_DIR, "datasets", "processed", "nagpur_villages.xlsx")
REPORT_PATH = os.path.join(BASE_DIR, "datasets", "processed", "DATA_QUALITY_REPORT.md")

EXPECTED_TALUKAS = {
    "Narkhed", "Katol", "Kalameshwar", "Savner", "Parseoni",
    "Ramtek", "Mauda", "Kamptee", "Nagpur Rural", "Hingna",
    "Umred", "Kuhi", "Bhiwapur"
}

REQUIRED_COLUMNS = [
    "village_code",
    "village_name",
    "district",
    "sub_district",
    "population_total",
    "male_population",
    "female_population",
    "households",
    "literacy",
    "drinking_water",
    "education_facilities",
    "medical_facilities",
    "road_connectivity",
    "electricity",
    "sanitation"
]


@pytest.fixture(scope="module")
def villages_df():
    assert os.path.exists(CSV_PATH), f"CSV not found: {CSV_PATH}"
    df = pd.read_csv(CSV_PATH)
    return df


def test_processed_files_exist():
    """Verify that both CSV, Excel, and Data Quality Report artifacts exist."""
    assert os.path.exists(CSV_PATH), "nagpur_villages.csv does not exist"
    assert os.path.exists(XLSX_PATH), "nagpur_villages.xlsx does not exist"
    assert os.path.exists(REPORT_PATH), "DATA_QUALITY_REPORT.md does not exist"
    assert os.path.getsize(CSV_PATH) > 100_000, "CSV file is unexpectedly small"
    assert os.path.getsize(XLSX_PATH) > 100_000, "Excel file is unexpectedly small"


def test_record_counts_and_uniqueness(villages_df):
    """Verify total village count is 1,859 with zero duplicate codes."""
    assert len(villages_df) == 1859, f"Expected 1,859 records, found {len(villages_df)}"
    assert villages_df["village_code"].nunique() == 1859, "Found duplicate village codes"
    assert villages_df.duplicated(subset=["village_code"]).sum() == 0, "Duplicate village code rows exist"


def test_required_columns_exist_and_not_null(villages_df):
    """Verify all 15 required fields are present and contain 0 missing/null values."""
    for col in REQUIRED_COLUMNS:
        assert col in villages_df.columns, f"Required column '{col}' missing from dataset"
        null_count = villages_df[col].isnull().sum()
        assert null_count == 0, f"Column '{col}' has {null_count} missing values"


def test_geographical_scope_nagpur_rural_only(villages_df):
    """Verify strictly Nagpur district and 13 rural talukas only."""
    districts = set(villages_df["district"].unique())
    assert districts == {"Nagpur"}, f"Foreign districts detected: {districts}"

    sub_districts = set(villages_df["sub_district"].unique())
    assert sub_districts == EXPECTED_TALUKAS, f"Sub-districts mismatch: {sub_districts ^ EXPECTED_TALUKAS}"


def test_demographic_integrity(villages_df):
    """Verify male + female == total population and literacy bounds [0, 100]."""
    inhabited = villages_df[villages_df["population_total"] > 0]
    gender_diff = inhabited["male_population"] + inhabited["female_population"] - inhabited["population_total"]
    assert (gender_diff != 0).sum() == 0, "Gender population does not sum to total population"

    assert (villages_df["literacy"] < 0).sum() == 0, "Negative literacy values detected"
    assert (villages_df["literacy"] > 100).sum() == 0, "Literacy values > 100% detected"


def test_amenity_indicators_binary(villages_df):
    """Verify all core amenities are strictly binary (0 or 1)."""
    amenity_cols = [
        "drinking_water", "education_facilities", "medical_facilities",
        "road_connectivity", "electricity", "sanitation"
    ]
    for col in amenity_cols:
        assert villages_df[col].isin([0, 1]).all(), f"Column '{col}' has non-binary values"


def test_inhabited_vs_uninhabited(villages_df):
    """Verify split between inhabited (1,617) and uninhabited (242) villages."""
    inhabited_count = (villages_df["population_total"] > 0).sum()
    uninhabited_count = (villages_df["population_total"] == 0).sum()

    assert inhabited_count == 1617, f"Expected 1,617 inhabited, found {inhabited_count}"
    assert uninhabited_count == 242, f"Expected 242 uninhabited, found {uninhabited_count}"

    # For uninhabited villages, households and population must be 0
    uninhabited = villages_df[villages_df["population_total"] == 0]
    assert (uninhabited["households"] == 0).all(), "Uninhabited villages have non-zero households"
    assert (uninhabited["literacy"] == 0.0).all(), "Uninhabited villages have non-zero literacy"

"""Download, clean and split the credit card data."""

import urllib.request
import zipfile
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

PROJECT_FOLDER = Path(__file__).resolve().parent.parent
DATA_FOLDER = PROJECT_FOLDER / "data"
DATA_URL = "https://archive.ics.uci.edu/static/public/350/default+of+credit+card+clients.zip"
EXCEL_NAME = "default of credit card clients.xls"

RANDOM_SEED = 42

# Month 1 is September 2005 (the latest). Month 6 is April 2005 (the oldest).
MONTHS = [1, 2, 3, 4, 5, 6]


def download_data():
    """Download the data from UCI, unless we already have it."""
    excel_path = DATA_FOLDER / EXCEL_NAME
    zip_path = DATA_FOLDER / "uci.zip"

    if excel_path.exists():
        return excel_path

    if not zip_path.exists():
        print("Downloading data from UCI...")
        urllib.request.urlretrieve(DATA_URL, zip_path)

    with zipfile.ZipFile(zip_path) as zip_file:
        excel_path.write_bytes(zip_file.read(EXCEL_NAME))

    return excel_path


def load_data():
    """Return the cleaned data, one row per customer."""
    df = pd.read_excel(download_data(), header=1)

    # The original file calls September PAY_0, but every other column uses 1.
    df = df.rename(columns={"PAY_0": "PAY_1", "default payment next month": "default"})

    # Remove duplicates so the same customer can't be in both training and test data.
    df = df.drop(columns="ID")
    df = df.drop_duplicates()
    df = df.reset_index(drop=True)

    # These codes aren't in the documentation, so group them with "other".
    df["EDUCATION"] = df["EDUCATION"].replace({0: 4, 5: 4, 6: 4})
    df["MARRIAGE"] = df["MARRIAGE"].replace({0: 3})

    return df


def split_data(df):
    """Split into 80% development data and 20% locked test data.

    All modelling choices are made on the development data. The test data is
    only used in experiments/final_test.py and for the website.
    """
    development, test = train_test_split(
        df,
        test_size=0.2,
        random_state=RANDOM_SEED,
        stratify=df["default"],
    )
    return development.reset_index(drop=True), test.reset_index(drop=True)

from pathlib import Path

import pandas as pd

from config import DATA_DIR, ROOT_DIR


def load_news_df(path: Path | None = None) -> pd.DataFrame:
    path = path or Path(DATA_DIR) / "newsdata_oilpricecom_full.csv"
    return pd.read_csv(path, sep="____", parse_dates=["pubdate"])


def load_deltas_df(path: Path | None = None) -> pd.DataFrame:
    path = path or Path(DATA_DIR) / "deltas_2018_2022_4art.csv"
    return pd.read_csv(path, sep=",", parse_dates=["date"], index_col=["date"])


def load_graph_documents_df(path: Path | None = None) -> pd.DataFrame:
    path = path or Path(DATA_DIR) / "graph_documents_2020_2022.csv"
    return pd.read_csv(path, sep="____", parse_dates=["pubdate"], index_col=["pubdate"])


def resolve_output_path(filename: str) -> Path:
    path = Path(filename)
    return path if path.is_absolute() else Path(ROOT_DIR) / path
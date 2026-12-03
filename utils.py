import ast
import json
import re
from typing import Any, List, Optional, TYPE_CHECKING

import pandas as pd

if TYPE_CHECKING:
    from graph_models import GraphDocumentEnhanced

ALLOWED_NODE_PROPERTIES = frozenset({"weight", "id"})
GRAPH_CSV_SEP = "____"


def get_articles_by_date(
    pubdate: pd.Timestamp,
    news_dataframe: pd.DataFrame,
    max_articles: Optional[int] = None,
    max_articles_criterion: Optional[str] = None,
) -> List[pd.Series]:
    """Return article rows for ``pubdate``, optionally capped by a sort column."""
    mask = news_dataframe["pubdate"] == pubdate
    if max_articles is not None and max_articles_criterion is not None:
        date_articles = news_dataframe.loc[mask].nlargest(
            max_articles, max_articles_criterion
        )
    else:
        date_articles = news_dataframe.loc[mask]

    if date_articles.empty:
        return []

    return [row for _, row in date_articles.iterrows()]


def get_delta_for_date(
    deltas_df: pd.DataFrame,
    pubdate: pd.Timestamp,
    column: str = "delta14",
) -> Optional[float]:
    """Read a delta column for a date; return None if the date is missing."""
    try:
        value = deltas_df.loc[pubdate, column]
    except KeyError:
        return None
    if isinstance(value, pd.Series):
        value = value.iloc[0]
    if pd.isna(value):
        return None
    return float(value)


def filter_graph_document_data(text: str) -> str:
    """Normalize graph JSON exported into CSV (quotes, nulls, trailing noise)."""
    text = text.replace("\"{'nodes'", "{'nodes'")
    text = text.replace("}}\"", "}}")
    text = text.replace("\"\"", "\"")
    text = text.replace("\u201d", "")
    text = text.replace("\u2019", "")
    text = text.replace("'", '"')
    text = text.replace("\" ", "\"")
    text = text.replace(" \"", "\"")
    text = text.replace("None", "null")
    text = re.sub(r'(?<=[a-zA-Z])"(?=[a-zA-Z])', "", text)
    text = re.sub(
        r'(?<=page_content":).*',
        '\"\",\"type\":\"Document\"}}',
        text,
    )
    return text


def parse_graph_document_str(data_str: str) -> dict[str, Any]:
    """Parse graph document JSON from CSV, with a fallback for Python literals."""
    try:
        direct = json.loads(data_str)
        if isinstance(direct, dict):
            return direct
    except json.JSONDecodeError:
        pass

    data_str = filter_graph_document_data(data_str)
    try:
        return json.loads(data_str)
    except json.JSONDecodeError:
        parsed = ast.literal_eval(data_str)
        if not isinstance(parsed, dict):
            raise ValueError("Graph document string is not a JSON object") from None
        return parsed


def validate_node_property_name(property_name: str) -> str:
    if property_name not in ALLOWED_NODE_PROPERTIES:
        raise ValueError(f"Unsupported node property: {property_name}")
    return property_name


def serialize_graph_document(document: "GraphDocumentEnhanced") -> str:
    """Stable JSON for graph CSV export (no Python repr / broken quotes)."""
    return json.dumps(document.model_dump(), ensure_ascii=False)
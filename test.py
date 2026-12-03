"""Lightweight checks for utils (run: python -m pytest test.py -q)."""
from __future__ import annotations

import json

import pandas as pd
import pytest

from graph_models import GraphDocumentEnhanced
from langchain_community.graphs.graph_document import Node
from langchain_core.documents import Document
from neo4j_store import _neighbor_pattern, _validate_depth
from utils import (
    get_articles_by_date,
    get_delta_for_date,
    parse_graph_document_str,
    serialize_graph_document,
)


@pytest.fixture
def sample_news() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "pubdate": [
                pd.Timestamp("2018-08-09"),
                pd.Timestamp("2018-08-09"),
                pd.Timestamp("2018-08-10"),
            ],
            "article": ["a1", "a2", "b1"],
            "views": [10, 100, 5],
        }
    )


def test_get_articles_by_date_empty(sample_news: pd.DataFrame) -> None:
    assert get_articles_by_date(pd.Timestamp("2000-01-01"), sample_news) == []


def test_get_articles_by_date_top_by_views(sample_news: pd.DataFrame) -> None:
    rows = get_articles_by_date(
        pd.Timestamp("2018-08-09"),
        sample_news,
        max_articles=1,
        max_articles_criterion="views",
    )
    assert len(rows) == 1
    assert rows[0]["article"] == "a2"


def test_get_delta_for_date() -> None:
    deltas = pd.DataFrame(
        {"delta14": [1.5, 2.0]},
        index=pd.to_datetime(["2018-01-01", "2018-01-02"]),
    )
    assert get_delta_for_date(deltas, pd.Timestamp("2018-01-01")) == 1.5
    assert get_delta_for_date(deltas, pd.Timestamp("2099-01-01")) is None


def test_parse_graph_document_str_json() -> None:
    payload = {"nodes": [], "relationships": [], "source": {"page_content": "x", "metadata": {}}}
    raw = json.dumps(payload)
    assert parse_graph_document_str(raw) == payload


def test_serialize_graph_document_roundtrip() -> None:
    doc = GraphDocumentEnhanced(
        nodes=[Node(id="A", type="Entity", properties={})],
        relationships=[],
        source=Document(page_content="hello", metadata={"k": 1}),
    )
    raw = serialize_graph_document(doc)
    assert parse_graph_document_str(raw)["source"]["page_content"] == "hello"


def test_neighbor_pattern_and_depth() -> None:
    assert _neighbor_pattern("both", 2) == "-[*1..2]-"
    with pytest.raises(ValueError):
        _validate_depth(0)
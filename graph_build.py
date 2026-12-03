from __future__ import annotations

from pathlib import Path
from time import perf_counter, sleep

import pandas as pd
from langchain_core.documents import Document
from langchain_experimental.graph_transformers import LLMGraphTransformer
from langchain_neo4j import Neo4jGraph
from neo4j import Driver

from config import GRAPH_EXPORT_SLEEP_SEC, LLM_BATCH_SLEEP_SEC
from graph_models import GraphDocumentEnhanced
from neo4j_store import update_document_subgraph_property
from utils import (
    GRAPH_CSV_SEP,
    get_articles_by_date,
    get_delta_for_date,
    serialize_graph_document,
)


def create_or_increment_weight(
    x, default_value: float = 10, add_increment: float = 0, mul_increment: float = 1
):
    if x is None:
        return default_value
    return x * mul_increment + add_increment


def create_weighted_graph(
    driver: Driver,
    news_df: pd.DataFrame,
    deltas_df: pd.DataFrame,
    llm_transformer: LLMGraphTransformer,
    graph: Neo4jGraph,
    startdate: str,
    enddate: str,
) -> None:
    ts1 = perf_counter()
    for date in pd.date_range(startdate, enddate):
        articles = get_articles_by_date(
            date, news_df, max_articles=3, max_articles_criterion="views"
        )
        for article in articles:
            price_impact = get_delta_for_date(deltas_df, article["pubdate"])
            if price_impact is None:
                continue

            document = Document(page_content=article["article"])
            graph_documents = llm_transformer.convert_to_graph_documents([document])
            graph_doc = graph_documents[0]
            graph.add_graph_documents([graph_doc])

            node_ids = [n.id for n in graph_doc.nodes]
            update_document_subgraph_property(
                driver,
                node_ids,
                "weight",
                create_or_increment_weight,
                (0, price_impact, 1),
            )

        sleep(LLM_BATCH_SLEEP_SEC)
        print(f"date {date} articles processed")
        print("-" * 40)

    print(f"operation took {perf_counter() - ts1:.1f} s")


def create_graph_documents_to_file(
    news_df: pd.DataFrame,
    llm_transformer: LLMGraphTransformer,
    startdate: str,
    enddate: str,
    filename: str | Path,
) -> None:
    path = Path(filename)
    path.parent.mkdir(parents=True, exist_ok=True)
    write_header = not path.exists() or path.stat().st_size == 0

    ts1 = perf_counter()
    with path.open("a", encoding="utf-8") as f:
        if write_header:
            f.write(f"pubdate{GRAPH_CSV_SEP}graph\n")

        for date in pd.date_range(startdate, enddate):
            articles = get_articles_by_date(
                date, news_df, max_articles=3, max_articles_criterion="views"
            )
            for article in articles:
                document = Document(page_content=article["article"])
                graph_documents = llm_transformer.convert_to_graph_documents([document])
                enhanced = GraphDocumentEnhanced.from_graph_document(graph_documents[0])
                payload = serialize_graph_document(enhanced)
                f.write(f"{article['pubdate']}{GRAPH_CSV_SEP}{payload}\n")

            print(f"date {date} articles processed")
            sleep(GRAPH_EXPORT_SLEEP_SEC)

    print(f"operation took {perf_counter() - ts1:.1f} s")
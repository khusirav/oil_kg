"""Command-line entrypoints for graph build and analytics."""

from __future__ import annotations

import argparse
from pathlib import Path

from langchain_experimental.graph_transformers import LLMGraphTransformer
from langchain_neo4j import Neo4jGraph
from langchain_ollama import ChatOllama
from neo4j import GraphDatabase

from config import NEO4J_PASSWORD, NEO4J_URL, NEO4J_USERNAME
from data_loaders import (
    load_deltas_df,
    load_graph_documents_df,
    load_news_df,
    resolve_output_path,
)
from graph_analytics import export_props_and_impacts, run_deep_sums_export
from graph_build import create_graph_documents_to_file, create_weighted_graph

AUTH = (NEO4J_USERNAME, NEO4J_PASSWORD)


def _llm_transformer(model: str, base_url: str) -> LLMGraphTransformer:
    llm = ChatOllama(model=model, temperature=0, base_url=base_url)
    return LLMGraphTransformer(llm=llm)


def cmd_build_graph(args: argparse.Namespace) -> None:
    news_df = load_news_df(Path(args.news) if args.news else None)
    deltas_df = load_deltas_df(Path(args.deltas) if args.deltas else None)
    llm_transformer = _llm_transformer(args.model, args.ollama_url)
    graph = Neo4jGraph(
        url=NEO4J_URL,
        username=NEO4J_USERNAME,
        password=NEO4J_PASSWORD,
    )
    with GraphDatabase.driver(NEO4J_URL, auth=AUTH) as driver:
        create_weighted_graph(
            driver,
            news_df,
            deltas_df,
            llm_transformer,
            graph,
            args.start,
            args.end,
        )


def cmd_export_graphs(args: argparse.Namespace) -> None:
    news_df = load_news_df(Path(args.news) if args.news else None)
    llm_transformer = _llm_transformer(args.model, args.ollama_url)
    out = resolve_output_path(args.output)
    create_graph_documents_to_file(
        news_df,
        llm_transformer,
        args.start,
        args.end,
        out,
    )


def cmd_analyze_deep_sums(args: argparse.Namespace) -> None:
    graphs_df = load_graph_documents_df(
        Path(args.graphs) if args.graphs else None
    )
    with GraphDatabase.driver(NEO4J_URL, auth=AUTH) as driver:
        run_deep_sums_export(
            driver,
            graphs_df,
            resolve_output_path(args.output_sums),
            resolve_output_path(args.output_counts)
            if args.output_counts
            else None,
            depth=args.depth,
            direction=args.direction,
        )


def cmd_analyze_props(args: argparse.Namespace) -> None:
    graphs_df = load_graph_documents_df(
        Path(args.graphs) if args.graphs else None
    )
    deltas_df = load_deltas_df(Path(args.deltas) if args.deltas else None)
    out_dir = resolve_output_path(args.output_dir)
    with GraphDatabase.driver(NEO4J_URL, auth=AUTH) as driver:
        err_count = export_props_and_impacts(driver, graphs_df, deltas_df, out_dir)
        print(f"err_count: {err_count}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Oil price knowledge graph — build and analyze"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_build = sub.add_parser(
        "build-graph",
        help="LLM → Neo4j with node weights from price deltas",
    )
    p_build.add_argument("--start", required=True)
    p_build.add_argument("--end", required=True)
    p_build.add_argument("--news", default=None)
    p_build.add_argument("--deltas", default=None)
    p_build.add_argument("--model", default="llama3.1:8b")
    p_build.add_argument("--ollama-url", default="http://localhost:11434")
    p_build.set_defaults(func=cmd_build_graph)

    p_export = sub.add_parser(
        "export-graphs",
        help="LLM → graph JSON lines in CSV (stable json.dumps)",
    )
    p_export.add_argument("--start", required=True)
    p_export.add_argument("--end", required=True)
    p_export.add_argument(
        "--output",
        default="data/graph_documents_export.csv",
    )
    p_export.add_argument("--news", default=None)
    p_export.add_argument("--model", default="llama3.1:8b")
    p_export.add_argument("--ollama-url", default="http://localhost:11434")
    p_export.set_defaults(func=cmd_export_graphs)

    p_deep = sub.add_parser(
        "analyze-deep-sums",
        help="Aggregate neighbor weights from saved graph documents",
    )
    p_deep.add_argument("--graphs", default=None)
    p_deep.add_argument(
        "--output-sums",
        default="deep_sums_2_left.csv",
    )
    p_deep.add_argument("--output-counts", default=None)
    p_deep.add_argument("--depth", type=int, default=2)
    p_deep.add_argument(
        "--direction",
        choices=("left", "right", "both"),
        default="left",
    )
    p_deep.set_defaults(func=cmd_analyze_deep_sums)

    p_props = sub.add_parser(
        "analyze-props",
        help="Export props_sum.csv and price_impacts.csv",
    )
    p_props.add_argument("--graphs", default=None)
    p_props.add_argument("--deltas", default=None)
    p_props.add_argument("--output-dir", default=".")
    p_props.set_defaults(func=cmd_analyze_props)

    return parser


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
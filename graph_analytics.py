from __future__ import annotations

import csv
from pathlib import Path

import pandas as pd
from neo4j import Driver

from graph_models import GraphDocumentEnhanced
from neo4j_store import get_graphdocument_property, get_nodes_by_ids, neighbors_by_roots_batch
from utils import get_delta_for_date, parse_graph_document_str


def _write_single_line_csv(path: Path, values: list[float]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(values)


def compute_deep_sums_for_graphs(
    driver: Driver,
    graphs_df: pd.DataFrame,
    *,
    depth: int = 2,
    direction: str = "left",
) -> tuple[list[float], list[int], int]:
    deep_sums: list[float] = []
    deep_neighbor_count: list[int] = []
    err_count = 0

    for idx, row in graphs_df.iterrows():
        print(idx)
        try:
            graph_document = GraphDocumentEnhanced.from_dict(
                parse_graph_document_str(row["graph"])
            )
            node_ids = [n.id for n in graph_document.nodes]
            known = get_nodes_by_ids(driver, node_ids)
            roots = [nid for nid in node_ids if nid in known]
            missing = set(node_ids) - set(roots)
            for nid in missing:
                print(f"Node {nid} not found")

            neighbor_map = neighbors_by_roots_batch(
                driver, roots, depth=depth, direction=direction
            )

            sum_weight = 0.0
            sum_neighbor_count = 0
            for root_neighbors in neighbor_map.values():
                sum_neighbor_count += len(root_neighbors)
                sum_weight += sum(
                    n["weight"] for n in root_neighbors if "weight" in n
                )

            deep_sums.append(sum_weight)
            deep_neighbor_count.append(sum_neighbor_count)
        except Exception as exc:
            err_count += 1
            print(exc)

    return deep_sums, deep_neighbor_count, err_count


def export_props_and_impacts(
    driver: Driver,
    graphs_df: pd.DataFrame,
    deltas_df: pd.DataFrame,
    output_dir: Path,
) -> int:
    output_dir.mkdir(parents=True, exist_ok=True)
    props_sum: list[float] = []
    price_impacts: list[float] = []
    err_count = 0

    for idx, row in graphs_df.iterrows():
        print(idx)
        try:
            graph_document = GraphDocumentEnhanced.from_dict(
                parse_graph_document_str(row["graph"])
            )
            node_ids = [n.id for n in graph_document.nodes]
            props = get_graphdocument_property(driver, node_ids, "weight")
            props_sum.append(
                sum(p[1] for p in props if p[1] is not None)
            )
            impact = get_delta_for_date(deltas_df, pd.Timestamp(idx))
            price_impacts.append(impact if impact is not None else float("nan"))
        except Exception as exc:
            err_count += 1
            print(exc)

    _write_single_line_csv(output_dir / "props_sum.csv", props_sum)
    _write_single_line_csv(output_dir / "price_impacts.csv", price_impacts)
    return err_count


def run_deep_sums_export(
    driver: Driver,
    graphs_df: pd.DataFrame,
    output_sums: Path,
    output_counts: Path | None,
    *,
    depth: int,
    direction: str,
) -> int:
    deep_sums, neighbor_counts, err_count = compute_deep_sums_for_graphs(
        driver, graphs_df, depth=depth, direction=direction
    )
    _write_single_line_csv(output_sums, deep_sums)
    if output_counts is not None:
        _write_single_line_csv(output_counts, neighbor_counts)
    print(f"err_count: {err_count}")
    return err_count
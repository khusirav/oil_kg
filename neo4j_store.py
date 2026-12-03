from __future__ import annotations

from typing import Any, Callable, Iterable, Optional

from neo4j import Driver

from utils import validate_node_property_name

Neo4jDirection = str  # "left" | "right" | "both"


def _validate_depth(depth: int) -> int:
    if not 1 <= depth <= 10:
        raise ValueError("depth must be between 1 and 10")
    return depth


def _neighbor_pattern(direction: Neo4jDirection, depth: int) -> str:
    d = _validate_depth(depth)
    if direction == "left":
        return f"<-[*1..{d}]-"
    if direction == "right":
        return f"-[*1..{d}]->"
    if direction == "both":
        return f"-[*1..{d}]-"
    raise ValueError(f"Unknown direction: {direction}")


def get_node_property_by_node_id(
    driver: Driver, node_id: str, property_name: str
) -> Optional[Any]:
    validate_node_property_name(property_name)
    query = "MATCH (n) WHERE n.id = $node_id RETURN n[$property_name] AS value"
    result = driver.execute_query(
        query,
        node_id=node_id,
        property_name=property_name,
        database_="neo4j",
    )
    if not result.records:
        return None
    return result.records[0][0]


def get_node_properties_batch(
    driver: Driver, node_ids: list[str], property_name: str
) -> dict[str, Any]:
    validate_node_property_name(property_name)
    if not node_ids:
        return {}

    query = """
    UNWIND $node_ids AS nid
    MATCH (n) WHERE n.id = nid
    RETURN n.id AS id, n[$property_name] AS value
    """
    result = driver.execute_query(
        query,
        node_ids=node_ids,
        property_name=property_name,
        database_="neo4j",
    )
    return {record[0]: record[1] for record in result.records}


def set_node_properties_batch(
    driver: Driver, property_name: str, updates: list[dict[str, Any]]
) -> None:
    validate_node_property_name(property_name)
    if not updates:
        return

    query = """
    UNWIND $updates AS u
    MATCH (n) WHERE n.id = u.node_id
    SET n[$property_name] = u.value
    """
    driver.execute_query(
        query,
        updates=updates,
        property_name=property_name,
        database_="neo4j",
    )


def update_node_property_by_node_id(
    driver: Driver,
    node_id: str,
    property_name: str,
    update_func: Callable[..., Any],
    update_func_params: tuple,
) -> None:
    validate_node_property_name(property_name)
    current_value = get_node_property_by_node_id(driver, node_id, property_name)
    new_value = update_func(current_value, *update_func_params)
    set_node_properties_batch(
        driver,
        property_name,
        [{"node_id": node_id, "value": new_value}],
    )


def get_node_by_node_id(driver: Driver, node_id: str) -> Optional[dict]:
    query = "MATCH (n) WHERE n.id = $node_id RETURN n LIMIT 1"
    result = driver.execute_query(query, node_id=node_id, database_="neo4j")
    if result.records:
        return dict(result.records[0][0])
    return None


def get_nodes_by_ids(driver: Driver, node_ids: Iterable[str]) -> dict[str, dict]:
    ids = list(dict.fromkeys(node_ids))
    if not ids:
        return {}

    query = """
    UNWIND $node_ids AS nid
    MATCH (n) WHERE n.id = nid
    RETURN n
    """
    result = driver.execute_query(query, node_ids=ids, database_="neo4j")
    out: dict[str, dict] = {}
    for record in result.records:
        node = dict(record[0])
        node_id = node.get("id")
        if node_id is not None:
            out[str(node_id)] = node
    return out


def neighbors_by_roots_batch(
    driver: Driver,
    root_ids: list[str],
    depth: int = 2,
    direction: Neo4jDirection = "left",
) -> dict[str, list[dict]]:
    """Fetch distinct neighbors up to ``depth`` for many roots in one query."""
    if not root_ids:
        return {}

    pattern = _neighbor_pattern(direction, depth)
    query = f"""
    UNWIND $node_ids AS nid
    MATCH (start) WHERE start.id = nid
    OPTIONAL MATCH (start){pattern}(neighbor)
    WITH nid, neighbor
    WHERE neighbor IS NOT NULL AND neighbor.id <> nid
    RETURN nid AS root_id, collect(DISTINCT neighbor) AS neighbors
    """
    result = driver.execute_query(query, node_ids=root_ids, database_="neo4j")
    batch: dict[str, list[dict]] = {rid: [] for rid in root_ids}
    for record in result.records:
        root_id = str(record[0])
        neighbors = [dict(n) for n in record[1]]
        batch[root_id] = neighbors
    return batch


def get_graphdocument_property(
    driver: Driver, node_ids: list[str], property_name: str
) -> list[tuple[str, Any]]:
    props = get_node_properties_batch(driver, node_ids, property_name)
    return [(nid, props.get(nid)) for nid in node_ids]


def update_document_subgraph_property(
    driver: Driver,
    node_ids: list[str],
    property_name: str,
    update_func: Callable[..., Any],
    update_func_params: tuple,
) -> None:
    current = get_node_properties_batch(driver, node_ids, property_name)
    updates = [
        {
            "node_id": nid,
            "value": update_func(current.get(nid), *update_func_params),
        }
        for nid in node_ids
    ]
    set_node_properties_batch(driver, property_name, updates)
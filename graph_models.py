from langchain_community.graphs.graph_document import GraphDocument, Node, Relationship
from langchain_core.documents import Document


class GraphDocumentEnhanced(GraphDocument):
    """GraphDocument with dict round-trip helpers."""

    @classmethod
    def from_dict(cls, data: dict) -> "GraphDocumentEnhanced":
        nodes = [
            Node(
                id=node["id"],
                type=node["type"],
                properties=node["properties"],
            )
            for node in data["nodes"]
        ]

        relationships = []
        for rel in data["relationships"]:
            source_node = Node(
                id=rel["source"]["id"],
                type=rel["source"]["type"],
                properties=rel["source"]["properties"],
            )
            target_node = Node(
                id=rel["target"]["id"],
                type=rel["target"]["type"],
                properties=rel["target"]["properties"],
            )
            relationships.append(
                Relationship(
                    source=source_node,
                    target=target_node,
                    type=rel["type"],
                    properties=rel["properties"],
                )
            )

        source_doc = Document(
            page_content=data["source"]["page_content"],
            metadata=data["source"]["metadata"],
        )
        return cls(nodes=nodes, relationships=relationships, source=source_doc)

    @classmethod
    def from_graph_document(cls, graph_document: GraphDocument) -> "GraphDocumentEnhanced":
        return cls(
            nodes=graph_document.nodes,
            relationships=graph_document.relationships,
            source=graph_document.source,
        )
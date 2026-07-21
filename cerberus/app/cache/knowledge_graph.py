"""
Living Knowledge Graph.
Builds a semantic graph of all Q&A pairs.
Allows multi-hop reasoning by composing answers without hitting the LLM.
"""
import networkx as nx
import logging
from typing import Optional, List

logger = logging.getLogger("cerberus.knowledge_graph")

class KnowledgeGraph:
    def __init__(self):
        self.graph = nx.Graph()
        
    def _extract_entities(self, text: str) -> List[str]:
        """
        Mock NLP entity extraction.
        In production, this would use spaCy or a fast NER model to extract nodes.
        """
        # For prototype, just use simple lowercase splitting of significant words
        # e.g., "What is python?" -> ["python"]
        ignore_words = {"what", "is", "how", "to", "the", "a", "an", "and", "or", "for", "in", "of", "do", "i", "can"}
        words = text.lower().replace("?", "").replace(".", "").replace(",", "").split()
        return [w for w in words if w not in ignore_words and len(w) > 3]

    def add_qa_pair(self, tenant_id: str, prompt: str, response: str):
        """
        Adds a Q&A pair as a node and links it to existing semantic concepts.
        """
        node_id = hash(prompt)
        entities = self._extract_entities(prompt)
        
        # Add the main Q&A node
        self.graph.add_node(node_id, type="qa", tenant=tenant_id, prompt=prompt, response=response)
        
        # Add concept nodes and edges
        for entity in entities:
            concept_node = f"{tenant_id}_concept_{entity}"
            self.graph.add_node(concept_node, type="concept", entity=entity)
            self.graph.add_edge(node_id, concept_node)
            
        logger.info(f"[KNOWLEDGE GRAPH] Added node with {len(entities)} concepts.")

    def try_compose_answer(self, tenant_id: str, prompt: str) -> Optional[str]:
        """
        Attempts to answer a question by traversing the graph.
        Returns a composed string if successful, else None.
        """
        entities = self._extract_entities(prompt)
        if len(entities) < 2:
            return None # We need at least two concepts for multi-hop
            
        # Find Q&A nodes that connect to these concepts
        relevant_qa_nodes = set()
        for entity in entities:
            concept_node = f"{tenant_id}_concept_{entity}"
            if concept_node in self.graph:
                neighbors = self.graph.neighbors(concept_node)
                for neighbor in neighbors:
                    if self.graph.nodes[neighbor].get("type") == "qa":
                        relevant_qa_nodes.add(neighbor)
                        
        if not relevant_qa_nodes:
            return None
            
        # If we found multiple nodes, we compose them
        # In a real system, we'd use a small model (Tweak Path) to synthesize them nicely.
        # For now, we concatenate.
        logger.info(f"[KNOWLEDGE GRAPH] Multi-hop synthesis using {len(relevant_qa_nodes)} nodes!")
        composed_parts = []
        for n in relevant_qa_nodes:
            data = self.graph.nodes[n]
            composed_parts.append(f"Regarding '{data['prompt']}': {data['response']}")
            
        return " [Synthesized from Knowledge Graph] \n" + "\n\n".join(composed_parts)

knowledge_graph = KnowledgeGraph()

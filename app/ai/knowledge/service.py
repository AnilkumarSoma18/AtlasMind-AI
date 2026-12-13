"""Knowledge graph entity and relation extraction using spaCy and optional Neo4j."""

import subprocess
import sys
from typing import Dict, List

import spacy

from app.database.core import get_neo4j_driver


class KnowledgeService:
    """Extracts named entities and subject-relation-object triples from unstructured text."""

    def __init__(self):
        self.nlp = None

    def _get_nlp(self):
        if self.nlp is None:
            try:
                self.nlp = spacy.load("en_core_web_sm")
            except OSError:
                try:
                    subprocess.run(
                        [sys.executable, "-m", "spacy", "download", "en_core_web_sm"],
                        check=True,
                    )
                    self.nlp = spacy.load("en_core_web_sm")
                except Exception:
                    self.nlp = spacy.blank("en")
                    if "sentencizer" not in self.nlp.pipe_names:
                        self.nlp.add_pipe("sentencizer")
        return self.nlp

    def _extract_relations(self, doc) -> List[Dict[str, str]]:
        """Derive lightweight subject-relation-object triples from dependency trees."""
        relations: List[Dict[str, str]] = []
        seen = set()

        for sent in doc.sents:
            sent_ents = list(sent.ents)
            if len(sent_ents) >= 2:
                # Pair consecutive entities using the intervening root/verb phrase
                for i in range(len(sent_ents) - 1):
                    src = sent_ents[i]
                    dst = sent_ents[i + 1]
                    between = [
                        tok.lemma_.lower()
                        for tok in sent
                        if src.end <= tok.i < dst.start and tok.pos_ in {"VERB", "ADP", "AUX"}
                    ]
                    rel_label = " ".join(between[:3]) if between else "related_to"
                    key = (src.text, rel_label, dst.text)
                    if src.text != dst.text and key not in seen:
                        seen.add(key)
                        relations.append(
                            {"source": src.text, "relation": rel_label, "target": dst.text}
                        )
        return relations

    async def extract_entities(self, text: str):
        nlp = self._get_nlp()
        doc = nlp(text)

        seen_entities = {}
        for ent in doc.ents:
            if ent.text not in seen_entities:
                seen_entities[ent.text] = {"text": ent.text, "label": ent.label_}

        entities = list(seen_entities.values())
        relations = self._extract_relations(doc)
        return {"status": "success", "entities": entities, "relations": relations}

    async def build_graph(self, documents: list):
        driver = get_neo4j_driver()
        nlp = self._get_nlp()
        nodes_created = 0
        edges_created = 0

        if driver is None:
            for doc_text in documents:
                doc = nlp(doc_text)
                nodes_created += len(doc.ents)
                edges_created += len(self._extract_relations(doc))
            return {
                "status": "success",
                "mode": "local-spacy",
                "nodes": nodes_created,
                "edges": edges_created,
                "message": "Extracted locally with spaCy (Neo4j offline)",
            }

        try:
            with driver.session() as session:
                for doc_text in documents:
                    doc = nlp(doc_text)
                    for ent in doc.ents:
                        session.run(
                            "MERGE (e:Entity {name: $name, type: $label})",
                            name=ent.text,
                            label=ent.label_,
                        )
                        nodes_created += 1
                    for rel in self._extract_relations(doc):
                        session.run(
                            "MATCH (a:Entity {name: $src}), (b:Entity {name: $dst}) "
                            "MERGE (a)-[r:RELATES {type: $rel}]->(b)",
                            src=rel["source"],
                            dst=rel["target"],
                            rel=rel["relation"],
                        )
                        edges_created += 1
        finally:
            driver.close()

        return {"status": "success", "mode": "neo4j", "nodes": nodes_created, "edges": edges_created}

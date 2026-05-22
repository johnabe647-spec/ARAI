# neo4j_utils.py
from neo4j import GraphDatabase
import os
from datetime import datetime

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")

class Neo4jGraph:
    def __init__(self):
        self.driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))

    def close(self):
        self.driver.close()

    def clear_graph(self):
        with self.driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")

    def add_transaction(self, tx_id, sender, receiver, amount, date, org_id):
        with self.driver.session() as session:
            session.run(
                """
                MERGE (s:Entity {id: $sender, org_id: $org_id})
                MERGE (r:Entity {id: $receiver, org_id: $org_id})
                CREATE (s)-[:TRANSACTION {id: $tx_id, amount: $amount, date: $date}]->(r)
                """,
                tx_id=tx_id, sender=sender, receiver=receiver, amount=amount, date=date, org_id=org_id
            )

    def detect_circular_payments(self, min_length=3):
        with self.driver.session() as session:
            result = session.run(
                """
                MATCH path = (a:Entity)-[:TRANSACTION*2..10]->(a)
                WHERE all(r in relationships(path) WHERE r.amount > 0)
                RETURN [node in nodes(path) | node.id] as cycle, length(path) as cycle_length
                """
            )
            return [{"cycle": record["cycle"], "length": record["cycle_length"]} for record in result]

    def detect_mule_accounts(self, min_incoming=3, min_outgoing=3):
        with self.driver.session() as session:
            result = session.run(
                """
                MATCH (e:Entity)
                OPTIONAL MATCH (e)<-[in:TRANSACTION]-()
                OPTIONAL MATCH (e)-[out:TRANSACTION]->()
                WITH e, COUNT(DISTINCT in) as in_cnt, COUNT(DISTINCT out) as out_cnt,
                     SUM(in.amount) as total_in, SUM(out.amount) as total_out
                WHERE in_cnt >= $min_in AND out_cnt >= $min_out
                RETURN e.id as account, in_cnt, out_cnt, total_in, total_out
                """,
                min_in=min_incoming, min_out=min_outgoing
            )
            return [dict(record) for record in result]

    def customer_360(self, entity_id):
        with self.driver.session() as session:
            result = session.run(
                """
                MATCH (e:Entity {id: $entity_id})
                OPTIONAL MATCH (e)-[out:TRANSACTION]->(receiver)
                OPTIONAL MATCH (sender)-[in:TRANSACTION]->(e)
                RETURN e.id as entity,
                       collect(DISTINCT receiver.id) as sent_to,
                       collect(DISTINCT sender.id) as received_from,
                       sum(out.amount) as total_sent,
                       sum(in.amount) as total_received
                """,
                entity_id=entity_id
            )
            return dict(result.single())

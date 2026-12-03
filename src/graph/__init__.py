"""Graph persistence layer: client, repositories, migrations.

Only this package talks to Neo4j. Services call repositories; repositories
issue parameterized Cypher through Neo4jClient. The LLM never touches this.
"""

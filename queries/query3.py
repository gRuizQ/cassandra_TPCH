from cassandra.cluster import Cluster
from time import perf_counter

Q3_PARTITION_KEY = "Q3"

cluster = Cluster(["localhost"])
session = cluster.connect("tpch")

select_stmt = session.prepare("""
SELECT
    l_orderkey,
    revenue,
    o_orderdate,
    o_shippriority
FROM q3_results
WHERE query_name = ?
""")

start_time = perf_counter()
rows = list(session.execute(select_stmt, (Q3_PARTITION_KEY,)))
elapsed_time = perf_counter() - start_time

item_count = len(rows)

for row in rows:
    print({
        "l_orderkey": row.l_orderkey,
        "revenue": row.revenue,
        "o_orderdate": row.o_orderdate,
        "o_shippriority": row.o_shippriority,
    })

print(f"Itens encontrados: {item_count}")
print(f"Tempo de execução: {elapsed_time:.4f} segundos")

cluster.shutdown()

from cassandra.cluster import Cluster
from time import perf_counter

Q2_PARTITION_KEY = "Q2"

cluster = Cluster(["localhost"])
session = cluster.connect("tpch")

select_stmt = session.prepare("""
SELECT
    s_acctbal,
    s_name,
    n_name,
    p_partkey,
    p_mfgr,
    s_address,
    s_phone,
    s_comment
FROM q2_results
WHERE query_name = ?
""")

start_time = perf_counter()
rows = list(session.execute(select_stmt, (Q2_PARTITION_KEY,)))
elapsed_time = perf_counter() - start_time

item_count = len(rows)

for row in rows:
    print({
        "s_acctbal": row.s_acctbal,
        "s_name": row.s_name,
        "n_name": row.n_name,
        "p_partkey": row.p_partkey,
        "p_mfgr": row.p_mfgr,
        "s_address": row.s_address,
        "s_phone": row.s_phone,
        "s_comment": row.s_comment,
    })

print(f"Itens encontrados: {item_count}")
print(f"Tempo de execução: {elapsed_time:.4f} segundos")

cluster.shutdown()

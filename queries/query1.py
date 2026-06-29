from cassandra.cluster import Cluster
from time import perf_counter

Q1_PARTITION_KEY = "Q1"

cluster = Cluster(["localhost"])
session = cluster.connect("tpch")

select_stmt = session.prepare("""
SELECT
    returnflag,
    linestatus,
    sum_qty,
    sum_base_price,
    sum_disc_price,
    sum_charge,
    avg_qty,
    avg_price,
    avg_disc,
    count_order
FROM q1_results
WHERE query_name = ?
""")

start_time = perf_counter()
rows = list(session.execute(select_stmt, (Q1_PARTITION_KEY,)))
elapsed_time = perf_counter() - start_time

item_count = len(rows)

for row in rows:
    print({
        "returnflag": row.returnflag,
        "linestatus": row.linestatus,
        "sum_qty": row.sum_qty,
        "sum_base_price": row.sum_base_price,
        "sum_disc_price": row.sum_disc_price,
        "sum_charge": row.sum_charge,
        "avg_qty": row.avg_qty,
        "avg_price": row.avg_price,
        "avg_disc": row.avg_disc,
        "count_order": row.count_order
    })

print(f"Itens encontrados: {item_count}")
print(f"Tempo de execução: {elapsed_time:.4f} segundos")

cluster.shutdown()

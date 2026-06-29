from cassandra.cluster import Cluster
from time import perf_counter

Q3_PARTITION_KEY = "Q3"
RUNS = 10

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

total_items = 0
total_time = 0.0

for run_number in range(1, RUNS + 1):
    start_time = perf_counter()
    rows = list(session.execute(select_stmt, (Q3_PARTITION_KEY,)))
    elapsed_time = perf_counter() - start_time

    item_count = len(rows)
    total_items += item_count
    total_time += elapsed_time

    print(
        f"Execucao {run_number}: "
        f"itens={item_count}, tempo={elapsed_time:.4f} segundos"
    )

average_items = total_items / RUNS
average_time = total_time / RUNS

print(f"Media de itens encontrados: {average_items:.2f}")
print(f"Media do tempo de execucao: {average_time:.4f} segundos")

cluster.shutdown()

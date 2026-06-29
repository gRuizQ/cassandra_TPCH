from cassandra.cluster import Cluster
from pathlib import Path
from time import perf_counter

Q3_PARTITION_KEY = "Q3"
Q3_MARKET_SEGMENT = "BUILDING"
Q3_DATE = "1995-03-15"

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
CUSTOMER_FILE = DATA_DIR / "customer.tbl"
ORDERS_FILE = DATA_DIR / "orders.tbl"
LINEITEM_FILE = DATA_DIR / "lineitem.tbl"

start_time = perf_counter()

cluster = Cluster(["localhost"])
session = cluster.connect("tpch")

session.execute("DROP TABLE IF EXISTS q3_results")

session.execute("""
CREATE TABLE q3_results (
    query_name TEXT,
    row_num INT,
    l_orderkey INT,
    revenue DOUBLE,
    o_orderdate TEXT,
    o_shippriority INT,
    PRIMARY KEY ((query_name), row_num)
)
WITH CLUSTERING ORDER BY (row_num ASC)
""")

building_customers = set()
with CUSTOMER_FILE.open("r", encoding="utf-8") as file:
    for line in file:
        fields = line.rstrip("\n").split("|")
        if len(fields) < 8:
            continue

        if fields[6] == Q3_MARKET_SEGMENT:
            building_customers.add(int(fields[0]))

eligible_orders = {}
with ORDERS_FILE.open("r", encoding="utf-8") as file:
    for idx, line in enumerate(file, start=1):
        fields = line.rstrip("\n").split("|")
        if len(fields) < 9:
            continue

        order_key = int(fields[0])
        customer_key = int(fields[1])
        order_date = fields[4]

        if customer_key not in building_customers or order_date >= Q3_DATE:
            continue

        eligible_orders[order_key] = {
            "o_orderdate": order_date,
            "o_shippriority": int(fields[7]),
        }

        if idx % 100000 == 0:
            print(f"{idx:,} registros de orders lidos...")

revenue_by_order = {}
lineitems_qualificados = 0

with LINEITEM_FILE.open("r", encoding="utf-8") as file:
    for idx, line in enumerate(file, start=1):
        fields = line.rstrip("\n").split("|")
        if len(fields) < 16:
            continue

        order_key = int(fields[0])
        if order_key not in eligible_orders:
            continue

        ship_date = fields[10]
        if ship_date <= Q3_DATE:
            continue

        extended_price = float(fields[5])
        discount = float(fields[6])
        revenue = extended_price * (1 - discount)

        revenue_by_order[order_key] = revenue_by_order.get(order_key, 0.0) + revenue
        lineitems_qualificados += 1

        if idx % 100000 == 0:
            print(f"{idx:,} registros de lineitem lidos...")

result_rows = []
for order_key, revenue in revenue_by_order.items():
    order_info = eligible_orders[order_key]
    result_rows.append({
        "l_orderkey": order_key,
        "revenue": revenue,
        "o_orderdate": order_info["o_orderdate"],
        "o_shippriority": order_info["o_shippriority"],
    })

result_rows.sort(
    key=lambda row: (
        -row["revenue"],
        row["o_orderdate"],
        row["l_orderkey"],
    )
)

insert_stmt = session.prepare("""
INSERT INTO q3_results (
    query_name,
    row_num,
    l_orderkey,
    revenue,
    o_orderdate,
    o_shippriority
)
VALUES (?, ?, ?, ?, ?, ?)
""")

for row_num, row in enumerate(result_rows, start=1):
    session.execute(
        insert_stmt,
        (
            Q3_PARTITION_KEY,
            row_num,
            row["l_orderkey"],
            row["revenue"],
            row["o_orderdate"],
            row["o_shippriority"],
        )
    )

elapsed_time = perf_counter() - start_time

print("Importação da Query 3 concluída.")
print(f"Pedidos elegíveis: {len(eligible_orders)}")
print(f"Lineitems qualificados: {lineitems_qualificados}")
print(f"Itens materializados: {len(result_rows)}")
print(f"Tempo de execução: {elapsed_time:.4f} segundos")

cluster.shutdown()

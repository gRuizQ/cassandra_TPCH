from cassandra.cluster import Cluster
from collections import defaultdict
from pathlib import Path

Q1_LIMIT_DATE = "1998-09-02"
Q1_PARTITION_KEY = "Q1"

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
LINEITEM_FILE = DATA_DIR / "lineitem.tbl"

cluster = Cluster(["localhost"])
session = cluster.connect("tpch")

session.execute("DROP TABLE IF EXISTS q1_results")

session.execute("""
CREATE TABLE q1_results (
    query_name TEXT,
    returnflag TEXT,
    linestatus TEXT,
    sum_qty DOUBLE,
    sum_base_price DOUBLE,
    sum_disc_price DOUBLE,
    sum_charge DOUBLE,
    sum_discount DOUBLE,
    avg_qty DOUBLE,
    avg_price DOUBLE,
    avg_disc DOUBLE,
    count_order BIGINT,
    PRIMARY KEY ((query_name), returnflag, linestatus)
)
WITH CLUSTERING ORDER BY (returnflag ASC, linestatus ASC)
""")

aggregates = defaultdict(lambda: {
    "sum_qty": 0.0,
    "sum_base_price": 0.0,
    "sum_disc_price": 0.0,
    "sum_charge": 0.0,
    "sum_discount": 0.0,
    "count_order": 0
})

with LINEITEM_FILE.open("r", encoding="utf-8") as file:

    for idx, line in enumerate(file):

        fields = line.rstrip("\n").split("|")

        if len(fields) < 16:
            continue

        shipdate = fields[10]

        if shipdate > Q1_LIMIT_DATE:
            continue

        quantity = float(fields[4])
        extendedprice = float(fields[5])
        discount = float(fields[6])
        tax = float(fields[7])

        returnflag = fields[8]
        linestatus = fields[9]

        discounted_price = extendedprice * (1 - discount)
        charge = discounted_price * (1 + tax)

        key = (returnflag, linestatus)

        aggregates[key]["sum_qty"] += quantity
        aggregates[key]["sum_base_price"] += extendedprice
        aggregates[key]["sum_disc_price"] += discounted_price
        aggregates[key]["sum_charge"] += charge
        aggregates[key]["sum_discount"] += discount
        aggregates[key]["count_order"] += 1

        if idx % 100000 == 0:
            print(f"{idx:,} registros processados...")

insert_stmt = session.prepare("""
INSERT INTO q1_results (
    query_name,
    returnflag,
    linestatus,
    sum_qty,
    sum_base_price,
    sum_disc_price,
    sum_charge,
    sum_discount,
    avg_qty,
    avg_price,
    avg_disc,
    count_order
)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
""")

for (returnflag, linestatus), values in aggregates.items():
    count_order = values["count_order"]
    avg_qty = values["sum_qty"] / count_order
    avg_price = values["sum_base_price"] / count_order
    avg_disc = values["sum_discount"] / count_order

    session.execute(
        insert_stmt,
        (
            Q1_PARTITION_KEY,
            returnflag,
            linestatus,
            values["sum_qty"],
            values["sum_base_price"],
            values["sum_disc_price"],
            values["sum_charge"],
            values["sum_discount"],
            avg_qty,
            avg_price,
            avg_disc,
            values["count_order"]
        )
    )

print("Importação da Query 1 concluída.")

cluster.shutdown()

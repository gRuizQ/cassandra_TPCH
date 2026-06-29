from cassandra.cluster import Cluster
from pathlib import Path
from time import perf_counter

Q2_PARTITION_KEY = "Q2"
Q2_REGION = "EUROPE"
Q2_PART_SIZE = 15
Q2_TYPE_SUFFIX = "BRASS"

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
PART_FILE = DATA_DIR / "part.tbl"
SUPPLIER_FILE = DATA_DIR / "supplier.tbl"
PARTSUPP_FILE = DATA_DIR / "partsupp.tbl"
NATION_FILE = DATA_DIR / "nation.tbl"
REGION_FILE = DATA_DIR / "region.tbl"

start_time = perf_counter()

cluster = Cluster(["localhost"])
session = cluster.connect("tpch")

session.execute("DROP TABLE IF EXISTS q2_results")

session.execute("""
CREATE TABLE q2_results (
    query_name TEXT,
    row_num INT,
    s_acctbal DOUBLE,
    s_name TEXT,
    n_name TEXT,
    p_partkey INT,
    p_mfgr TEXT,
    s_address TEXT,
    s_phone TEXT,
    s_comment TEXT,
    PRIMARY KEY ((query_name), row_num)
)
WITH CLUSTERING ORDER BY (row_num ASC)
""")

europe_region_keys = set()
with REGION_FILE.open("r", encoding="utf-8") as file:
    for line in file:
        fields = line.rstrip("\n").split("|")
        if len(fields) < 3:
            continue

        if fields[1] == Q2_REGION:
            europe_region_keys.add(int(fields[0]))

europe_nations = {}
with NATION_FILE.open("r", encoding="utf-8") as file:
    for line in file:
        fields = line.rstrip("\n").split("|")
        if len(fields) < 4:
            continue

        region_key = int(fields[2])
        if region_key in europe_region_keys:
            europe_nations[int(fields[0])] = fields[1]

europe_suppliers = {}
with SUPPLIER_FILE.open("r", encoding="utf-8") as file:
    for line in file:
        fields = line.rstrip("\n").split("|")
        if len(fields) < 7:
            continue

        nation_key = int(fields[3])
        if nation_key not in europe_nations:
            continue

        supplier_key = int(fields[0])
        europe_suppliers[supplier_key] = {
            "s_name": fields[1],
            "s_address": fields[2],
            "n_name": europe_nations[nation_key],
            "s_phone": fields[4],
            "s_acctbal": float(fields[5]),
            "s_comment": fields[6],
        }

eligible_parts = {}
with PART_FILE.open("r", encoding="utf-8") as file:
    for line in file:
        fields = line.rstrip("\n").split("|")
        if len(fields) < 9:
            continue

        part_size = int(fields[5])
        part_type = fields[4]

        if part_size != Q2_PART_SIZE or not part_type.endswith(Q2_TYPE_SUFFIX):
            continue

        part_key = int(fields[0])
        eligible_parts[part_key] = {
            "p_mfgr": fields[2],
        }

min_supplycost_by_part = {}
partsupp_lines_processed = 0

with PARTSUPP_FILE.open("r", encoding="utf-8") as file:
    for idx, line in enumerate(file, start=1):
        fields = line.rstrip("\n").split("|")
        if len(fields) < 5:
            continue

        part_key = int(fields[0])
        supplier_key = int(fields[1])

        if part_key not in eligible_parts or supplier_key not in europe_suppliers:
            continue

        supplycost = float(fields[3])
        current_min = min_supplycost_by_part.get(part_key)
        if current_min is None or supplycost < current_min:
            min_supplycost_by_part[part_key] = supplycost

        partsupp_lines_processed += 1

        if idx % 100000 == 0:
            print(f"{idx:,} registros de partsupp lidos na 1a passada...")

result_rows = []

with PARTSUPP_FILE.open("r", encoding="utf-8") as file:
    for idx, line in enumerate(file, start=1):
        fields = line.rstrip("\n").split("|")
        if len(fields) < 5:
            continue

        part_key = int(fields[0])
        supplier_key = int(fields[1])

        if part_key not in eligible_parts or supplier_key not in europe_suppliers:
            continue

        supplycost = float(fields[3])
        if supplycost != min_supplycost_by_part.get(part_key):
            continue

        supplier = europe_suppliers[supplier_key]
        part = eligible_parts[part_key]

        result_rows.append({
            "s_acctbal": supplier["s_acctbal"],
            "s_name": supplier["s_name"],
            "n_name": supplier["n_name"],
            "p_partkey": part_key,
            "p_mfgr": part["p_mfgr"],
            "s_address": supplier["s_address"],
            "s_phone": supplier["s_phone"],
            "s_comment": supplier["s_comment"],
        })

        if idx % 100000 == 0:
            print(f"{idx:,} registros de partsupp lidos na 2a passada...")

result_rows.sort(
    key=lambda row: (
        -row["s_acctbal"],
        row["n_name"],
        row["s_name"],
        row["p_partkey"],
    )
)

insert_stmt = session.prepare("""
INSERT INTO q2_results (
    query_name,
    row_num,
    s_acctbal,
    s_name,
    n_name,
    p_partkey,
    p_mfgr,
    s_address,
    s_phone,
    s_comment
)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
""")

for row_num, row in enumerate(result_rows, start=1):
    session.execute(
        insert_stmt,
        (
            Q2_PARTITION_KEY,
            row_num,
            row["s_acctbal"],
            row["s_name"],
            row["n_name"],
            row["p_partkey"],
            row["p_mfgr"],
            row["s_address"],
            row["s_phone"],
            row["s_comment"],
        )
    )

elapsed_time = perf_counter() - start_time

print("Importação da Query 2 concluída.")
print(f"Linhas elegíveis de partsupp processadas: {partsupp_lines_processed}")
print(f"Itens materializados: {len(result_rows)}")
print(f"Tempo de execução: {elapsed_time:.4f} segundos")

cluster.shutdown()

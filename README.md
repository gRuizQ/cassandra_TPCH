# Projeto TPC-H no Cassandra

Este projeto implementa as tres primeiras queries do benchmark TPC-H com foco em modelagem orientada a leitura no Apache Cassandra.

A ideia central adotada no repositorio e deslocar o custo de filtros, agregacoes, ordenacoes e selecoes para a etapa de importacao. Assim, as queries finais leem tabelas ja materializadas e estruturadas especificamente para cada consulta.

## Estrutura

```text
Cassandra_NoSQL/
|- data/       # arquivos .tbl do TPC-H
|- load/       # scripts de importacao/materializacao
|- queries/    # scripts das queries finais
|- test/       # scripts de benchmark (10 execucoes)
```

## Queries Implementadas

- `Query 1`: resumo agregado de `lineitem` por `returnflag` e `linestatus`
- `Query 2`: fornecedores da regiao `EUROPE` para pecas `BRASS` de tamanho `15` com menor custo
- `Query 3`: receita por pedido para clientes do segmento `BUILDING`

## Estrategia De Modelagem

- `Q1`: pre-agregacao durante a importacao, com somatorios, medias e contagem ja armazenados em `q1_results`
- `Q2`: materializacao do resultado final da query em `q2_results`, com ordenacao final preservada
- `Q3`: pre-filtragem de clientes, pedidos e itens, com receita agregada por pedido e materializacao em `q3_results`

Em todos os casos, a leitura e feita por uma particao logica fixa:

- `Q1` -> `query_name = 'Q1'`
- `Q2` -> `query_name = 'Q2'`
- `Q3` -> `query_name = 'Q3'`

## Requisitos

- Windows
- Python `3.11`
- Apache Cassandra em execucao na porta `9042`
- Arquivos `.tbl` do TPC-H dentro da pasta `data/`

## Dados Do Benchmark

Os arquivos brutos `.tbl` do TPC-H nao sao versionados no GitHub deste projeto porque alguns deles excedem o limite de tamanho de arquivo do GitHub.

Para executar os scripts, coloque manualmente os arquivos abaixo dentro da pasta `data/`:

- `customer.tbl`
- `lineitem.tbl`
- `nation.tbl`
- `orders.tbl`
- `part.tbl`
- `partsupp.tbl`
- `region.tbl`
- `supplier.tbl`

## Observacao Importante Sobre Python

O projeto deve ser executado com Python `3.11`.

O `cassandra-driver` usado no projeto nao funciona corretamente com Python `3.12+` no ambiente atual, porque o driver ainda depende do modulo `asyncore` em parte do fluxo padrao, e esse modulo foi removido nas versoes mais novas do Python.

Por isso, o recomendado e usar um ambiente virtual com Python `3.11`.

## Preparacao Do Ambiente

Crie e ative um ambiente virtual com Python 3.11:

```powershell
C:\Users\gusqu\AppData\Local\Programs\Python\Python311\python.exe -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Instale a dependencia:

```powershell
python -m pip install -U pip
python -m pip install cassandra-driver==3.30.0
```

## Subindo O Cassandra Com Docker

Se desejar iniciar o Cassandra com Docker:

```powershell
docker run --name cassandra-server -p 9042:9042 -d cassandra
```

Depois aguarde o banco ficar disponivel antes de executar os scripts.

## Importacao Das Queries

Cada script em `load/` recria a tabela materializada correspondente e importa os dados a partir dos arquivos `.tbl`.

### Query 1

```powershell
python load\import_q1.py
```

### Query 2

```powershell
python load\import_q2.py
```

### Query 3

```powershell
python load\import_q3.py
```

## Execucao Das Queries

### Query 1

```powershell
python queries\query1.py
```

### Query 2

```powershell
python queries\query2.py
```

### Query 3

```powershell
python queries\query3.py
```

Cada script mostra:

- os itens retornados
- a quantidade de itens encontrados
- o tempo de execucao da leitura

## Scripts De Teste

Os scripts em `test/` executam cada query `10x` e calculam:

- media da quantidade de itens encontrados
- media do tempo de execucao

### Benchmark Da Query 1

```powershell
python test\test_q1.py
```

### Benchmark Da Query 2

```powershell
python test\test_q2.py
```

### Benchmark Da Query 3

```powershell
python test\test_q3.py
```

## Observacoes Sobre As Tabelas

- `import_q1.py` recria `q1_results`
- `import_q2.py` recria `q2_results`
- `import_q3.py` recria `q3_results`

Ou seja, ao rodar um script de importacao, a tabela correspondente e apagada e criada novamente com o schema otimizado para a query.

## Arquivos Principais

- `load/import_q1.py`
- `load/import_q2.py`
- `load/import_q3.py`
- `queries/query1.py`
- `queries/query2.py`
- `queries/query3.py`
- `test/test_q1.py`
- `test/test_q2.py`
- `test/test_q3.py`

## Objetivo Do Projeto

O objetivo principal deste projeto e demonstrar como a modelagem orientada por consulta no Cassandra pode reduzir o custo de leitura de queries analiticas do TPC-H, usando desnormalizacao, pre-processamento e materializacao de resultados.

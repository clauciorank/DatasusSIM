import duckdb

con = duckdb.connect()

OUTPUT = "../data/silver/saida.parquet"

sql = f"""
SELECT
    count(*),
    date_trunc('month', DTOBITO) as mes_obito
FROM read_parquet('{OUTPUT}')
group by date_trunc('month', DTOBITO)
"""

df = con.execute(sql).fetchdf()

df.to_csv('compilado_inicial.csv')

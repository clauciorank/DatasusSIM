import duckdb

# Conecta ao arquivo (ou a um wildcard de vários arquivos)
con = duckdb.connect()

# Garanta que o caminho use barras normais (/) e não invertidas (\)
caminho = '../../data/raw/**/*.parquet'

# sql = f"""
# CREATE OR REPLACE VIEW obitos AS
# SELECT * FROM read_parquet('{caminho}')
# """
#
# con.execute(sql)
#
OUTPUT = "../../data/silver/saida.parquet"
#
# file = open('tratamento.sql', 'r').read()
# file = file.replace('$output', OUTPUT)
#
# con.execute(file)

# ── Sumário rápido (também sem carregar tudo) ──────────────────────────────────
resumo = con.execute(f"""
    SELECT
        *
    FROM read_parquet('{OUTPUT}')
""").fetchdf()

print("=== Sumário ===")
print(resumo.to_string(index=False))
print(f"\nArquivo salvo em: {OUTPUT}")
con.close()
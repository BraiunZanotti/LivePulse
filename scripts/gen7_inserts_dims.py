"""
LivePulse v3 — Gera os INSERTs das dimensões (Oracle)
"""
import pandas as pd

dim_unidades = pd.read_pickle("dim_unidades_v3.pkl")
dim_especialidades = pd.read_pickle("dim_especialidades_v3.pkl")
dim_manchester = pd.read_pickle("dim_manchester_v3.pkl")
dim_calendario = pd.read_pickle("dim_calendario_v3.pkl")
dim_profissionais = pd.read_pickle("dim_profissionais_v3.pkl")

def sql_str(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return "NULL"
    return "'" + str(v).replace("'", "''") + "'"

def sql_num(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return "NULL"
    return str(v)

lines = []
lines.append("-- ============================================================================")
lines.append("-- LIVEPULSE v3 — INSERTS DAS DIMENSÕES (Oracle)")
lines.append("-- Rode DEPOIS do script 08_expand_v3_oracle.sql (ALTER/TRUNCATE)")
lines.append("-- ============================================================================\n")

lines.append("-- dim_unidades (18 linhas, com a nova coluna 'porte')")
for r in dim_unidades.itertuples():
    lines.append(
        f"INSERT INTO dim_unidades (id_unidade, nome, cidade, endereco, latitude, longitude, capacidade_max, ativa, porte) "
        f"VALUES ({sql_str(r.id_unidade)}, {sql_str(r.nome)}, {sql_str(r.cidade)}, {sql_str(r.endereco)}, "
        f"{sql_num(r.latitude)}, {sql_num(r.longitude)}, {sql_num(r.capacidade_max)}, {sql_num(r.ativa)}, {sql_str(r.porte)});"
    )

lines.append("\n-- dim_especialidades (18 linhas)")
for r in dim_especialidades.itertuples():
    lines.append(
        f"INSERT INTO dim_especialidades (id_especialidade, nome) VALUES ({sql_str(r.id_especialidade)}, {sql_str(r.nome)});"
    )

lines.append("\n-- dim_classificacao_manchester (5 linhas, sem mudança)")
for r in dim_manchester.itertuples():
    lines.append(
        f"INSERT INTO dim_classificacao_manchester (id_classificacao, cor, nome_risco, tempo_max_espera_min) "
        f"VALUES ({sql_str(r.id_classificacao)}, {sql_str(r.cor)}, {sql_str(r.nome_risco)}, {sql_num(r.tempo_max_espera_min)});"
    )

lines.append("\n-- dim_calendario (239 linhas, sem mudança)")
for r in dim_calendario.itertuples():
    lines.append(
        f"INSERT INTO dim_calendario (data_ref, dia_semana, dia_mes, mes, nome_mes, ano, feriado, fim_de_semana) "
        f"VALUES (TO_DATE({sql_str(r.data_ref)}, 'YYYY-MM-DD'), {sql_str(r.dia_semana)}, {sql_num(r.dia_mes)}, "
        f"{sql_num(r.mes)}, {sql_str(r.nome_mes)}, {sql_num(r.ano)}, {sql_num(r.feriado)}, {sql_num(r.fim_de_semana)});"
    )

lines.append(f"\n-- dim_profissionais ({len(dim_profissionais)} linhas)")
for r in dim_profissionais.itertuples():
    lines.append(
        f"INSERT INTO dim_profissionais (id_profissional, nome, cargo, crm, id_especialidade, id_unidade_lotacao, tipo_vinculo, ativo) "
        f"VALUES ({sql_str(r.id_profissional)}, {sql_str(r.nome)}, {sql_str(r.cargo)}, {sql_str(r.crm)}, "
        f"{sql_str(r.id_especialidade)}, {sql_str(r.id_unidade_lotacao)}, {sql_str(r.tipo_vinculo)}, {sql_num(r.ativo)});"
    )

lines.append("\nCOMMIT;")

with open("09_insert_dimensoes_v3.sql", "w", encoding="utf-8") as f:
    f.write("\n".join(lines))

print("Total de INSERTs:", sum(1 for l in lines if l.startswith("INSERT")))

"""
LivePulse v3 — Parte 4: sujeira proposital + fatia "está no local agora"
"""
import hashlib
import numpy as np
import pandas as pd
from datetime import date, datetime, timedelta

rng = np.random.default_rng(9090)

df = pd.read_csv("fato_atendimentos_v3_base.csv")
n = len(df)
print("Base limpa:", n)

# ---------------------------------------------------------------------------
# "está no local agora" — só no ÚLTIMO dia simulado (27/08), pacientes que
# chegaram perto do fim do dia e cujo atendimento "ainda não terminou" no
# corte de agora (simulamos agora = 27/08 18:00)
# ---------------------------------------------------------------------------
AGORA = datetime(2026, 8, 27, 18, 0, 0)
df["ts_alta_medica_dt"] = pd.to_datetime(df["ts_alta_medica"])
df["ts_chegada_dt"] = pd.to_datetime(df["ts_chegada_totem"])

em_progresso_mask = (df["ts_chegada_dt"].dt.date == date(2026, 8, 27)) & (df["ts_alta_medica_dt"] > AGORA) & (df["ts_chegada_dt"] <= AGORA)
print("Pacientes 'em progresso' (no local agora):", em_progresso_mask.sum())

# para esses, apaga tudo que ainda não teria acontecido até "agora"
cols_pos_medico = ["ts_fim_atendimento", "ts_alta_medica", "ts_alta_administrativa"]
for c in cols_pos_medico:
    df.loc[em_progresso_mask, c] = None

# alguns desses podem nem ter chegado a falar com o médico ainda até "agora"
ainda_na_fila_mask = em_progresso_mask & (pd.to_datetime(df["ts_inicio_atendimento_medico"]) > AGORA)
for c in ["ts_chamada_medico", "ts_inicio_atendimento_medico"]:
    df.loc[ainda_na_fila_mask, c] = None

df = df.drop(columns=["ts_alta_medica_dt", "ts_chegada_dt"])

# ---------------------------------------------------------------------------
# injeção de sujeira (mesmas proporções do modelo original)
# ---------------------------------------------------------------------------
idx = np.arange(n)
rng.shuffle(idx)
cursor = 0

sl = idx[cursor: cursor + int(n * 0.02)]; cursor += len(sl)
df.loc[sl, "id_classificacao"] = None

sl = idx[cursor: cursor + int(n * 0.01)]; cursor += len(sl)
dup_rows = df.loc[sl].copy()
dup_rows["id_atendimento"] = [hashlib.md5(f"dup_{x}".encode()).hexdigest() for x in dup_rows["id_atendimento"]]
dup_rows["ts_chegada_totem"] = pd.to_datetime(dup_rows["ts_chegada_totem"]) + pd.to_timedelta(rng.integers(1, 90, size=len(dup_rows)), unit="s")

sl = idx[cursor: cursor + int(n * 0.015)]; cursor += len(sl)
valid_ts = df.loc[sl, "ts_abertura_atendimento"].notna()
sl_valid = df.loc[sl][valid_ts].index
novo_ts = (pd.to_datetime(df.loc[sl_valid, "ts_abertura_atendimento"]) - pd.to_timedelta(rng.integers(1, 10, size=len(sl_valid)), unit="m")).astype(str)
df["ts_inicio_triagem"] = df["ts_inicio_triagem"].astype(object)
df.loc[sl_valid, "ts_inicio_triagem"] = novo_ts

sl = idx[cursor: cursor + int(n * 0.005)]; cursor += len(sl)
df.loc[sl, "id_unidade"] = "U999"

sl = idx[cursor: cursor + int(n * 0.01)]; cursor += len(sl)
df.loc[sl, "id_classificacao"] = "C_VN"

sl = idx[cursor: cursor + int(n * 0.01)]; cursor += len(sl)
df.loc[sl, "id_medico"] = None

df = pd.concat([df, dup_rows], ignore_index=True)

df.to_csv("fato_atendimentos_v3.csv", index=False)
print("\nfato_atendimentos_v3 final:", len(df))
print("Em progresso (chegada preenchida, sem alta médica):",
      ((df.ts_chegada_totem.notna()) & (df.ts_alta_medica.isna())).sum())

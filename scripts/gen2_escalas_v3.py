"""
LivePulse v3 — Parte 2: fato_escalas com flag em_loco e cobertura por porte
"""
import numpy as np
import pandas as pd
from datetime import date, timedelta

rng = np.random.default_rng(8888)

dim_unidades = pd.read_pickle("dim_unidades_v3.pkl")
dim_profissionais = pd.read_pickle("dim_profissionais_v3.pkl")
dim_profissionais["cargo_norm"] = dim_profissionais.cargo.str.strip().str.lower()

start = date(2026, 1, 1)
end = date(2026, 8, 27)
all_dates = pd.date_range(start, end, freq="D").date

medicos_by_unit = {u: dim_profissionais[(dim_profissionais.id_unidade_lotacao == u) &
                                         (dim_profissionais.cargo_norm == "medico") &
                                         (dim_profissionais.tipo_vinculo == "plantonista")]
                    .id_profissional.tolist() for u in dim_unidades.id_unidade}
enfermeiros_by_unit = {u: dim_profissionais[(dim_profissionais.id_unidade_lotacao == u) &
                                             (dim_profissionais.cargo_norm == "enfermeiro")]
                        .id_profissional.tolist() for u in dim_unidades.id_unidade}
atendentes_by_unit = {u: dim_profissionais[(dim_profissionais.id_unidade_lotacao == u) &
                                            (dim_profissionais.cargo_norm == "atendente")]
                       .id_profissional.tolist() for u in dim_unidades.id_unidade}
backups = dim_profissionais[dim_profissionais.tipo_vinculo == "backup"].id_profissional.tolist()
porte_by_unit = dim_unidades.set_index("id_unidade")["porte"].to_dict()

PARES_POR_PORTE = {"grande": 6, "media": 4, "pequena": 3}
DIA_POR_PORTE = {"grande": 2, "media": 1, "pequena": 1}    # pares em turno diurno (reduzido para gerar congestionamento real)
NOITE_POR_PORTE = {"grande": 2, "media": 1, "pequena": 1}  # pares em turno noturno

rows = []

def fmt_time(h, m=0):
    return f"{h:02d}:{m:02d}:00"

def add_row(unidade, prof, d, h_ini, h_fim, em_loco):
    rows.append({"id_unidade": unidade, "id_profissional": prof,
                 "data_ref": d.isoformat(), "hora_inicio": h_ini, "hora_fim": h_fim, "em_loco": em_loco})

def add_shift(unidade, prof, d, start_h, end_h):
    # em_loco: ~93% comparece de verdade; ~7% escalado mas ausente (falta/atestado)
    em_loco = 1 if rng.random() < 0.93 else 0
    if end_h <= 24:
        add_row(unidade, prof, d, fmt_time(start_h), "23:59:59" if end_h == 24 else fmt_time(end_h), em_loco)
    if end_h > 24:
        add_row(unidade, prof, d, fmt_time(start_h), "23:59:59", em_loco)
        add_row(unidade, prof, d + timedelta(days=1), "00:00:00", fmt_time(end_h - 24), em_loco)

for day_index, d in enumerate(all_dates):
    for u in dim_unidades.id_unidade:
        porte = porte_by_unit[u]
        n_pares = PARES_POR_PORTE[porte]
        n_dia = DIA_POR_PORTE[porte]
        n_noite = NOITE_POR_PORTE[porte]

        meds = medicos_by_unit[u]
        pares = [meds[i*2:i*2+2] for i in range(n_pares)]

        # rotação: cada par assume um papel (dia/noite/folga) que muda dia a dia
        role_order = ["day"] * n_dia + ["night"] * n_noite + ["off"] * (n_pares - n_dia - n_noite)
        for i, pair in enumerate(pares):
            role = role_order[(day_index + i) % len(role_order)]
            if role == "day":
                for p in pair:
                    add_shift(u, p, d, 6, 18)
            elif role == "night":
                for p in pair:
                    add_shift(u, p, d, 18, 30)

    # backups: cobertura extra em algumas unidades a cada dia (mais unidades cobertas
    # que antes, já que o pool de backup também dobrou)
    n_unidades = len(dim_unidades)
    start_offset = (day_index * 16) % n_unidades
    unidades_list = dim_unidades.id_unidade.tolist()
    selected_units = [unidades_list[(start_offset + i) % n_unidades] for i in range(16)]
    perm = rng.permutation(len(backups))
    for k, unit in enumerate(selected_units[:len(backups)]):
        backup_id = backups[perm[k]]
        add_shift(unit, backup_id, d, 18, 22)

    for u in dim_unidades.id_unidade:
        enfs = enfermeiros_by_unit[u]
        role_order_enf = ["day", "night", "off"]
        for i, p in enumerate(enfs):
            role = role_order_enf[(day_index + i) % 3]
            if role == "day":
                add_shift(u, p, d, 6, 18)
            elif role == "night":
                add_shift(u, p, d, 18, 30)

        ates = atendentes_by_unit[u]
        for i, p in enumerate(ates):
            role = role_order_enf[(day_index + i) % 3]
            if role == "day":
                add_shift(u, p, d, 6, 18)
            elif role == "night":
                add_shift(u, p, d, 18, 30)

fato_escalas = pd.DataFrame(rows)
fato_escalas = fato_escalas[
    (pd.to_datetime(fato_escalas["data_ref"]) >= pd.Timestamp(start)) &
    (pd.to_datetime(fato_escalas["data_ref"]) <= pd.Timestamp(end) + pd.Timedelta(days=1))
].reset_index(drop=True)

n = len(fato_escalas)
print("fato_escalas (antes da sujeira de horário):", n)
print("em_loco=1:", (fato_escalas.em_loco == 1).mean().round(3), "| em_loco=0:", (fato_escalas.em_loco == 0).mean().round(3))

# ---------------------------------------------------------------------------
# mesma sujeira de horário de antes (proporções idênticas)
# ---------------------------------------------------------------------------
idx = np.arange(n)
rng.shuffle(idx)

malformed_slice = idx[: int(n * 0.01)]
malformed_choices = ["25:00:00", "8:0", "", "24:15:00", "0800", None]
for i in malformed_slice:
    field = rng.choice(["hora_inicio", "hora_fim"])
    fato_escalas.at[i, field] = rng.choice(malformed_choices)

valid_mask = fato_escalas["hora_inicio"].str.match(r"^\d{2}:\d{2}:\d{2}$", na=False) & \
             fato_escalas["hora_fim"].str.match(r"^\d{2}:\d{2}:\d{2}$", na=False)
valid_idx = fato_escalas[valid_mask].index.to_numpy().copy()
rng.shuffle(valid_idx)
swap_slice = valid_idx[: int(n * 0.005)]
for i in swap_slice:
    hi, hf = fato_escalas.at[i, "hora_inicio"], fato_escalas.at[i, "hora_fim"]
    fato_escalas.at[i, "hora_inicio"], fato_escalas.at[i, "hora_fim"] = hf, hi

ORPHAN_IDS = ["P9901", "P9902", "P9903"]
orphan_slice = idx[int(n * 0.015): int(n * 0.02)]
for i in orphan_slice:
    fato_escalas.at[i, "id_profissional"] = rng.choice(ORPHAN_IDS)

fato_escalas.to_csv("fato_escalas_v3.csv", index=False)
print("fato_escalas final:", len(fato_escalas))

"""
LivePulse — Reformula a fatia "está no local agora": ~100 pessoas em fila,
distribuídas entre unidades (proporcional ao porte), simulando agora = 27/08 10h00.
"""
import hashlib
import numpy as np
import pandas as pd
from datetime import date, datetime, timedelta, time as dtime

rng = np.random.default_rng(1010)

dim_unidades = pd.read_pickle("dim_unidades_v3.pkl")
dim_profissionais = pd.read_pickle("dim_profissionais_v3.pkl").set_index("id_profissional")
dim_profissionais["cargo_norm"] = dim_profissionais.cargo.astype(str).str.strip().str.lower()
dim_manchester = pd.read_pickle("dim_manchester_v3.pkl")

AGORA = datetime(2026, 8, 27, 10, 0, 0)
HOJE = date(2026, 8, 27)

# distribuição proporcional ao porte: grande=~9 cada, media=~5 cada, pequena=~3 cada
PESO_PORTE = {"grande": 9, "media": 5, "pequena": 3}
dim_unidades["peso"] = dim_unidades["porte"].map(PESO_PORTE)
total_peso = dim_unidades["peso"].sum()
TOTAL_FILA = 100
dim_unidades["qtd_fila"] = (dim_unidades["peso"] / total_peso * TOTAL_FILA).round().astype(int)

# ajusta arredondamento pra bater exatamente 100
diff = TOTAL_FILA - dim_unidades["qtd_fila"].sum()
if diff != 0:
    idx_maior = dim_unidades["porte"].eq("grande").idxmax()
    dim_unidades.loc[idx_maior, "qtd_fila"] += diff

print(dim_unidades[["id_unidade", "cidade", "porte", "qtd_fila"]].to_string())
print("\nTotal:", dim_unidades["qtd_fila"].sum())

COLOR_PROBS = {"vermelho": 0.05, "laranja": 0.15, "amarelo": 0.30, "verde": 0.25, "azul": 0.25}
COLOR_IDS = dict(zip(dim_manchester.cor, dim_manchester.id_classificacao))
colors = list(COLOR_PROBS.keys())
color_p = list(COLOR_PROBS.values())

N_PACIENTES = 150_000
patient_pool = np.array([hashlib.sha256(f"paciente_{i}".encode()).hexdigest()[:40] for i in range(N_PACIENTES)])

registros = []

for u_row in dim_unidades.itertuples():
    u = u_row.id_unidade
    n_fila = u_row.qtd_fila
    if n_fila <= 0:
        continue

    medicos_unidade = dim_profissionais[
        (dim_profissionais.id_unidade_lotacao == u) & (dim_profissionais.cargo_norm == "medico")
    ].index.tolist()
    enfermeiros_unidade = dim_profissionais[
        (dim_profissionais.id_unidade_lotacao == u) & (dim_profissionais.cargo_norm == "enfermeiro")
    ].index.tolist()
    atendentes_unidade = dim_profissionais[
        (dim_profissionais.id_unidade_lotacao == u) & (dim_profissionais.cargo_norm == "atendente")
    ].index.tolist()

    cores = rng.choice(colors, size=n_fila, p=color_p)
    pacientes = patient_pool[rng.integers(0, N_PACIENTES, size=n_fila)]

    for i in range(n_fila):
        # chegada entre 30min e 3h antes de "agora" (10h) -> entre 7h e 9h30
        minutos_atras = int(rng.integers(30, 180))
        chegada = AGORA - timedelta(minutes=minutos_atras)
        cor = cores[i]

        atendente_id = atendentes_unidade[rng.integers(0, len(atendentes_unidade))] if atendentes_unidade else None
        abertura = chegada + timedelta(minutes=float(rng.uniform(0, 5)))

        # decide em qual etapa da jornada essa pessoa está AGORA (10h)
        r = rng.random()
        if r < 0.15:
            # ainda aguardando abertura no balcão
            abertura = None
            inicio_triagem = None
            fim_triagem = None
            enfermeiro_id = None
            medico_id = None
            status_hint = "aguardando_atendimento"
        elif r < 0.30:
            # aguardando triagem
            inicio_triagem = None
            fim_triagem = None
            enfermeiro_id = None
            medico_id = None
            status_hint = "aguardando_triagem"
        elif r < 0.40:
            # em triagem agora
            enfermeiro_id = enfermeiros_unidade[rng.integers(0, len(enfermeiros_unidade))] if enfermeiros_unidade else None
            inicio_triagem = abertura + timedelta(minutes=float(rng.uniform(0, 3)))
            fim_triagem = None
            medico_id = None
            status_hint = "em_triagem"
        elif r < 0.75:
            # aguardando médico (a maior fatia -- é o "gargalo" real)
            enfermeiro_id = enfermeiros_unidade[rng.integers(0, len(enfermeiros_unidade))] if enfermeiros_unidade else None
            inicio_triagem = abertura + timedelta(minutes=float(rng.uniform(0, 3)))
            fim_triagem = inicio_triagem + timedelta(minutes=float(rng.uniform(3, 7)))
            medico_id = None
            status_hint = "aguardando_atendimento_medico"
        else:
            # em consulta agora
            enfermeiro_id = enfermeiros_unidade[rng.integers(0, len(enfermeiros_unidade))] if enfermeiros_unidade else None
            inicio_triagem = abertura + timedelta(minutes=float(rng.uniform(0, 3)))
            fim_triagem = inicio_triagem + timedelta(minutes=float(rng.uniform(3, 7)))
            medico_id = medicos_unidade[rng.integers(0, len(medicos_unidade))] if medicos_unidade else None
            status_hint = "em_consulta"

        id_atendimento = hashlib.md5(f"live_{u}_{pacientes[i]}_{chegada.isoformat()}".encode()).hexdigest()

        registros.append({
            "id_atendimento": id_atendimento,
            "id_unidade": u,
            "id_paciente_hash": pacientes[i],
            "senha": f"L{i+1:03d}",
            "ts_chegada_totem": chegada,
            "id_atendente_abertura": atendente_id,
            "ts_abertura_atendimento": abertura,
            "id_enfermeiro_triagem": enfermeiro_id,
            "ts_inicio_triagem": inicio_triagem,
            "ts_fim_triagem": fim_triagem,
            "id_classificacao": COLOR_IDS[cor] if fim_triagem is not None else None,  # só sabe a cor depois da triagem
            "id_medico": medico_id,
            "ts_chamada_medico": AGORA if medico_id else None,
            "ts_inicio_atendimento_medico": AGORA if medico_id else None,
            "ts_fim_atendimento": None,
            "ts_alta_medica": None,
            "ts_alta_administrativa": None,
            "tipo_atendimento": "pronto_atendimento",
            "id_especialidade": "ESP01",
            "id_agendamento": None,
        })

df_live = pd.DataFrame(registros)
df_live.to_csv("fato_atendimentos_live_10h.csv", index=False)

print(f"\nTotal gerado: {len(df_live)}")
print("\nDistribuição por status na fila (agora = 10h):")
status_map = {
    "aguardando_atendimento": df_live.ts_abertura_atendimento.isna().sum(),
    "aguardando_triagem": ((df_live.ts_abertura_atendimento.notna()) & (df_live.ts_inicio_triagem.isna())).sum(),
    "em_triagem": ((df_live.ts_inicio_triagem.notna()) & (df_live.ts_fim_triagem.isna())).sum(),
    "aguardando_medico": ((df_live.ts_fim_triagem.notna()) & (df_live.ts_inicio_atendimento_medico.isna())).sum(),
    "em_consulta": (df_live.ts_inicio_atendimento_medico.notna()).sum(),
}
for k, v in status_map.items():
    print(f"  {k}: {v}")

print("\nDistribuição por unidade:")
print(df_live.id_unidade.value_counts().sort_index())

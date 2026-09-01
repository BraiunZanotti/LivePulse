"""
LivePulse v3 — Parte 5: escala lista de espera + agendamentos (~2,235x),
mesmas regras de negócio de sempre, gera as novas linhas de consulta_agendada
"""
import hashlib
import numpy as np
import pandas as pd
from datetime import date, timedelta, datetime, time as dtime

rng = np.random.default_rng(5150)

dim_unidades = pd.read_pickle("dim_unidades_v3.pkl")
dim_profissionais = pd.read_pickle("dim_profissionais_v3.pkl").set_index("id_profissional")
dim_profissionais["cargo_norm"] = dim_profissionais.cargo.astype(str).str.strip().str.lower()

unidades = dim_unidades.id_unidade.tolist()
start = date(2026, 1, 1)
end = date(2026, 8, 27)
all_dates = pd.date_range(start, end, freq="D").date

ESPECIALIDADES = [f"ESP{i:02d}" for i in range(2, 19)]  # todas exceto ESP01 (clínica geral)
N_PACIENTES = 150_000
patient_pool = np.array([hashlib.sha256(f"paciente_{i}".encode()).hexdigest()[:40] for i in range(N_PACIENTES)])

FATOR_ESCALA = 2.235

medicos_by_unit_esp = {}
for u in unidades:
    for esp in ESPECIALIDADES:
        pool = dim_profissionais[(dim_profissionais.id_unidade_lotacao == u) & (dim_profissionais.cargo_norm == "medico")].index.tolist()
        medicos_by_unit_esp[(u, esp)] = pool

def pick_medico(unidade, especialidade):
    pool = medicos_by_unit_esp.get((unidade, especialidade)) or dim_profissionais[dim_profissionais.cargo_norm == "medico"].index.tolist()
    return pool[rng.integers(0, len(pool))]

# ---------------------------------------------------------------------------
# 1) fato_lista_espera_agendamento (escalado ~2,235x)
# ---------------------------------------------------------------------------
lista_rows = []
used_pairs_lista = set()
MEDIA_ENTRADAS_DIA = 1.2 * FATOR_ESCALA  # era 1.2/dia/unidade

for d in all_dates:
    for u in unidades:
        n_entradas = rng.poisson(MEDIA_ENTRADAS_DIA)
        for _ in range(n_entradas):
            for _try in range(5):
                paciente = patient_pool[rng.integers(0, N_PACIENTES)]
                if (paciente, u) not in used_pairs_lista:
                    used_pairs_lista.add((paciente, u))
                    break
            else:
                continue

            especialidade = rng.choice(ESPECIALIDADES)
            entrada = datetime.combine(d, dtime(int(rng.integers(7, 20)), int(rng.integers(0, 60))))

            r = rng.random()
            if r < 0.60:
                status = "Agendado"
                dias_espera = int(rng.integers(1, 15))
                saida = entrada + timedelta(days=dias_espera)
                dias_futuro = int(rng.integers(3, 30))
                consulta = saida + timedelta(days=dias_futuro)
            elif r < 0.85:
                status = "Aguardando"
                saida = None
                consulta = None
            else:
                status = "Cancelado"
                dias_espera = int(rng.integers(5, 45))
                saida = entrada + timedelta(days=dias_espera)
                consulta = None

            lista_rows.append({
                "id_lista_espera": hashlib.md5(f"lst_{paciente}_{u}_{entrada.isoformat()}".encode()).hexdigest(),
                "id_paciente_hash": paciente, "id_especialidade": especialidade, "id_unidade_desejada": u,
                "dt_entrada_lista": entrada, "dt_saida_lista": saida, "dt_consulta_agendada": consulta,
                "id_agendamento": None, "status": status,
            })

fato_lista_espera = pd.DataFrame(lista_rows)
print("fato_lista_espera_agendamento:", len(fato_lista_espera))
print(fato_lista_espera.status.value_counts())

# ---------------------------------------------------------------------------
# 2) fato_agendamentos (escalado ~2,235x)
# ---------------------------------------------------------------------------
agendamento_rows = []
used_pairs_agenda = set()
lista_agendados = fato_lista_espera[fato_lista_espera.status == "Agendado"].sample(frac=1, random_state=1).reset_index(drop=True)
lista_idx = 0
MEDIA_AGENDAMENTOS_DIA = 12.5 * FATOR_ESCALA  # era ~10-15/dia/unidade

for d in all_dates:
    for u in unidades:
        n_agendamentos = max(int(rng.poisson(MEDIA_AGENDAMENTOS_DIA)), 1)
        for _ in range(n_agendamentos):
            usar_lista = (rng.random() < 0.30) and (lista_idx < len(lista_agendados))
            if usar_lista:
                row = lista_agendados.iloc[lista_idx]
                lista_idx += 1
                paciente = row.id_paciente_hash
                u_real = row.id_unidade_desejada
                especialidade = row.id_especialidade
                dt_agendada = row.dt_consulta_agendada
                origem = "lista_espera"
                id_lista_espera = row.id_lista_espera
            else:
                for _try in range(5):
                    paciente = patient_pool[rng.integers(0, N_PACIENTES)]
                    if (paciente, u) not in used_pairs_agenda:
                        break
                else:
                    continue
                u_real = u
                especialidade = rng.choice(ESPECIALIDADES)
                dias_futuro = int(rng.integers(1, 45))
                dt_agendada = datetime.combine(d, dtime(int(rng.integers(7, 19)), 0)) + timedelta(days=dias_futuro)
                origem = "ligacao"
                id_lista_espera = None

            if (paciente, u_real) in used_pairs_agenda:
                continue
            used_pairs_agenda.add((paciente, u_real))

            medico = pick_medico(u_real, especialidade)
            id_agendamento = hashlib.md5(f"agd_{paciente}_{u_real}_{dt_agendada}".encode()).hexdigest()

            if dt_agendada.date() > end:
                status = "confirmado"
            else:
                r = rng.random()
                if r < 0.92:
                    status = "realizado"
                elif r < 0.96:
                    status = "cancelado"
                else:
                    status = "no_show"

            agendamento_rows.append({
                "id_agendamento": id_agendamento, "id_unidade": u_real, "id_medico": medico,
                "id_especialidade": especialidade, "id_paciente_hash": paciente, "dt_agendada": dt_agendada,
                "origem_agendamento": origem, "id_lista_espera": id_lista_espera, "status": status,
            })
            if id_lista_espera is not None:
                fato_lista_espera.loc[fato_lista_espera.id_lista_espera == id_lista_espera, "id_agendamento"] = id_agendamento

fato_agendamentos = pd.DataFrame(agendamento_rows)
print("\nfato_agendamentos:", len(fato_agendamentos))
print(fato_agendamentos.status.value_counts())

# ---------------------------------------------------------------------------
# 3) Novas linhas em fato_atendimentos (consulta_agendada), só p/ 'realizado'
# ---------------------------------------------------------------------------
realizados = fato_agendamentos[fato_agendamentos.status == "realizado"].copy()
atendimento_rows = []
for r in realizados.itertuples():
    chegada = r.dt_agendada - timedelta(minutes=float(rng.uniform(5, 15)))
    espera_medico = float(rng.uniform(5, 25))
    inicio_medico = r.dt_agendada + timedelta(minutes=espera_medico)
    consulta_min = float(np.clip(rng.normal(25, 6), 10, 50))
    fim_atendimento = inicio_medico + timedelta(minutes=consulta_min)
    alta_medica = fim_atendimento + timedelta(minutes=float(rng.uniform(0, 5)))
    alta_administrativa = alta_medica + timedelta(minutes=float(rng.uniform(5, 20)))
    id_atendimento = hashlib.md5(f"cons_{r.id_agendamento}".encode()).hexdigest()

    atendimento_rows.append({
        "id_atendimento": id_atendimento, "id_unidade": r.id_unidade, "id_paciente_hash": r.id_paciente_hash,
        "senha": f"C{rng.integers(100,999)}", "ts_chegada_totem": chegada,
        "id_atendente_abertura": None, "ts_abertura_atendimento": None,
        "id_enfermeiro_triagem": None, "ts_inicio_triagem": None, "ts_fim_triagem": None,
        "id_classificacao": None, "id_medico": r.id_medico,
        "ts_chamada_medico": inicio_medico, "ts_inicio_atendimento_medico": inicio_medico,
        "ts_fim_atendimento": fim_atendimento, "ts_alta_medica": alta_medica, "ts_alta_administrativa": alta_administrativa,
        "tipo_atendimento": "consulta_agendada", "id_especialidade": r.id_especialidade, "id_agendamento": r.id_agendamento,
    })

fato_atendimentos_agendados = pd.DataFrame(atendimento_rows)
print("\nNovos atendimentos (consulta_agendada):", len(fato_atendimentos_agendados))

fato_lista_espera.to_csv("fato_lista_espera_agendamento_v3.csv", index=False)
fato_agendamentos.to_csv("fato_agendamentos_v3.csv", index=False)
fato_atendimentos_agendados.to_csv("fato_atendimentos_agendados_v3.csv", index=False)
print("\nArquivos salvos.")

"""
LivePulse v3 — Parte 3: MOTOR DE SIMULAÇÃO DE FILA (evento a evento)

Regra de prioridade:
  - Vermelho: sempre atendido primeiro, assim que um médico fica livre.
  - Demais cores: ordenadas por urgência dinâmica = tempo_esperando / tempo_max_da_cor
    (quem está mais perto do próprio limite entra primeiro, mesmo cruzando cores).
  - Empate: quem chegou primeiro na fila.

Roda independente por (unidade, dia) — são ~4.300 simulações pequenas, não uma
simulação monolítica gigante.
"""
import hashlib
import heapq
import numpy as np
import pandas as pd
from datetime import date, timedelta, datetime, time as dtime

rng = np.random.default_rng(11235)

dim_unidades = pd.read_pickle("dim_unidades_v3.pkl")
dim_profissionais = pd.read_pickle("dim_profissionais_v3.pkl").set_index("id_profissional")
dim_manchester = pd.read_pickle("dim_manchester_v3.pkl")
fato_escalas = pd.read_csv("fato_escalas_v3.csv")

unidades = dim_unidades.id_unidade.tolist()
porte_by_unit = dim_unidades.set_index("id_unidade")["porte"].to_dict()
start = date(2026, 1, 1)
end = date(2026, 8, 27)
all_dates = pd.date_range(start, end, freq="D").date

COLOR_PROBS = {"vermelho": 0.05, "laranja": 0.15, "amarelo": 0.30, "verde": 0.25, "azul": 0.25}
COLOR_MAX_WAIT = dict(zip(dim_manchester.cor, dim_manchester.tempo_max_espera_min))  # SLA por cor
COLOR_IDS = dict(zip(dim_manchester.cor, dim_manchester.id_classificacao))
colors = list(COLOR_PROBS.keys())
color_p = list(COLOR_PROBS.values())
COLOR_RANK = {"vermelho": 0, "laranja": 1, "amarelo": 2, "verde": 3, "azul": 4}  # só para desempate/leitura

dim_profissionais["cargo_norm"] = dim_profissionais.cargo.astype(str).str.strip().str.lower()

# volume-alvo por unidade, seguindo o gradiente de porte (grande/média/pequena)
TOTAL_ANO = 500_000
N_DIAS = len(all_dates)
total_dia = TOTAL_ANO / N_DIAS  # ~2092/dia

PCT_PORTE = {"grande": 0.09, "media": 0.05, "pequena": 0.29 / 7}  # combinado: 36%/35%/29%
MEDIA_DIA_POR_UNIDADE = {u: total_dia * PCT_PORTE[porte_by_unit[u]] for u in unidades}

hourly_weights = np.array([
    2.02, 1.41, 1.01, 0.81, 0.81, 0.6, 1.0, 1.6, 2.2, 2.6, 2.8, 2.9,
    3.0, 3.0, 2.8, 2.7, 2.8, 3.1, 3.6, 3.8, 3.6, 3.0, 4.44, 3.03,
])
hourly_weights = hourly_weights / hourly_weights.sum()

N_PACIENTES = 150_000
patient_pool = np.array([hashlib.sha256(f"paciente_{i}".encode()).hexdigest()[:40] for i in range(N_PACIENTES)])

# ---------------------------------------------------------------------------
# roster de médicos válidos por (unidade, dia) — só quem realmente compareceu (em_loco=1)
# ---------------------------------------------------------------------------
fe = fato_escalas.copy()
fe = fe.merge(dim_profissionais[["cargo_norm"]], left_on="id_profissional", right_index=True, how="left")
valid_time_mask = fe["hora_inicio"].astype(str).str.match(r"^([01]\d|2[0-3]):[0-5]\d:[0-5]\d$", na=False) & \
                   fe["hora_fim"].astype(str).str.match(r"^([01]\d|2[0-3]):[0-5]\d:[0-5]\d$", na=False)
fe_valid = fe[valid_time_mask & fe["cargo_norm"].notna() & (fe["em_loco"] == 1)].copy()
fe_valid["hora_inicio_t"] = pd.to_datetime(fe_valid["hora_inicio"], format="%H:%M:%S").dt.time
fe_valid["hora_fim_t"] = pd.to_datetime(fe_valid["hora_fim"], format="%H:%M:%S").dt.time

roster_medicos = {}
roster_outros = {}
for row in fe_valid.itertuples():
    key = (row.id_unidade, row.data_ref)
    if row.cargo_norm == "medico":
        roster_medicos.setdefault(key, []).append((row.hora_inicio_t, row.hora_fim_t, row.id_profissional))
    else:
        roster_outros.setdefault((row.id_unidade, row.data_ref, row.cargo_norm), []).append(
            (row.hora_inicio_t, row.hora_fim_t, row.id_profissional))

fallback_by_unit_cargo = {}
for u in unidades:
    for cargo in ["medico", "enfermeiro", "atendente"]:
        ids = dim_profissionais[(dim_profissionais.id_unidade_lotacao == u) & (dim_profissionais.cargo_norm == cargo)].index.tolist()
        if cargo == "medico":
            ids = ids + dim_profissionais[dim_profissionais.tipo_vinculo == "backup"].index.tolist()
        fallback_by_unit_cargo[(u, cargo)] = ids if ids else ["P0001"]

def pick_outro(unidade, dt_moment, cargo):
    key = (unidade, dt_moment.date().isoformat(), cargo)
    candidates = roster_outros.get(key, [])
    t = dt_moment.time()
    active = [pid for (h0, h1, pid) in candidates if h0 <= t <= h1]
    if active:
        return active[rng.integers(0, len(active))]
    fb = fallback_by_unit_cargo[(unidade, cargo)]
    return fb[rng.integers(0, len(fb))]

# ---------------------------------------------------------------------------
# MOTOR DE FILA — evento a evento, por (unidade, dia)
# ---------------------------------------------------------------------------
def simular_fila_medico(pacientes_prontos, medicos_turno):
    """
    pacientes_prontos: lista de dicts com 'ready_time' (datetime) e 'cor'
    medicos_turno: lista de (id_medico, inicio_turno, fim_turno) em datetime
    Retorna: dict id_paciente_idx -> (id_medico_atendeu, ts_inicio_atendimento_medico)
    """
    if not pacientes_prontos or not medicos_turno:
        return {}

    # eventos: ('arrival', idx, ready_time) e ('doctor_free', doctor_id, time)
    eventos = []
    for idx, p in enumerate(pacientes_prontos):
        heapq.heappush(eventos, (p["ready_time"], 0, "arrival", idx))
    for doc_id, ini, fim in medicos_turno:
        heapq.heappush(eventos, (ini, 1, "doctor_free", doc_id))  # médico "livre" desde o início do turno

    fim_turno_by_doc = {doc_id: fim for doc_id, ini, fim in medicos_turno}

    waiting = []  # heap: (urgencia_negativa_ou_rank, ready_time, idx) -- construído dinamicamente
    free_doctors = []  # lista de doctor_ids livres agora
    resultado = {}
    consumed = set()

    def calc_urgencia(idx, agora):
        p = pacientes_prontos[idx]
        if p["cor"] == "vermelho":
            return (-1, p["ready_time"])  # sempre primeiro
        espera_min = (agora - p["ready_time"]).total_seconds() / 60
        max_espera = COLOR_MAX_WAIT[p["cor"]]
        urgencia = espera_min / max_espera
        return (-urgencia, p["ready_time"])  # heap é min-heap, então negativo = maior urgência primeiro

    waiting_idx = []  # apenas guarda os índices esperando; recalcula urgência sob demanda (fila é pequena por dia/unidade)

    while eventos:
        t, _, tipo, payload = heapq.heappop(eventos)

        if tipo == "arrival":
            idx = payload
            waiting_idx.append(idx)

        elif tipo == "doctor_free":
            doc_id = payload
            if t >= fim_turno_by_doc.get(doc_id, t):
                continue  # turno do médico já acabou, não atende mais
            if not waiting_idx:
                free_doctors.append(doc_id)
                continue
            # escolhe o paciente mais urgente agora
            waiting_idx.sort(key=lambda i: calc_urgencia(i, t))
            escolhido = waiting_idx.pop(0)
            resultado[escolhido] = (doc_id, t)
            consumed.add(escolhido)
            dur_min = float(np.clip(rng.normal(25, 7), 8, 60))
            proximo_livre = t + timedelta(minutes=dur_min)
            if proximo_livre < fim_turno_by_doc.get(doc_id, proximo_livre):
                heapq.heappush(eventos, (proximo_livre, 1, "doctor_free", doc_id))

        # sempre que um evento é processado, tenta casar médicos livres com fila (caso tenha ficado livre antes de alguém chegar)
        while free_doctors and waiting_idx:
            doc_id = free_doctors.pop(0)
            waiting_idx.sort(key=lambda i: calc_urgencia(i, t))
            escolhido = waiting_idx.pop(0)
            resultado[escolhido] = (doc_id, t)
            consumed.add(escolhido)
            dur_min = float(np.clip(rng.normal(25, 7), 8, 60))
            proximo_livre = t + timedelta(minutes=dur_min)
            if proximo_livre < fim_turno_by_doc.get(doc_id, proximo_livre):
                heapq.heappush(eventos, (proximo_livre, 1, "doctor_free", doc_id))

    return resultado


print("Iniciando simulação de fila por unidade/dia... (pode levar alguns minutos)")
records = []
total_sem_atendimento = 0

for d_idx, d in enumerate(all_dates):
    for u in unidades:
        media_unidade = MEDIA_DIA_POR_UNIDADE[u]
        n_dia = max(rng.poisson(media_unidade), 1)

        hours = rng.choice(24, size=n_dia, p=hourly_weights)
        minutes = rng.integers(0, 60, size=n_dia)
        seconds = rng.integers(0, 60, size=n_dia)
        cores = rng.choice(colors, size=n_dia, p=color_p)
        pacientes = patient_pool[rng.integers(0, N_PACIENTES, size=n_dia)]

        pacientes_dia = []
        for i in range(n_dia):
            chegada = datetime.combine(d, dtime(int(hours[i]), int(minutes[i]), int(seconds[i])))
            atendente_id = pick_outro(u, chegada, "atendente")
            abertura = chegada + timedelta(minutes=float(rng.uniform(0, 5)))
            enfermeiro_id = pick_outro(u, abertura, "enfermeiro")
            inicio_triagem = abertura + timedelta(minutes=float(rng.uniform(0, 3)))
            fim_triagem = inicio_triagem + timedelta(minutes=float(rng.uniform(3, 7)))

            pacientes_dia.append({
                "ready_time": fim_triagem, "cor": cores[i],
                "id_atendente_abertura": atendente_id, "id_enfermeiro_triagem": enfermeiro_id,
                "id_paciente_hash": pacientes[i], "ts_chegada_totem": chegada,
                "ts_abertura_atendimento": abertura, "ts_inicio_triagem": inicio_triagem,
                "ts_fim_triagem": fim_triagem,
            })

        # médicos do turno naquele dia (considera turno que começou no dia anterior à noite também)
        key_hoje = (u, d.isoformat())
        key_ontem = (u, (d - timedelta(days=1)).isoformat())
        medicos_turno = []
        for key, base_date in [(key_ontem, d - timedelta(days=1)), (key_hoje, d)]:
            for h0, h1, doc_id in roster_medicos.get(key, []):
                ini_dt = datetime.combine(base_date, h0)
                fim_dt = datetime.combine(base_date, h1)
                if h1 < h0:  # virou meia-noite
                    fim_dt += timedelta(days=1)
                medicos_turno.append((doc_id, ini_dt, fim_dt))

        resultado = simular_fila_medico(pacientes_dia, medicos_turno)

        for idx, p in enumerate(pacientes_dia):
            if idx not in resultado:
                total_sem_atendimento += 1
                continue
            doc_id, inicio_medico = resultado[idx]
            dur_consulta = float(np.clip(rng.normal(25, 7), 8, 60))
            fim_atendimento = inicio_medico + timedelta(minutes=dur_consulta)
            alta_medica = fim_atendimento + timedelta(minutes=float(rng.uniform(0, 5)))
            alta_administrativa = alta_medica + timedelta(minutes=float(rng.uniform(5, 20)))
            id_atendimento = hashlib.md5(f"{u}_{p['id_paciente_hash']}_{p['ts_chegada_totem'].isoformat()}".encode()).hexdigest()

            records.append({
                "id_atendimento": id_atendimento, "id_unidade": u,
                "id_paciente_hash": p["id_paciente_hash"], "senha": f"A{(idx+1):03d}",
                "ts_chegada_totem": p["ts_chegada_totem"],
                "id_atendente_abertura": p["id_atendente_abertura"],
                "ts_abertura_atendimento": p["ts_abertura_atendimento"],
                "id_enfermeiro_triagem": p["id_enfermeiro_triagem"],
                "ts_inicio_triagem": p["ts_inicio_triagem"], "ts_fim_triagem": p["ts_fim_triagem"],
                "id_classificacao": COLOR_IDS[p["cor"]],
                "id_medico": doc_id,
                "ts_chamada_medico": inicio_medico, "ts_inicio_atendimento_medico": inicio_medico,
                "ts_fim_atendimento": fim_atendimento, "ts_alta_medica": alta_medica,
                "ts_alta_administrativa": alta_administrativa,
                "tipo_atendimento": "pronto_atendimento", "id_especialidade": "ESP01", "id_agendamento": None,
            })

    if d_idx % 40 == 0:
        print(f"  ... dia {d_idx+1}/{len(all_dates)} processado")

print(f"\nTotal gerado: {len(records)}")
print(f"Pacientes sem médico disponível no turno (perdidos/reencaminhados): {total_sem_atendimento}")

fato_atendimentos = pd.DataFrame(records)
fato_atendimentos.to_csv("fato_atendimentos_v3_base.csv", index=False)
print("Salvo: fato_atendimentos_v3_base.csv")

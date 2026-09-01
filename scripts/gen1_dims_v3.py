"""
LivePulse v3 — Parte 1: Dimensões (porte de unidade, 18 especialidades, médicos escalados)
"""
import numpy as np
import pandas as pd

rng = np.random.default_rng(7777)

# ---------------------------------------------------------------------------
# dim_unidades — reaproveita as 18 unidades já existentes, adiciona porte
# ---------------------------------------------------------------------------
unidades_raw = [
    ("São Leopoldo", 3), ("Novo Hamburgo", 2), ("Porto Alegre", 3),
    ("Campo Bom", 1), ("Canoas", 1), ("Esteio", 1), ("Ivoti", 1),
    ("Gravataí", 1), ("Estância Velha", 1), ("Dois Irmãos", 1),
    ("Cachoeirinha", 1), ("Sapiranga", 1), ("Sapucaia do Sul", 1),
]
coords = {
    "São Leopoldo": (-29.7604, -51.1471), "Novo Hamburgo": (-29.6783, -51.1300),
    "Porto Alegre": (-30.0346, -51.2177), "Campo Bom": (-29.6772, -51.0631),
    "Canoas": (-29.9177, -51.1836), "Esteio": (-29.8607, -51.1793),
    "Ivoti": (-29.5967, -51.1569), "Gravataí": (-29.9442, -50.9925),
    "Estância Velha": (-29.6497, -51.1742), "Dois Irmãos": (-29.5872, -51.0908),
    "Cachoeirinha": (-29.9511, -51.0939), "Sapiranga": (-29.6383, -51.0064),
    "Sapucaia do Sul": (-29.8383, -51.1444),
}
rows = []
uid = 1
for cidade, qtd in unidades_raw:
    for i in range(qtd):
        lat, lon = coords[cidade]
        jitter = rng.uniform(-0.01, 0.01, 2)
        rows.append({
            "id_unidade": f"U{uid:03d}",
            "nome": f"LivePulse {cidade}" + (f" {i+1}" if qtd > 1 else ""),
            "cidade": cidade,
            "endereco": f"Av. Principal, {rng.integers(100,2000)} - {cidade}/RS",
            "latitude": round(lat + jitter[0], 6),
            "longitude": round(lon + jitter[1], 6),
            "capacidade_max": 50,
            "ativa": 1,
        })
        uid += 1
dim_unidades = pd.DataFrame(rows)
assert len(dim_unidades) == 18

# Porte: 4 grandes, 7 médias, 7 pequenas (as mesmas 5 de alto volume de antes + 2 novas viram "grandes"/"médias")
UNIDADES_GRANDES = ["U001", "U002", "U004", "U006"]          # São Leopoldo 1/2, Novo Hamburgo 1, Porto Alegre 1
UNIDADES_MEDIAS = ["U007", "U003", "U005", "U008", "U009", "U010", "U011"]  # Porto Alegre 2/3, Novo Hamburgo 2, Campo Bom, Canoas, Esteio, Ivoti
UNIDADES_PEQUENAS = ["U012", "U013", "U014", "U015", "U016", "U017", "U018"]  # Gravataí, Estância Velha, Dois Irmãos, Cachoeirinha, Sapiranga, Sapucaia do Sul + 1 extra

def get_porte(uid):
    if uid in UNIDADES_GRANDES:
        return "grande"
    elif uid in UNIDADES_MEDIAS:
        return "media"
    else:
        return "pequena"

dim_unidades["porte"] = dim_unidades["id_unidade"].apply(get_porte)
print("Distribuição de porte:")
print(dim_unidades.porte.value_counts())

# ---------------------------------------------------------------------------
# dim_especialidades — 18 no total (11 já existentes + 7 novas)
# ---------------------------------------------------------------------------
especialidades = [
    ("ESP01", "Clínica Geral / Emergência"), ("ESP02", "Pediatria"),
    ("ESP03", "Ortopedia"), ("ESP04", "Cardiologia"),
    ("ESP05", "Ginecologia"), ("ESP06", "Endocrinologia"),
    ("ESP07", "Dermatologia"), ("ESP08", "Oftalmologia"),
    ("ESP09", "Psiquiatria"), ("ESP10", "Neurologia"), ("ESP11", "Urologia"),
    ("ESP12", "Reumatologia"), ("ESP13", "Gastroenterologia"), ("ESP14", "Pneumologia"),
    ("ESP15", "Nefrologia"), ("ESP16", "Oncologia"), ("ESP17", "Infectologia"),
    ("ESP18", "Cirurgia Geral"),
]
dim_especialidades = pd.DataFrame(especialidades, columns=["id_especialidade", "nome"])
assert len(dim_especialidades) == 18

# ---------------------------------------------------------------------------
# dim_classificacao_manchester (sem mudança)
# ---------------------------------------------------------------------------
manchester = [
    ("C_VM", "vermelho", "Emergência", 5),
    ("C_LJ", "laranja", "Muito urgente", 10),
    ("C_AM", "amarelo", "Urgente", 20),
    ("C_VD", "verde", "Pouco urgente", 25),
    ("C_AZ", "azul", "Não urgente", 30),
]
dim_manchester = pd.DataFrame(manchester, columns=["id_classificacao", "cor", "nome_risco", "tempo_max_espera_min"])

# ---------------------------------------------------------------------------
# dim_calendario (sem mudança)
# ---------------------------------------------------------------------------
from datetime import date, timedelta
start = date(2026, 1, 1)
end = date(2026, 8, 27)
holidays = {date(2026,1,1), date(2026,2,16), date(2026,2,17), date(2026,4,3),
            date(2026,4,21), date(2026,5,1), date(2026,6,4)}
dias_semana_pt = ["Segunda","Terça","Quarta","Quinta","Sexta","Sábado","Domingo"]
meses_pt = ["Janeiro","Fevereiro","Março","Abril","Maio","Junho","Julho","Agosto",
            "Setembro","Outubro","Novembro","Dezembro"]
cal_rows = []
d = start
while d <= end:
    cal_rows.append({
        "data_ref": d.isoformat(), "dia_semana": dias_semana_pt[d.weekday()],
        "dia_mes": d.day, "mes": d.month, "nome_mes": meses_pt[d.month-1],
        "ano": d.year, "feriado": 1 if d in holidays else 0,
        "fim_de_semana": 1 if d.weekday() >= 5 else 0,
    })
    d += timedelta(days=1)
dim_calendario = pd.DataFrame(cal_rows)
assert len(dim_calendario) == 239

# ---------------------------------------------------------------------------
# dim_profissionais — dimensionado por porte (pares de médicos concorrentes)
# grande: 6 pares (12 médicos), 3 pares em dia / 2 em noite / 1 folga
# média:  4 pares (8 médicos),  2 pares em dia / 1 em noite / 1 folga
# pequena: 3 pares (6 médicos), 1 par em dia / 1 em noite / 1 folga (igual ao modelo original)
# ---------------------------------------------------------------------------
first_names_m = ["Carlos","João","Pedro","Lucas","Marcos","Rafael","Bruno","Diego","Felipe","André",
                  "Gustavo","Rodrigo","Thiago","Eduardo","Fernando","Vinícius","Leonardo","Daniel","Gabriel","Renato",
                  "Paulo","Ricardo","Alexandre","Fábio","Rogério","Marcelo","Sérgio","Cláudio","Roberto","Antônio",
                  "Igor","Caio","Vitor","Otávio","Henrique","Raul","Mateus","Nelson","Ivan","Hugo"]
first_names_f = ["Ana","Maria","Juliana","Fernanda","Camila","Larissa","Patrícia","Beatriz","Carla","Débora",
                  "Aline","Renata","Priscila","Vanessa","Simone","Bianca","Letícia","Tatiane","Cristina","Paula",
                  "Sandra","Márcia","Luciana","Adriana","Regina","Rosana","Vera","Sônia","Elaine","Silvia",
                  "Amanda","Isabela","Natália","Raquel","Talita","Viviane","Cíntia","Denise","Eliane","Fabíola"]
last_names = ["Silva","Souza","Oliveira","Santos","Pereira","Costa","Rodrigues","Almeida","Nascimento","Lima",
              "Araújo","Fernandes","Carvalho","Gomes","Martins","Rocha","Ribeiro","Alves","Monteiro","Barbosa",
              "Cardoso","Teixeira","Moreira","Correia","Machado","Pinto","Dias","Castro","Campos","Farias",
              "Freitas","Ramos","Gonçalves","Azevedo","Nogueira","Cavalcante","Melo","Batista","Nunes","Vieira"]

def random_name():
    fn = rng.choice(first_names_m) if rng.random() < 0.5 else rng.choice(first_names_f)
    ln = rng.choice(last_names, size=2, replace=False)
    return f"{fn} {ln[0]} {ln[1]}"

CARGO_VARIANTS = {
    "medico": ["medico", "Medico", "MÉDICO", "médico"],
    "enfermeiro": ["enfermeiro", "Enfermeiro", "ENFERMEIRO", "enfermeiro "],
    "atendente": ["atendente", "Atendente", "ATENDENTE", " atendente"],
}
def cargo_sujo(cargo_limpo):
    if rng.random() < 0.12:
        return rng.choice(CARGO_VARIANTS[cargo_limpo])
    return cargo_limpo

PARES_POR_PORTE = {"grande": 6, "media": 4, "pequena": 3}
ESPECIALIDADES_NAO_CLINICA = [e for e in dim_especialidades.id_especialidade if e != "ESP01"]

prof_rows = []
pid = 1

for u in dim_unidades.itertuples():
    n_pares = PARES_POR_PORTE[u.porte]
    for _ in range(n_pares * 2):
        tem_crm = rng.random() > 0.03
        nome = random_name()
        if rng.random() < 0.05:
            nome = f" {nome} "
        # a maioria dos médicos atende clínica geral (pronto-atendimento);
        # uma fatia também é habilitada para uma especialidade (consulta agendada)
        especialidade = "ESP01" if rng.random() < 0.6 else rng.choice(ESPECIALIDADES_NAO_CLINICA)
        prof_rows.append({
            "id_profissional": f"P{pid:04d}", "nome": nome, "cargo": cargo_sujo("medico"),
            "crm": (f"RS{rng.integers(10000,99999)}" if tem_crm else None),
            "id_especialidade": especialidade, "id_unidade_lotacao": u.id_unidade,
            "tipo_vinculo": "plantonista", "ativo": 1,
        })
        pid += 1

# backup pool — dobrado em relação ao original (24 em vez de 12)
for _ in range(24):
    prof_rows.append({
        "id_profissional": f"P{pid:04d}", "nome": random_name(), "cargo": cargo_sujo("medico"),
        "crm": f"RS{rng.integers(10000,99999)}", "id_especialidade": "ESP01",
        "id_unidade_lotacao": dim_unidades.iloc[0].id_unidade, "tipo_vinculo": "backup", "ativo": 1,
    })
    pid += 1

# enfermeiros e atendentes escalam levemente com o porte também
ENF_POR_PORTE = {"grande": 5, "media": 4, "pequena": 3}
ATE_POR_PORTE = {"grande": 8, "media": 6, "pequena": 5}

for u in dim_unidades.itertuples():
    for _ in range(ENF_POR_PORTE[u.porte]):
        nome = random_name()
        if rng.random() < 0.05:
            nome = f" {nome} "
        prof_rows.append({
            "id_profissional": f"P{pid:04d}", "nome": nome, "cargo": cargo_sujo("enfermeiro"),
            "crm": None, "id_especialidade": None,
            "id_unidade_lotacao": u.id_unidade, "tipo_vinculo": "fixo", "ativo": 1,
        })
        pid += 1

    for _ in range(ATE_POR_PORTE[u.porte]):
        nome = random_name()
        if rng.random() < 0.05:
            nome = f" {nome} "
        prof_rows.append({
            "id_profissional": f"P{pid:04d}", "nome": nome, "cargo": cargo_sujo("atendente"),
            "crm": None, "id_especialidade": None,
            "id_unidade_lotacao": u.id_unidade, "tipo_vinculo": "fixo", "ativo": 1,
        })
        pid += 1

dim_profissionais = pd.DataFrame(prof_rows)
print(f"\ndim_profissionais total: {len(dim_profissionais)}")
print(dim_profissionais[dim_profissionais.cargo.str.lower().str.strip() == 'medico'].shape[0], "médicos")
print(dim_profissionais.groupby(dim_profissionais.cargo.str.lower().str.strip()).size())

dim_unidades.to_pickle("dim_unidades_v3.pkl")
dim_especialidades.to_pickle("dim_especialidades_v3.pkl")
dim_manchester.to_pickle("dim_manchester_v3.pkl")
dim_calendario.to_pickle("dim_calendario_v3.pkl")
dim_profissionais.to_pickle("dim_profissionais_v3.pkl")
print("\nOK — Parte 1 concluída")

"""
LivePulse v3 — Parte 6: fato_avaliacoes (mesmas regras exatas de sempre)
"""
import hashlib
import numpy as np
import pandas as pd

rng = np.random.default_rng(4242)

pronto = pd.read_csv("fato_atendimentos_v3.csv")
agendado = pd.read_csv("fato_atendimentos_agendados_v3.csv")

for col in pronto.columns:
    if col not in agendado.columns:
        agendado[col] = None

fato_atendimentos = pd.concat([pronto, agendado[pronto.columns]], ignore_index=True)
print("Total combinado:", len(fato_atendimentos))
print(fato_atendimentos.tipo_atendimento.value_counts())

elegiveis = fato_atendimentos[fato_atendimentos["ts_alta_medica"].notna()].copy()
respondeu_mask = rng.random(len(elegiveis)) < 0.75
avaliados = elegiveis[respondeu_mask].copy()
n = len(avaliados)
print("\nElegíveis:", len(elegiveis), "| Avaliações:", n)

def nota_base_0_10():
    r = rng.random()
    if r < 0.05:
        return int(rng.integers(0, 5))
    elif r < 0.15:
        return int(rng.integers(5, 7))
    elif r < 0.55:
        return int(rng.integers(7, 9))
    else:
        return int(rng.integers(9, 11))

notas_medico = [nota_base_0_10() for _ in range(n)]
notas_enf = [nota_base_0_10() for _ in range(n)]
notas_rec = [nota_base_0_10() for _ in range(n)]
is_pronto = (avaliados["tipo_atendimento"] == "pronto_atendimento").to_numpy()

avaliados["atendimento_medico"] = notas_medico
avaliados["atendimento_enfermagem"] = np.where(is_pronto, notas_enf, None)
avaliados["atendimento_recepcao"] = np.where(is_pronto, notas_rec, None)
avaliados["id_avaliacao"] = [hashlib.md5(f"aval_{x}".encode()).hexdigest() for x in avaliados["id_atendimento"]]

result = pd.DataFrame({
    "id_avaliacao": avaliados["id_avaliacao"], "id_atendimento": avaliados["id_atendimento"],
    "id_medico": avaliados["id_medico"], "id_enfermeiro_triagem": avaliados["id_enfermeiro_triagem"],
    "id_atendente_abertura": avaliados["id_atendente_abertura"], "id_unidade": avaliados["id_unidade"],
    "atendimento_medico": avaliados["atendimento_medico"], "atendimento_enfermagem": avaliados["atendimento_enfermagem"],
    "atendimento_recepcao": avaliados["atendimento_recepcao"], "comentario": None,
    "dt_avaliacao": pd.to_datetime(avaliados["ts_alta_medica"]) + pd.to_timedelta(rng.uniform(0, 3, size=n), unit="D"),
})
result = result.reset_index(drop=True)

idx = np.arange(len(result))
rng.shuffle(idx)
sl = idx[: int(len(result) * 0.025)]
def corromper(id_str):
    if rng.random() < 0.5:
        return id_str[:-4]
    else:
        pos = rng.integers(0, len(id_str))
        return id_str[:pos] + rng.choice(list("0123456789abcdef")) + id_str[pos+1:]
result.loc[sl, "id_atendimento"] = [corromper(x) for x in result.loc[sl, "id_atendimento"]]

result["atendimento_medico"] = result["atendimento_medico"].astype(float)  # zero nulo, zero fora de faixa — regra fechada

comment_pool = [
    "Atendimento rápido, gostei muito!", "Esperei mais do que o esperado.",
    "Equipe muito atenciosa.", "Poderia ser mais rápido.", "Excelente atendimento médico.",
    "Recepção um pouco confusa.", "Tudo certo, sem reclamações.", None, None, None, None,
]
result["comentario"] = rng.choice(comment_pool, size=len(result))

result.to_csv("fato_avaliacoes_v3_final.csv", index=False)
print("\nfato_avaliacoes final:", len(result))
print("Nulos em atendimento_medico:", result.atendimento_medico.isna().sum())
merged = result.merge(avaliados[["id_atendimento", "tipo_atendimento"]], on="id_atendimento", how="left")
print(merged.groupby("tipo_atendimento").agg(total=("id_avaliacao","count"), com_enf=("atendimento_enfermagem", lambda s: s.notna().sum())))

"""
LivePulse — Gerador: dim_pacientes (150k, ~2% suja)
Reaproveita exatamente o mesmo pool de hash já usado em todas as tabelas de
fato (paciente_0 .. paciente_149999), garantindo vínculo perfeito sem
precisar alterar nenhuma tabela existente.
"""
import hashlib
import numpy as np
import pandas as pd
from datetime import date, timedelta

rng = np.random.default_rng(999)

N_PACIENTES = 150_000
REFERENCIA = date(2026, 8, 27)  # "hoje" da simulação

# ---------------------------------------------------------------------------
# pool de nomes
# ---------------------------------------------------------------------------
first_names_m = ["Carlos","João","Pedro","Lucas","Marcos","Rafael","Bruno","Diego","Felipe","André",
                  "Gustavo","Rodrigo","Thiago","Eduardo","Fernando","Vinícius","Leonardo","Daniel","Gabriel","Renato",
                  "Paulo","Ricardo","Alexandre","Fábio","Rogério","Marcelo","Sérgio","Cláudio","Roberto","Antônio"]
first_names_f = ["Ana","Maria","Juliana","Fernanda","Camila","Larissa","Patrícia","Beatriz","Carla","Débora",
                  "Aline","Renata","Priscila","Vanessa","Simone","Bianca","Letícia","Tatiane","Cristina","Paula",
                  "Sandra","Márcia","Luciana","Adriana","Regina","Rosana","Vera","Sônia","Elaine","Silvia"]
last_names = ["Silva","Souza","Oliveira","Santos","Pereira","Costa","Rodrigues","Almeida","Nascimento","Lima",
              "Araújo","Fernandes","Carvalho","Gomes","Martins","Rocha","Ribeiro","Alves","Monteiro","Barbosa",
              "Cardoso","Teixeira","Moreira","Correia","Machado","Pinto","Dias","Castro","Campos","Farias"]

# ---------------------------------------------------------------------------
# ruas e bairros fictícios, cidades reaproveitadas do modelo de unidades
# ---------------------------------------------------------------------------
cidades_rs = ["São Leopoldo", "Novo Hamburgo", "Porto Alegre", "Campo Bom", "Canoas", "Esteio",
              "Ivoti", "Gravataí", "Estância Velha", "Dois Irmãos", "Cachoeirinha", "Sapiranga", "Sapucaia do Sul"]

nomes_ruas = ["Av. Brasil", "Rua das Flores", "Av. Farrapos", "Rua XV de Novembro", "Rua Sete de Setembro",
              "Av. Presidente Vargas", "Rua João Pessoa", "Rua Marechal Deodoro", "Av. Nações Unidas",
              "Rua General Osório", "Rua Independência", "Av. Getúlio Vargas", "Rua Bento Gonçalves",
              "Rua Duque de Caxias", "Av. Industrial"]

bairros = ["Centro", "São José", "Rio Branco", "Fátima", "Boa Vista", "Vila Nova", "Jardim América",
           "Santo Afonso", "Scharlau", "Feitoria", "Hamburgo Velho", "Canudos", "Guarani", "Roselândia",
           "Niterói", "Mathias Velho", "Igara", "Harmonia"]

email_domains = ["gmail.com", "hotmail.com", "outlook.com", "yahoo.com.br", "uol.com.br"]

def gerar_nome():
    if rng.random() < 0.5:
        fn = rng.choice(first_names_m)
        sexo = "M"
    else:
        fn = rng.choice(first_names_f)
        sexo = "F"
    ln = rng.choice(last_names, size=2, replace=False)
    return f"{fn} {ln[0]} {ln[1]}", sexo

def gerar_cpf():
    nums = list(rng.integers(0, 10, size=9))
    s = sum(n * (10 - i) for i, n in enumerate(nums))
    d1 = 11 - (s % 11)
    d1 = 0 if d1 >= 10 else d1
    nums.append(d1)
    s = sum(n * (11 - i) for i, n in enumerate(nums))
    d2 = 11 - (s % 11)
    d2 = 0 if d2 >= 10 else d2
    nums.append(d2)
    n = "".join(str(x) for x in nums)
    return f"{n[0:3]}.{n[3:6]}.{n[6:9]}-{n[9:11]}"

def gerar_data_nascimento():
    idade_anos = int(rng.integers(0, 96))
    dias_extra = int(rng.integers(0, 365))
    dt = REFERENCIA - timedelta(days=idade_anos * 365 + dias_extra)
    return dt, idade_anos

def gerar_telefone():
    ddd = rng.choice([51, 51, 51, 51, 51, 21, 11])  # RMPA majoritariamente DDD 51
    return f"({ddd}) 9{rng.integers(1000,9999)}-{rng.integers(1000,9999)}"

def gerar_email(nome):
    partes = nome.lower().replace(" ", ".")
    dominio = rng.choice(email_domains)
    sufixo = rng.integers(1, 999)
    return f"{partes}{sufixo}@{dominio}"

# ---------------------------------------------------------------------------
# geração principal
# ---------------------------------------------------------------------------
rows = []
for i in range(N_PACIENTES):
    id_paciente = hashlib.sha256(f"paciente_{i}".encode()).hexdigest()[:40]
    nome, sexo = gerar_nome()
    cpf = gerar_cpf()
    data_nasc, idade = gerar_data_nascimento()
    cidade = rng.choice(cidades_rs)
    rua = f"{rng.choice(nomes_ruas)}, {rng.integers(1, 3000)}"
    bairro = rng.choice(bairros)
    telefone = gerar_telefone()
    email = gerar_email(nome)

    rows.append({
        "id_paciente": id_paciente,
        "nome": nome,
        "cpf": cpf,
        "sexo": sexo,
        "data_nascimento": data_nasc,
        "idade": idade,
        "rua": rua,
        "bairro": bairro,
        "cidade": cidade,
        "estado": "RS",
        "telefone": telefone,
        "email": email,
    })

dim_pacientes = pd.DataFrame(rows)
n = len(dim_pacientes)
print("dim_pacientes (antes da sujeira):", n)

# ---------------------------------------------------------------------------
# injeção de sujeira (~2% no total, espalhada em tipos de defeito variados)
# ---------------------------------------------------------------------------
idx = np.arange(n)
rng.shuffle(idx)
cursor = 0
alvo_sujo = int(n * 0.02)  # ~3000 registros
fatia = alvo_sujo // 6

# 1) CPF inválido (dígito verificador errado / padrão repetido)
sl = idx[cursor: cursor + fatia]; cursor += len(sl)
def cpf_invalido():
    if rng.random() < 0.5:
        d = str(rng.integers(0, 10))
        return f"{d*3}.{d*3}.{d*3}-{d*2}"  # tipo 111.111.111-11
    else:
        n_ = "".join(str(x) for x in rng.integers(0, 10, size=11))
        return f"{n_[0:3]}.{n_[3:6]}.{n_[6:9]}-{n_[9:11]}"  # dígitos verificadores incorretos
dim_pacientes.loc[sl, "cpf"] = [cpf_invalido() for _ in sl]

# 2) email nulo
sl = idx[cursor: cursor + fatia]; cursor += len(sl)
dim_pacientes.loc[sl, "email"] = None

# 3) telefone nulo
sl = idx[cursor: cursor + fatia]; cursor += len(sl)
dim_pacientes.loc[sl, "telefone"] = None

# 4) idade inconsistente com data_nascimento (campo derivado que ficou desatualizado)
sl = idx[cursor: cursor + fatia]; cursor += len(sl)
dim_pacientes.loc[sl, "idade"] = dim_pacientes.loc[sl, "idade"] + rng.integers(-5, 6, size=len(sl))

# 5) sexo ausente/inconsistente
sl = idx[cursor: cursor + fatia]; cursor += len(sl)
dim_pacientes.loc[sl, "sexo"] = rng.choice([None, "", "m", "f", "X"], size=len(sl))

# 6) endereço com espaços/formatação inconsistente
sl = idx[cursor: cursor + fatia]; cursor += len(sl)
dim_pacientes.loc[sl, "cidade"] = dim_pacientes.loc[sl, "cidade"].apply(lambda c: f"  {c.upper()}  ")
dim_pacientes.loc[sl, "bairro"] = dim_pacientes.loc[sl, "bairro"].apply(lambda b: b.lower())

dim_pacientes.to_csv("dim_pacientes.csv", index=False)

print("Total sujo injetado:", cursor, f"({round(100*cursor/n,2)}%)")
print("\nAmostra:")
print(dim_pacientes.head(3).T)
print("\nValidação de vínculo (deve ser True):")
print("id_paciente bate com o hash de paciente_0:",
      dim_pacientes.iloc[0].id_paciente == hashlib.sha256("paciente_0".encode()).hexdigest()[:40])

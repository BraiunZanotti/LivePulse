# LivePulse

Plataforma de inteligência em tempo real para redes de saúde — conecta unidades de pronto-atendimento e estima o tempo de espera de cada uma, permitindo que o beneficiário escolha onde será atendido mais rápido, não só onde fica mais perto.

> *"A previsibilidade na saúde salva vidas."*

**FIAP Challenge — Sprint 2 — Ciência de Dados**
Braiun Zanotti de Oliveira · RM 570227 · Turma 1TSCO

---

## Arquitetura

```
Oracle Database (simula sistema hospitalar)
  → Docker + Apache Airflow
    → DAG 1: extrai Oracle → Google Cloud Storage → BigQuery (raw)
      → [Asset do Airflow dispara automaticamente]
    → DAG 2: dbt Silver (tratamento de qualidade) → dbt Gold (regras de negócio)
      → Power BI (Import) → painéis interativos
```

**Trilha em tempo real:**

```
BigQuery Gold → Cloud Function → Cloud Scheduler (a cada 1min) → tabela live → Power BI (DirectQuery)
```

## Estrutura do repositório

| Pasta | Conteúdo |
|---|---|
| `/sql` | DDL do Oracle, scripts de expansão de estrutura, inserts de dimensão |
| `/scripts` | Geradores Python dos dados (dimensões, motor de simulação de fila, avaliações, pacientes) |
| `/dbt` | Models Silver e Gold (dbt) |
| `/pipeline` | DAGs do Airflow e `docker-compose.yaml` |
| `/cloud_function` | Código da função de atualização da fila em tempo real |
| `/docs` | Logo, apresentação, materiais de apoio |

## Volume de dados

~592 mil atendimentos · 150 mil pacientes · 18 unidades · 18 especialidades · ~170 médicos · ~444 mil avaliações

## Diferenciais técnicos

- **Dado sujo de propósito**: duplicatas, classificações inválidas, timestamps fora de ordem, injetados deliberadamente e tratados na camada Silver
- **Motor de simulação de fila com prioridade dinâmica**: cada paciente é priorizado com base em quão perto está de estourar o próprio limite de segurança (SLA) da cor de risco dele — não apenas por cor fixa
- **Pipeline 100% automatizado**: duas DAGs conectadas via Asset do Airflow
- **Trilha de tempo real genuína**: Cloud Function + Cloud Scheduler provisionados na nuvem, atualizando uma tabela a cada minuto

## Links

- Painel Lista de Espera (público): https://app.powerbi.com/view?r=eyJrIjoiZTBiNjAzNzYtZGNmNC00YmNjLThkMjktMDQ0ZGY3Njc0ZjMwIiwidCI6IjExZGJiZmUyLTg5YjgtNDU0OS1iZTEwLWNlYzM2NGU1OTU1MSIsImMiOjR9
- Painel Atendimento/Visão Geral: https://app.powerbi.com/view?r=eyJrIjoiNzMxNTVmNjUtYzk3MS00NDNmLThlY2QtYjc5ZjFlYjVmYmQwIiwidCI6IjExZGJiZmUyLTg5YjgtNDU0OS1iZTEwLWNlYzM2NGU1OTU1MSIsImMiOjR9
- Painel Tempo Real / Estimativa de Espera: https://app.powerbi.com/view?r=eyJrIjoiMjM5YTk3NGEtNzJhYS00M2RlLTgxNjMtNGU4NGViZGJjZGQ5IiwidCI6IjExZGJiZmUyLTg5YjgtNDU0OS1iZTEwLWNlYzM2NGU1OTU1MSIsImMiOjR9
- Vídeo pitch: *adicionar link aqui*

## Roadmap futuro

- Machine Learning para previsão de ocupação e disponibilidade
- Change Data Capture via Google Cloud Datastream
- Migração da camada de transformação para PySpark/Dataproc em escala nacional
- Segmentação de tempo de espera Pediátrico/Adulto na fila ao vivo

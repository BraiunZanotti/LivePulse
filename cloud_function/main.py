"""
LivePulse — Cloud Function: calcula o snapshot da fila ao vivo e grava
em livepulse_live.fila_atual.

Referência de "agora": como nosso dataset é uma simulação congelada em
27/08/2026, usamos esse ponto fixo como referência (não o relógio real do
servidor) — isso é o correto dado que os dados representam esse instante.
Em produção com dado real do Tasy, essa constante sairia e usaríamos
CURRENT_TIMESTAMP() de verdade.

Segmentação Pediátrico/Adulto: a fila à frente de cada paciente conta só
quem é da MESMA faixa etária (e cor igual/mais urgente) — não os dois
grupos misturados. Isso reflete que a atenção pediátrica costuma ser
avaliada separadamente na prática, mesmo dividindo os mesmos médicos.
"""
import functions_framework
from google.cloud import bigquery

PROJECT_ID = "livepulse-506816"
AGORA_SIMULADO = "2026-08-27 10:00:00"  # ponto de referência da simulação

QUERY = f"""
WITH fila_bruta AS (
  SELECT
    a.id_unidade,
    u.nome AS nome_unidade,
    u.porte,
    a.status_atendimento,
    m.cor,
    p.faixa_etaria_simples
  FROM `{PROJECT_ID}.livepulse_gold.gold_atendimentos` a
  LEFT JOIN `{PROJECT_ID}.livepulse_gold.gold_dim_unidades` u ON u.id_unidade = a.id_unidade
  LEFT JOIN `{PROJECT_ID}.livepulse_gold.gold_dim_classificacao_manchester` m ON m.id_classificacao = a.id_classificacao
  LEFT JOIN `{PROJECT_ID}.livepulse_gold.gold_dim_pacientes` p ON p.id_paciente = a.id_paciente_hash
  WHERE a.esta_no_local_agora = TRUE
),

medicos_agora AS (
  SELECT id_unidade, COUNT(*) AS medicos_em_loco_agora
  FROM `{PROJECT_ID}.livepulse_gold.gold_escalas`
  WHERE cargo = 'medico'
    AND em_loco = TRUE
    AND TIMESTAMP('{AGORA_SIMULADO}') BETWEEN
        TIMESTAMP(DATETIME(DT_ESCALA, hora_inicio))
        AND TIMESTAMP(DATETIME(DT_ESCALA, hora_fim))
  GROUP BY id_unidade
),

agregado AS (
  SELECT
    id_unidade,
    ANY_VALUE(nome_unidade) AS nome_unidade,
    ANY_VALUE(porte) AS porte,
    COUNTIF(status_atendimento = 'aguardando_atendimento') AS qtd_aguardando_atendimento,
    COUNTIF(status_atendimento = 'aguardando_triagem') AS qtd_aguardando_triagem,
    COUNTIF(status_atendimento = 'em_triagem') AS qtd_em_triagem,
    COUNTIF(status_atendimento = 'aguardando_atendimento_medico' AND cor = 'vermelho') AS qtd_aguardando_medico_vermelho,
    COUNTIF(status_atendimento = 'aguardando_atendimento_medico' AND cor = 'laranja') AS qtd_aguardando_medico_laranja,
    COUNTIF(status_atendimento = 'aguardando_atendimento_medico' AND cor = 'amarelo') AS qtd_aguardando_medico_amarelo,
    COUNTIF(status_atendimento = 'aguardando_atendimento_medico' AND cor = 'verde') AS qtd_aguardando_medico_verde,
    COUNTIF(status_atendimento = 'aguardando_atendimento_medico' AND cor = 'azul') AS qtd_aguardando_medico_azul,
    COUNTIF(status_atendimento = 'em_consulta') AS qtd_em_consulta,
    COUNTIF(faixa_etaria_simples = 'Pediátrico') AS qtd_pediatrico,
    COUNTIF(faixa_etaria_simples = 'Adulto') AS qtd_adulto,
    COUNT(*) AS total_no_local,

    -- fila à frente, separada por idade (mesma cor ou mais urgente, só da mesma faixa)
    COUNTIF(status_atendimento = 'aguardando_atendimento_medico' AND cor = 'vermelho' AND faixa_etaria_simples = 'Pediátrico') AS qtd_vermelho_pediatrico,
    COUNTIF(status_atendimento = 'aguardando_atendimento_medico' AND cor = 'vermelho' AND faixa_etaria_simples = 'Adulto') AS qtd_vermelho_adulto,
    COUNTIF(status_atendimento = 'aguardando_atendimento_medico' AND cor = 'laranja' AND faixa_etaria_simples = 'Pediátrico') AS qtd_laranja_pediatrico,
    COUNTIF(status_atendimento = 'aguardando_atendimento_medico' AND cor = 'laranja' AND faixa_etaria_simples = 'Adulto') AS qtd_laranja_adulto,
    COUNTIF(status_atendimento = 'aguardando_atendimento_medico' AND cor = 'amarelo' AND faixa_etaria_simples = 'Pediátrico') AS qtd_amarelo_pediatrico,
    COUNTIF(status_atendimento = 'aguardando_atendimento_medico' AND cor = 'amarelo' AND faixa_etaria_simples = 'Adulto') AS qtd_amarelo_adulto,
    COUNTIF(status_atendimento = 'aguardando_atendimento_medico' AND cor = 'verde' AND faixa_etaria_simples = 'Pediátrico') AS qtd_verde_pediatrico,
    COUNTIF(status_atendimento = 'aguardando_atendimento_medico' AND cor = 'verde' AND faixa_etaria_simples = 'Adulto') AS qtd_verde_adulto,
    COUNTIF(status_atendimento = 'aguardando_atendimento_medico' AND cor = 'azul' AND faixa_etaria_simples = 'Pediátrico') AS qtd_azul_pediatrico,
    COUNTIF(status_atendimento = 'aguardando_atendimento_medico' AND cor = 'azul' AND faixa_etaria_simples = 'Adulto') AS qtd_azul_adulto
  FROM fila_bruta
  GROUP BY id_unidade
)

SELECT
  a.id_unidade,
  a.nome_unidade,
  a.porte,
  a.qtd_aguardando_atendimento,
  a.qtd_aguardando_triagem,
  a.qtd_em_triagem,
  a.qtd_aguardando_medico_vermelho,
  a.qtd_aguardando_medico_laranja,
  a.qtd_aguardando_medico_amarelo,
  a.qtd_aguardando_medico_verde,
  a.qtd_aguardando_medico_azul,
  a.qtd_em_consulta,
  a.qtd_pediatrico,
  a.qtd_adulto,
  a.total_no_local,
  COALESCE(m.medicos_em_loco_agora, 0) AS medicos_em_loco_agora,

  -- tempo estimado geral (misturando idades, como já tínhamos)
  0.0 AS tempo_estimado_espera_vermelho_min,
  ROUND(SAFE_DIVIDE(a.qtd_aguardando_medico_laranja + a.qtd_aguardando_medico_vermelho, GREATEST(COALESCE(m.medicos_em_loco_agora,0),1)) * 25, 1) AS tempo_estimado_espera_laranja_min,
  ROUND(SAFE_DIVIDE(a.qtd_aguardando_medico_amarelo + a.qtd_aguardando_medico_laranja + a.qtd_aguardando_medico_vermelho, GREATEST(COALESCE(m.medicos_em_loco_agora,0),1)) * 25, 1) AS tempo_estimado_espera_amarelo_min,
  ROUND(SAFE_DIVIDE(a.qtd_aguardando_medico_verde + a.qtd_aguardando_medico_amarelo + a.qtd_aguardando_medico_laranja + a.qtd_aguardando_medico_vermelho, GREATEST(COALESCE(m.medicos_em_loco_agora,0),1)) * 25, 1) AS tempo_estimado_espera_verde_min,
  ROUND(SAFE_DIVIDE(a.total_no_local, GREATEST(COALESCE(m.medicos_em_loco_agora,0),1)) * 25, 1) AS tempo_estimado_espera_azul_min,

  ROUND((
    0.0 +
    ROUND(SAFE_DIVIDE(a.qtd_aguardando_medico_laranja + a.qtd_aguardando_medico_vermelho, GREATEST(COALESCE(m.medicos_em_loco_agora,0),1)) * 25, 1) +
    ROUND(SAFE_DIVIDE(a.qtd_aguardando_medico_amarelo + a.qtd_aguardando_medico_laranja + a.qtd_aguardando_medico_vermelho, GREATEST(COALESCE(m.medicos_em_loco_agora,0),1)) * 25, 1) +
    ROUND(SAFE_DIVIDE(a.qtd_aguardando_medico_verde + a.qtd_aguardando_medico_amarelo + a.qtd_aguardando_medico_laranja + a.qtd_aguardando_medico_vermelho, GREATEST(COALESCE(m.medicos_em_loco_agora,0),1)) * 25, 1) +
    ROUND(SAFE_DIVIDE(a.total_no_local, GREATEST(COALESCE(m.medicos_em_loco_agora,0),1)) * 25, 1)
  ) / 5, 2) AS tempo_medio_espera_min,

  -- contagens da fila à frente, por cor E por idade (pra transparência/auditoria)
  a.qtd_vermelho_pediatrico AS qtd_aguardando_medico_vermelho_pediatrico,
  a.qtd_vermelho_adulto AS qtd_aguardando_medico_vermelho_adulto,
  a.qtd_laranja_pediatrico AS qtd_aguardando_medico_laranja_pediatrico,
  a.qtd_laranja_adulto AS qtd_aguardando_medico_laranja_adulto,
  a.qtd_amarelo_pediatrico AS qtd_aguardando_medico_amarelo_pediatrico,
  a.qtd_amarelo_adulto AS qtd_aguardando_medico_amarelo_adulto,
  a.qtd_verde_pediatrico AS qtd_aguardando_medico_verde_pediatrico,
  a.qtd_verde_adulto AS qtd_aguardando_medico_verde_adulto,
  a.qtd_azul_pediatrico AS qtd_aguardando_medico_azul_pediatrico,
  a.qtd_azul_adulto AS qtd_aguardando_medico_azul_adulto,

  -- tempo médio de espera, SEPARADO por idade (a peça nova de verdade)
  ROUND((
    0.0 +
    ROUND(SAFE_DIVIDE(a.qtd_laranja_pediatrico + a.qtd_vermelho_pediatrico, GREATEST(COALESCE(m.medicos_em_loco_agora,0),1)) * 25, 1) +
    ROUND(SAFE_DIVIDE(a.qtd_amarelo_pediatrico + a.qtd_laranja_pediatrico + a.qtd_vermelho_pediatrico, GREATEST(COALESCE(m.medicos_em_loco_agora,0),1)) * 25, 1) +
    ROUND(SAFE_DIVIDE(a.qtd_verde_pediatrico + a.qtd_amarelo_pediatrico + a.qtd_laranja_pediatrico + a.qtd_vermelho_pediatrico, GREATEST(COALESCE(m.medicos_em_loco_agora,0),1)) * 25, 1) +
    ROUND(SAFE_DIVIDE(a.qtd_pediatrico, GREATEST(COALESCE(m.medicos_em_loco_agora,0),1)) * 25, 1)
  ) / 5, 2) AS tempo_medio_espera_pediatrico_min,

  ROUND((
    0.0 +
    ROUND(SAFE_DIVIDE(a.qtd_laranja_adulto + a.qtd_vermelho_adulto, GREATEST(COALESCE(m.medicos_em_loco_agora,0),1)) * 25, 1) +
    ROUND(SAFE_DIVIDE(a.qtd_amarelo_adulto + a.qtd_laranja_adulto + a.qtd_vermelho_adulto, GREATEST(COALESCE(m.medicos_em_loco_agora,0),1)) * 25, 1) +
    ROUND(SAFE_DIVIDE(a.qtd_verde_adulto + a.qtd_amarelo_adulto + a.qtd_laranja_adulto + a.qtd_vermelho_adulto, GREATEST(COALESCE(m.medicos_em_loco_agora,0),1)) * 25, 1) +
    ROUND(SAFE_DIVIDE(a.qtd_adulto, GREATEST(COALESCE(m.medicos_em_loco_agora,0),1)) * 25, 1)
  ) / 5, 2) AS tempo_medio_espera_adulto_min,

  DATETIME(CURRENT_TIMESTAMP(), "America/Sao_Paulo") AS timestamp_snapshot
FROM agregado a
LEFT JOIN medicos_agora m ON m.id_unidade = a.id_unidade
"""


@functions_framework.http
def atualizar_fila_atual(request):
    """Ponto de entrada HTTP da Cloud Function."""
    client = bigquery.Client(project=PROJECT_ID)

    job_config = bigquery.QueryJobConfig(
        destination=f"{PROJECT_ID}.livepulse_live.fila_atual",
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
    )
    query_job = client.query(QUERY, job_config=job_config)
    query_job.result()

    return {
        "status": "ok",
        "linhas_atualizadas": query_job.num_dml_affected_rows or "N/A (query destino)",
        "mensagem": "fila_atual atualizada com sucesso",
    }, 200

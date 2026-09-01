select
    a.id_unidade,
    m.cor,
    m.tempo_max_espera_min as sla_max_min,
    date_trunc(date(a.ts_chegada_totem), month) as mes_referencia,
    count(*) as total_atendimentos,
    round(avg(timestamp_diff(a.ts_inicio_atendimento_medico, a.ts_fim_triagem, minute)), 1) as tempo_medio_espera_min,
    countif(timestamp_diff(a.ts_inicio_atendimento_medico, a.ts_fim_triagem, minute) <= m.tempo_max_espera_min) as qtd_dentro_sla,
    round(100.0 * countif(timestamp_diff(a.ts_inicio_atendimento_medico, a.ts_fim_triagem, minute) <= m.tempo_max_espera_min) / count(*), 1) as pct_dentro_sla
from {{ ref('stg_atendimentos') }} a
join {{ ref('stg_classificacao_manchester') }} m on m.id_classificacao = a.id_classificacao
group by a.id_unidade, m.cor, m.tempo_max_espera_min, mes_referencia
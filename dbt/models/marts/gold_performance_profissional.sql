select
    p.id_profissional,
    p.nome,
    p.id_unidade_lotacao,
    date_trunc(date(a.ts_chegada_totem), month) as mes_referencia,
    count(*) as total_atendimentos,
    round(avg(timestamp_diff(a.ts_fim_atendimento, a.ts_inicio_atendimento_medico, minute)), 1) as tempo_medio_consulta_min,
    round(avg(v.atendimento_medico), 2) as nota_media_atendimento_medico,
    round(avg(v.atendimento_enfermagem), 2) as nota_media_atendimento_enfermagem,
    round(avg(v.atendimento_recepcao), 2) as nota_media_atendimento_recepcao,
    count(v.id_atendimento) as total_avaliacoes
from {{ ref('stg_atendimentos') }} a
join {{ ref('stg_profissionais') }} p on p.id_profissional = a.id_medico
left join {{ ref('stg_avaliacoes') }} v on v.id_atendimento = a.id_atendimento
group by p.id_profissional, p.nome, p.id_unidade_lotacao, mes_referencia
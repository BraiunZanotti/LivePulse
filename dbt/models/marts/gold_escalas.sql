select
    e.id_unidade,
    e.id_profissional,
    p.cargo,
    p.nome as nome_profissional,
    e.data_ref as DT_ESCALA,
    e.hora_inicio,
    e.hora_fim,
    e.em_loco,
    e.profissional_existe,
    e.ordem_horario_valida,
    time_diff(e.hora_fim, e.hora_inicio, minute) / 60.0 as horas_trabalhadas
from {{ ref('stg_escalas') }} e
left join {{ ref('stg_profissionais') }} p on p.id_profissional = e.id_profissional
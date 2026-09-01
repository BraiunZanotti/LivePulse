with base as (
    select
        id_unidade,
        id_profissional,
        safe_cast(data_ref as date) as data_ref,
        hora_inicio,
        hora_fim,
        em_loco = '1' as em_loco,
        regexp_contains(hora_inicio, r'^([01]\d|2[0-3]):[0-5]\d:[0-5]\d$') as hora_inicio_valida,
        regexp_contains(hora_fim, r'^([01]\d|2[0-3]):[0-5]\d:[0-5]\d$') as hora_fim_valida
    from {{ source('raw', 'fato_escalas') }}
),

enriquecido as (
    select
        b.*,
        p.id_profissional is not null as profissional_existe,
        case
            when b.hora_inicio_valida and b.hora_fim_valida
                then safe_cast(b.hora_inicio as time) < safe_cast(b.hora_fim as time)
            else null
        end as ordem_horario_valida
    from base b
    left join {{ ref('stg_profissionais') }} p using (id_profissional)
)

select
    id_unidade,
    id_profissional,
    data_ref,
    safe_cast(hora_inicio as time) as hora_inicio,
    safe_cast(hora_fim as time) as hora_fim,
    em_loco,
    profissional_existe,
    ordem_horario_valida
from enriquecido
where hora_inicio_valida
  and hora_fim_valida
  and profissional_existe
  and coalesce(ordem_horario_valida, true)
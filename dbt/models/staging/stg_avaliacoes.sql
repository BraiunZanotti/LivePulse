select
    v.id_avaliacao,
    v.id_atendimento,
    v.id_medico,
    v.id_enfermeiro_triagem,
    v.id_atendente_abertura,
    v.id_unidade,
    safe_cast(v.dt_avaliacao as timestamp) as dt_avaliacao,
    a.tipo_atendimento,
    case when safe_cast(v.atendimento_medico as float64) between 0 and 10
        then safe_cast(v.atendimento_medico as float64) else null end as atendimento_medico,
    case when safe_cast(v.atendimento_enfermagem as float64) between 0 and 10
        then safe_cast(v.atendimento_enfermagem as float64) else null end as atendimento_enfermagem,
    case when safe_cast(v.atendimento_recepcao as float64) between 0 and 10
        then safe_cast(v.atendimento_recepcao as float64) else null end as atendimento_recepcao,
    case
        when a.tipo_atendimento = 'consulta_agendada' then
            case when safe_cast(v.atendimento_medico as float64) between 0 and 10
                then safe_cast(v.atendimento_medico as float64) else null end
        else
            case when safe_cast(v.atendimento_medico as float64) between 0 and 10
                     and safe_cast(v.atendimento_enfermagem as float64) between 0 and 10
                     and safe_cast(v.atendimento_recepcao as float64) between 0 and 10
                then round((
                    safe_cast(v.atendimento_medico as float64) +
                    safe_cast(v.atendimento_enfermagem as float64) +
                    safe_cast(v.atendimento_recepcao as float64)
                ) / 3, 2)
                else null
            end
    end as nota_media,
    nullif(v.comentario, '') as comentario
from {{ source('raw', 'fato_avaliacoes') }} v
inner join {{ ref('stg_atendimentos') }} a on a.id_atendimento = v.id_atendimento
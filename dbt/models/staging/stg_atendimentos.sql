with base as (
    select
        id_atendimento,
        id_unidade,
        id_paciente_hash,
        senha,
        safe_cast(ts_chegada_totem as timestamp) as ts_chegada_totem,
        nullif(id_atendente_abertura, '') as id_atendente_abertura,
        safe_cast(ts_abertura_atendimento as timestamp) as ts_abertura_atendimento,
        nullif(id_enfermeiro_triagem, '') as id_enfermeiro_triagem,
        safe_cast(ts_inicio_triagem as timestamp) as ts_inicio_triagem,
        safe_cast(ts_fim_triagem as timestamp) as ts_fim_triagem,
        nullif(id_classificacao, '') as id_classificacao_raw,
        nullif(id_medico, '') as id_medico,
        safe_cast(ts_chamada_medico as timestamp) as ts_chamada_medico,
        safe_cast(ts_inicio_atendimento_medico as timestamp) as ts_inicio_atendimento_medico,
        safe_cast(ts_fim_atendimento as timestamp) as ts_fim_atendimento,
        safe_cast(ts_alta_medica as timestamp) as ts_alta_medica,
        safe_cast(ts_alta_administrativa as timestamp) as ts_alta_administrativa,
        coalesce(nullif(tipo_atendimento, ''), 'pronto_atendimento') as tipo_atendimento,
        nullif(id_especialidade, '') as id_especialidade,
        nullif(id_agendamento, '') as id_agendamento
    from {{ source('raw', 'fato_atendimentos') }}
),

deduplicado as (
    select *,
        row_number() over (
            partition by id_unidade, id_paciente_hash, date(ts_chegada_totem)
            order by ts_chegada_totem
        ) as ordem_visita_dia
    from base
),

enriquecido as (
    select
        d.* except(ordem_visita_dia, id_classificacao_raw),
        u.id_unidade is not null as unidade_valida,
        m.id_classificacao is not null as classificacao_valida,
        case when m.id_classificacao is not null then d.id_classificacao_raw else null end as id_classificacao,
        coalesce(d.ts_inicio_triagem >= d.ts_abertura_atendimento, true) as timestamps_consistentes
    from deduplicado d
    left join {{ ref('stg_unidades') }} u on u.id_unidade = d.id_unidade
    left join {{ ref('stg_classificacao_manchester') }} m on m.id_classificacao = d.id_classificacao_raw
    where d.ordem_visita_dia = 1
)

select
    id_atendimento, id_unidade, id_paciente_hash, senha,
    tipo_atendimento, id_especialidade, id_agendamento,
    ts_chegada_totem, id_atendente_abertura, ts_abertura_atendimento,
    id_enfermeiro_triagem, ts_inicio_triagem, ts_fim_triagem,
    id_classificacao, id_medico,
    ts_chamada_medico, ts_inicio_atendimento_medico, ts_fim_atendimento,
    ts_alta_medica, ts_alta_administrativa,
    unidade_valida, classificacao_valida, timestamps_consistentes,
    id_medico is null and ts_inicio_atendimento_medico is not null as medico_ausente,
    case
        when tipo_atendimento = 'consulta_agendada' then
            case
                when ts_chegada_totem is not null and ts_inicio_atendimento_medico is null then 'aguardando_atendimento_medico'
                when ts_inicio_atendimento_medico is not null and ts_alta_medica is null then 'em_consulta'
                when ts_alta_medica is not null then 'finalizado'
            end
        else
            case
                when ts_chegada_totem is not null and ts_abertura_atendimento is null then 'aguardando_atendimento'
                when ts_abertura_atendimento is not null and ts_inicio_triagem is null then 'aguardando_triagem'
                when ts_inicio_triagem is not null and ts_fim_triagem is null then 'em_triagem'
                when ts_fim_triagem is not null and ts_inicio_atendimento_medico is null then 'aguardando_atendimento_medico'
                when ts_inicio_atendimento_medico is not null and ts_alta_medica is null then 'em_consulta'
                when ts_alta_medica is not null then 'finalizado'
            end
    end as status_atendimento
from enriquecido
where unidade_valida
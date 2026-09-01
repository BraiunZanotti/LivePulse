select
    id_lista_espera,
    id_paciente_hash,
    id_especialidade,
    id_unidade_desejada,
    safe_cast(dt_entrada_lista as timestamp) as dt_entrada_lista,
    safe_cast(dt_saida_lista as timestamp) as dt_saida_lista,
    safe_cast(dt_consulta_agendada as timestamp) as dt_consulta_agendada,
    nullif(id_agendamento, '') as id_agendamento,
    status
from {{ source('raw', 'fato_lista_espera_agendamento') }}
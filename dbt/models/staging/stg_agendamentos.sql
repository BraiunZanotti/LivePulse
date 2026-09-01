select
    id_agendamento,
    id_unidade,
    id_medico,
    id_especialidade,
    id_paciente_hash,
    safe_cast(dt_agendada as timestamp) as dt_agendada,
    origem_agendamento,
    nullif(id_lista_espera, '') as id_lista_espera,
    status
from {{ source('raw', 'fato_agendamentos') }}
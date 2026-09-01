select
    id_agendamento,
    id_unidade,
    id_medico,
    id_especialidade,
    id_paciente_hash,
    origem_agendamento,
    id_lista_espera,
    status,
    dt_agendada as DT_AGENDADA
from {{ ref('stg_agendamentos') }}
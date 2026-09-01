select
    id_lista_espera,
    id_paciente_hash,
    id_especialidade,
    id_unidade_desejada,
    id_agendamento,
    status,
    dt_entrada_lista as DT_ENTRADA_LISTA,
    dt_saida_lista as DT_SAIDA_LISTA,
    dt_consulta_agendada as DT_CONSULTA_AGENDADA
from {{ ref('stg_lista_espera') }}
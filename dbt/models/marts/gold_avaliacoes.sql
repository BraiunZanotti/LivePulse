select
    id_avaliacao,
    id_atendimento,
    id_medico,
    id_enfermeiro_triagem,
    id_atendente_abertura,
    id_unidade,
    tipo_atendimento,
    format_timestamp('%d/%m/%Y', dt_avaliacao) as DT_AVALIACAO,
    atendimento_medico,
    atendimento_enfermagem,
    atendimento_recepcao,
    nota_media,
    comentario
from {{ ref('stg_avaliacoes') }}
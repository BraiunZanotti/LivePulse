select
    id_unidade,
    count(*) as qtd_pessoas_no_local,
    countif(status_atendimento != 'finalizado') as qtd_em_atendimento_clinico,
    countif(status_atendimento = 'finalizado') as qtd_pos_atendimento_no_local,
    countif(status_atendimento = 'aguardando_atendimento') as qtd_aguardando_atendimento,
    countif(status_atendimento = 'aguardando_triagem') as qtd_aguardando_triagem,
    countif(status_atendimento = 'em_triagem') as qtd_em_triagem,
    countif(status_atendimento = 'aguardando_atendimento_medico') as qtd_aguardando_medico,
    countif(status_atendimento = 'em_consulta') as qtd_em_consulta
from {{ ref('stg_atendimentos') }}
where ts_chegada_totem is not null
  and ts_alta_administrativa is null
group by id_unidade
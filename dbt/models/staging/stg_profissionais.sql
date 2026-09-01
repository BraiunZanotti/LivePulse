select
    id_profissional,
    trim(nome) as nome,
    lower(trim(cargo)) as cargo,
    nullif(trim(crm), '') as crm,
    nullif(id_especialidade, '') as id_especialidade,
    id_unidade_lotacao,
    tipo_vinculo,
    ativo = '1' as ativo
from {{ source('raw', 'dim_profissionais') }}
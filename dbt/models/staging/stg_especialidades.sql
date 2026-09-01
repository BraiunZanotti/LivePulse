select
    id_especialidade,
    trim(nome) as nome
from {{ source('raw', 'dim_especialidades') }}
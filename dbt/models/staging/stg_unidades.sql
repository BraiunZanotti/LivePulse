select
    id_unidade,
    trim(nome) as nome,
    trim(cidade) as cidade,
    trim(endereco) as endereco,
    safe_cast(latitude as float64) as latitude,
    safe_cast(longitude as float64) as longitude,
    safe_cast(capacidade_max as int64) as capacidade_max,
    ativa = '1' as ativa,
    porte
from {{ source('raw', 'dim_unidades') }}
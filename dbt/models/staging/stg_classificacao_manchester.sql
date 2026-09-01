select
    id_classificacao,
    cor,
    nome_risco,
    safe_cast(tempo_max_espera_min as int64) as tempo_max_espera_min
from {{ source('raw', 'dim_classificacao_manchester') }}
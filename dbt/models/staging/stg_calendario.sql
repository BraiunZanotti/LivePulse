select
    safe_cast(data_ref as date) as data_ref,
    dia_semana,
    safe_cast(dia_mes as int64) as dia_mes,
    safe_cast(mes as int64) as mes,
    nome_mes,
    safe_cast(ano as int64) as ano,
    feriado = '1' as feriado,
    fim_de_semana = '1' as fim_de_semana
from {{ source('raw', 'dim_calendario') }}
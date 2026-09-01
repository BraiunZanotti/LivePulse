with base as (
    select
        id_paciente,
        trim(nome) as nome,
        cpf as cpf_original,
        regexp_replace(cpf, r'[^0-9]', '') as cpf_digitos,
        upper(trim(nullif(sexo, ''))) as sexo_raw,
        date(safe_cast(data_nascimento as timestamp)) as data_nascimento,
        safe_cast(idade as int64) as idade_informada,
        trim(rua) as rua,
        initcap(lower(trim(bairro))) as bairro,
        initcap(lower(trim(cidade))) as cidade,
        trim(estado) as estado,
        nullif(trim(telefone), '') as telefone,
        nullif(trim(email), '') as email
    from {{ source('raw', 'dim_pacientes') }}
),

validado as (
    select
        *,
        regexp_contains(cpf_original, r'^\d{3}\.\d{3}\.\d{3}-\d{2}$')
            and cpf_digitos not in (
                '00000000000','11111111111','22222222222','33333333333','44444444444',
                '55555555555','66666666666','77777777777','88888888888','99999999999'
            ) as cpf_valido,
        case when sexo_raw in ('M', 'F') then sexo_raw else null end as sexo,
        sexo_raw in ('M', 'F') as sexo_valido,
        date_diff(date '2026-08-27', data_nascimento, year) as idade_calculada
    from base
)

select
    id_paciente,
    nome,
    cpf_original as cpf,
    cpf_valido,
    sexo,
    sexo_valido,
    data_nascimento,
    idade_calculada as idade,
    abs(idade_informada - idade_calculada) <= 1 as idade_consistente,
    rua,
    bairro,
    cidade,
    estado,
    telefone,
    email,
    telefone is null as telefone_ausente,
    email is null as email_ausente
from validado
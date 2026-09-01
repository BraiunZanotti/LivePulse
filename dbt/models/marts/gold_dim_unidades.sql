select
    id_unidade,
    trim(regexp_replace(nome, r'^LivePulse\s+', '')) as nome,
    cidade,
    endereco,
    latitude,
    longitude,
    capacidade_max,
    ativa,
    porte,
    trim(concat(
        case cidade
            when 'São Leopoldo' then 'SL'
            when 'Novo Hamburgo' then 'NH'
            when 'Porto Alegre' then 'POA'
            when 'Campo Bom' then 'CBO'
            when 'Canoas' then 'CAN'
            when 'Esteio' then 'EST'
            when 'Ivoti' then 'IVO'
            when 'Gravataí' then 'GRA'
            when 'Estância Velha' then 'EVE'
            when 'Dois Irmãos' then 'DOI'
            when 'Cachoeirinha' then 'CAC'
            when 'Sapiranga' then 'SPG'
            when 'Sapucaia do Sul' then 'SPS'
            else upper(substr(cidade, 1, 3))
        end,
        ' ',
        coalesce(regexp_extract(nome, r'(\d+)$'), '')
    )) as apelido
from {{ ref('stg_unidades') }}
with cidades as (
    select * from unnest([
        struct('São Leopoldo' as cidade, -29.7604 as lat, -51.1471 as lon),
        struct('Novo Hamburgo', -29.6783, -51.1300),
        struct('Porto Alegre', -30.0346, -51.2177),
        struct('Campo Bom', -29.6772, -51.0631),
        struct('Canoas', -29.9177, -51.1836),
        struct('Esteio', -29.8607, -51.1793),
        struct('Ivoti', -29.5967, -51.1569),
        struct('Gravataí', -29.9442, -50.9925),
        struct('Estância Velha', -29.6497, -51.1742),
        struct('Dois Irmãos', -29.5872, -51.0908),
        struct('Cachoeirinha', -29.9511, -51.0939),
        struct('Sapiranga', -29.6383, -51.0064),
        struct('Sapucaia do Sul', -29.8383, -51.1444)
    ])
)

select
    c.cidade,
    u.id_unidade,
    u.nome as nome_unidade,
    u.apelido,
    round(st_distance(
        st_geogpoint(c.lon, c.lat),
        st_geogpoint(u.longitude, u.latitude)
    ) / 1000, 1) as distancia_km
from cidades c
cross join {{ ref('gold_dim_unidades') }} u
-- models/marts/gold_dim_pacientes.sql (crie este arquivo novo, se ainda não existir,
-- ou substitua o conteúdo se já existir)

select
    p.*,

    -- Faixa etária simples (Pediátrico / Adulto)
    case
        when p.idade < 13 then 'Pediátrico'
        else 'Adulto'
    end as faixa_etaria_simples,

    -- Faixa etária de 10 em 10 anos
    case
        when p.idade < 10 then '0 a 9'
        when p.idade < 20 then '10 a 19'
        when p.idade < 30 then '20 a 29'
        when p.idade < 40 then '30 a 39'
        when p.idade < 50 then '40 a 49'
        when p.idade < 60 then '50 a 59'
        when p.idade < 70 then '60 a 69'
        when p.idade < 80 then '70 a 79'
        when p.idade < 90 then '80 a 89'
        when p.idade < 101 then '90 a 99'
        else '100+'
    end as faixa_etaria_10anos,

    -- coluna auxiliar só para ordenação correta no Power BI (não exibir no visual)
    case
        when p.idade < 10 then 0
        when p.idade < 20 then 1
        when p.idade < 30 then 2
        when p.idade < 40 then 3
        when p.idade < 50 then 4
        when p.idade < 60 then 5
        when p.idade < 70 then 6
        when p.idade < 80 then 7
        when p.idade < 90 then 8
        when p.idade < 101 then 9
        else 10
    end as faixa_etaria_10anos_ordem

from {{ ref('stg_pacientes') }} p

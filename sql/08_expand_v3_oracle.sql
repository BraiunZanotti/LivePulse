-- ============================================================================
-- LIVEPULSE v3 — Ajusta estrutura e limpa para recarga completa
-- ============================================================================

-- 1) Novas colunas
ALTER TABLE dim_unidades ADD porte VARCHAR2(20);
ALTER TABLE fato_escalas ADD em_loco NUMBER(1);

-- 2) Limpa tudo que será recarregado (dim_pacientes NÃO é tocada — continua igual)
TRUNCATE TABLE fato_avaliacoes;
TRUNCATE TABLE fato_agendamentos;
TRUNCATE TABLE fato_lista_espera_agendamento;
TRUNCATE TABLE fato_atendimentos;
TRUNCATE TABLE fato_escalas;
TRUNCATE TABLE dim_profissionais;
TRUNCATE TABLE dim_especialidades;
TRUNCATE TABLE dim_unidades;

COMMIT;

-- ============================================================================
-- Depois de rodar isso:
-- 1) Rode 09_insert_dimensoes_v3.sql inteiro (F5) — popula as 5 dimensões
-- 2) Importe pelo SQL Developer (Import Data → Insert), NESSA ORDEM:
--    a) fato_escalas_v3.csv                      -> FATO_ESCALAS
--    b) fato_atendimentos_v3.csv                  -> FATO_ATENDIMENTOS
--    c) fato_atendimentos_agendados_v3.csv         -> FATO_ATENDIMENTOS (ADICIONA, não trunca de novo)
--    d) fato_avaliacoes_v3_final.csv                -> FATO_AVALIACOES
--    e) fato_agendamentos_v3.csv                     -> FATO_AGENDAMENTOS
--    f) fato_lista_espera_agendamento_v3.csv          -> FATO_LISTA_ESPERA_AGENDAMENTO
-- ============================================================================

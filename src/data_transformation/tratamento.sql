COPY (

    WITH transformado AS (
        SELECT
            -- ── Datas ────────────────────────────────────────
            TRY_STRPTIME(lpad(trim(DTOBITO),  8, '0'), '%d%m%Y')  AS DTOBITO,
            TRY_STRPTIME(lpad(trim(DTNASC),   8, '0'), '%d%m%Y')  AS DTNASC,
            year(TRY_STRPTIME(lpad(trim(DTOBITO), 8, '0'), '%d%m%Y'))  AS ANO_OBITO,
            month(TRY_STRPTIME(lpad(trim(DTOBITO), 8, '0'), '%d%m%Y')) AS MES_OBITO,

            -- ── Tipo de óbito ─────────────────────────────────
            CASE trim(TIPOBITO)
                WHEN '1' THEN 'Fetal'
                WHEN '2' THEN 'Não fetal'
            END AS TIPOBITO,

            -- ── Idade em anos (decodifica campo de 3 dígitos) ─
            CASE
                WHEN lpad(trim(IDADE),3,'0')[1] = '0' THEN TRY_CAST(lpad(trim(IDADE),3,'0')[2:3] AS DOUBLE) / (365*24)
                WHEN lpad(trim(IDADE),3,'0')[1] = '1' THEN TRY_CAST(lpad(trim(IDADE),3,'0')[2:3] AS DOUBLE) / 8760
                WHEN lpad(trim(IDADE),3,'0')[1] = '2' THEN TRY_CAST(lpad(trim(IDADE),3,'0')[2:3] AS DOUBLE) / 365
                WHEN lpad(trim(IDADE),3,'0')[1] = '3' THEN TRY_CAST(lpad(trim(IDADE),3,'0')[2:3] AS DOUBLE) / 12
                WHEN lpad(trim(IDADE),3,'0')[1] = '4' THEN TRY_CAST(lpad(trim(IDADE),3,'0')[2:3] AS DOUBLE)
                WHEN lpad(trim(IDADE),3,'0')[1] = '5' THEN 100 + TRY_CAST(lpad(trim(IDADE),3,'0')[2:3] AS DOUBLE)
            END AS IDADE_ANOS,

            -- ── Faixa etária ──────────────────────────────────
            CASE
                WHEN (CASE
                        WHEN lpad(trim(IDADE),3,'0')[1] = '4' THEN TRY_CAST(lpad(trim(IDADE),3,'0')[2:3] AS DOUBLE)
                        WHEN lpad(trim(IDADE),3,'0')[1] = '3' THEN TRY_CAST(lpad(trim(IDADE),3,'0')[2:3] AS DOUBLE)/12
                        WHEN lpad(trim(IDADE),3,'0')[1] = '2' THEN TRY_CAST(lpad(trim(IDADE),3,'0')[2:3] AS DOUBLE)/365
                        WHEN lpad(trim(IDADE),3,'0')[1] = '1' THEN TRY_CAST(lpad(trim(IDADE),3,'0')[2:3] AS DOUBLE)/8760
                        WHEN lpad(trim(IDADE),3,'0')[1] = '0' THEN TRY_CAST(lpad(trim(IDADE),3,'0')[2:3] AS DOUBLE)/(365*24)
                        WHEN lpad(trim(IDADE),3,'0')[1] = '5' THEN 100 + TRY_CAST(lpad(trim(IDADE),3,'0')[2:3] AS DOUBLE)
                      END) < 1.0/12   THEN '< 1 mês'
                WHEN (CASE
                        WHEN lpad(trim(IDADE),3,'0')[1] = '4' THEN TRY_CAST(lpad(trim(IDADE),3,'0')[2:3] AS DOUBLE)
                        WHEN lpad(trim(IDADE),3,'0')[1] = '3' THEN TRY_CAST(lpad(trim(IDADE),3,'0')[2:3] AS DOUBLE)/12
                        WHEN lpad(trim(IDADE),3,'0')[1] = '2' THEN TRY_CAST(lpad(trim(IDADE),3,'0')[2:3] AS DOUBLE)/365
                        WHEN lpad(trim(IDADE),3,'0')[1] = '1' THEN TRY_CAST(lpad(trim(IDADE),3,'0')[2:3] AS DOUBLE)/8760
                        WHEN lpad(trim(IDADE),3,'0')[1] = '0' THEN TRY_CAST(lpad(trim(IDADE),3,'0')[2:3] AS DOUBLE)/(365*24)
                        WHEN lpad(trim(IDADE),3,'0')[1] = '5' THEN 100 + TRY_CAST(lpad(trim(IDADE),3,'0')[2:3] AS DOUBLE)
                      END) < 1        THEN '1-11 meses'
                WHEN (CASE
                        WHEN lpad(trim(IDADE),3,'0')[1] = '4' THEN TRY_CAST(lpad(trim(IDADE),3,'0')[2:3] AS DOUBLE)
                        WHEN lpad(trim(IDADE),3,'0')[1] = '5' THEN 100 + TRY_CAST(lpad(trim(IDADE),3,'0')[2:3] AS DOUBLE)
                        ELSE TRY_CAST(lpad(trim(IDADE),3,'0')[2:3] AS DOUBLE)/(CASE lpad(trim(IDADE),3,'0')[1] WHEN '3' THEN 12 WHEN '2' THEN 365 WHEN '1' THEN 8760 WHEN '0' THEN (365*24) END)
                      END) < 5        THEN '1-4 anos'
                WHEN (TRY_CAST(lpad(trim(IDADE),3,'0')[2:3] AS DOUBLE)) < 10  AND lpad(trim(IDADE),3,'0')[1] = '4' THEN '5-9 anos'
                WHEN (TRY_CAST(lpad(trim(IDADE),3,'0')[2:3] AS DOUBLE)) < 20  AND lpad(trim(IDADE),3,'0')[1] = '4' THEN '10-19 anos'
                WHEN (TRY_CAST(lpad(trim(IDADE),3,'0')[2:3] AS DOUBLE)) < 30  AND lpad(trim(IDADE),3,'0')[1] = '4' THEN '20-29 anos'
                WHEN (TRY_CAST(lpad(trim(IDADE),3,'0')[2:3] AS DOUBLE)) < 40  AND lpad(trim(IDADE),3,'0')[1] = '4' THEN '30-39 anos'
                WHEN (TRY_CAST(lpad(trim(IDADE),3,'0')[2:3] AS DOUBLE)) < 50  AND lpad(trim(IDADE),3,'0')[1] = '4' THEN '40-49 anos'
                WHEN (TRY_CAST(lpad(trim(IDADE),3,'0')[2:3] AS DOUBLE)) < 60  AND lpad(trim(IDADE),3,'0')[1] = '4' THEN '50-59 anos'
                WHEN (TRY_CAST(lpad(trim(IDADE),3,'0')[2:3] AS DOUBLE)) < 70  AND lpad(trim(IDADE),3,'0')[1] = '4' THEN '60-69 anos'
                WHEN (TRY_CAST(lpad(trim(IDADE),3,'0')[2:3] AS DOUBLE)) < 80  AND lpad(trim(IDADE),3,'0')[1] = '4' THEN '70-79 anos'
                WHEN lpad(trim(IDADE),3,'0')[1] IN ('4','5')                                                        THEN '≥ 80 anos'
            END AS FAIXA_ETARIA,

            -- ── Sexo ──────────────────────────────────────────
            CASE trim(SEXO)
                WHEN '1' THEN 'Masculino' WHEN 'M' THEN 'Masculino'
                WHEN '2' THEN 'Feminino'  WHEN 'F' THEN 'Feminino'
                WHEN 'I' THEN 'Ignorado'
            END AS SEXO,

            -- ── Raça/cor ──────────────────────────────────────
            CASE trim(RACACOR)
                WHEN '1' THEN 'Branca'   WHEN '2' THEN 'Preta'
                WHEN '3' THEN 'Amarela'  WHEN '4' THEN 'Parda'
                WHEN '5' THEN 'Indígena'
            END AS RACACOR,

            -- ── Estado civil ──────────────────────────────────
            CASE trim(ESTCIV)
                WHEN '1' THEN 'Solteiro'        WHEN '2' THEN 'Casado'
                WHEN '3' THEN 'Viúvo'           WHEN '4' THEN 'Sep./Divorciado'
                WHEN '5' THEN 'União estável'   WHEN '9' THEN 'Ignorado'
            END AS ESTCIV,

            -- ── Escolaridade ──────────────────────────────────
            CASE trim(ESC2010)
                WHEN '0' THEN 'Sem escolaridade'      WHEN '1' THEN 'Fund. I'
                WHEN '2' THEN 'Fund. II'              WHEN '3' THEN 'Ensino Médio'
                WHEN '4' THEN 'Superior incompleto'   WHEN '5' THEN 'Superior completo'
                WHEN '9' THEN 'Ignorado'
            END AS ESC2010,

            -- ── Localização ───────────────────────────────────
            trim(CODMUNRES)  AS CODMUNRES,
            trim(CODMUNOCOR) AS CODMUNOCOR,
            CASE trim(LOCOCOR)
                WHEN '1' THEN 'Hospital'           WHEN '2' THEN 'Outro estab. saúde'
                WHEN '3' THEN 'Domicílio'          WHEN '4' THEN 'Via pública'
                WHEN '5' THEN 'Outro'              WHEN '9' THEN 'Ignorado'
            END AS LOCOCOR,

            -- ── CIDs ──────────────────────────────────────────
            nullif(replace(trim(CAUSABAS),   ' ', ''), '') AS CAUSABAS,
            nullif(replace(trim(CAUSABAS_O), ' ', ''), '') AS CAUSABAS_O,
            nullif(replace(trim(LINHAA),     ' ', ''), '') AS LINHAA,
            nullif(replace(trim(LINHAB),     ' ', ''), '') AS LINHAB,
            nullif(replace(trim(LINHAC),     ' ', ''), '') AS LINHAC,
            nullif(replace(trim(LINHAD),     ' ', ''), '') AS LINHAD,
            nullif(replace(trim(LINHAII),    ' ', ''), '') AS LINHAII,
            -- Capítulo CID-10 (primeira letra da causa básica)
            left(nullif(replace(trim(CAUSABAS), ' ', ''), ''), 1) AS CAP_CID10,

            -- ── Circunstância ─────────────────────────────────
            CASE trim(CIRCOBITO)
                WHEN '1' THEN 'Acidente'  WHEN '2' THEN 'Suicídio'
                WHEN '3' THEN 'Homicídio' WHEN '4' THEN 'Outro'
                WHEN '9' THEN 'Ignorado'
            END AS CIRCOBITO,

            -- ── Assistência ───────────────────────────────────
            CASE trim(ASSISTMED)
                WHEN '1' THEN 'Sim' WHEN '2' THEN 'Não' WHEN '9' THEN 'Ignorado'
            END AS ASSISTMED,
            CASE trim(NECROPSIA)
                WHEN '1' THEN 'Sim' WHEN '2' THEN 'Não' WHEN '9' THEN 'Ignorado'
            END AS NECROPSIA,

            -- ── Dados maternos/perinatais ─────────────────────
            TRY_CAST(trim(IDADEMAE) AS INTEGER) AS IDADEMAE,
            CASE trim(ESCMAE2010)
                WHEN '0' THEN 'Sem escolaridade'      WHEN '1' THEN 'Fund. I'
                WHEN '2' THEN 'Fund. II'              WHEN '3' THEN 'Ensino Médio'
                WHEN '4' THEN 'Superior incompleto'   WHEN '5' THEN 'Superior completo'
                WHEN '9' THEN 'Ignorado'
            END AS ESCMAE2010,
            CASE trim(GRAVIDEZ)
                WHEN '1' THEN 'Única'         WHEN '2' THEN 'Dupla'
                WHEN '3' THEN 'Tripla e mais' WHEN '9' THEN 'Ignorada'
            END AS GRAVIDEZ,
            CASE trim(GESTACAO)
                WHEN '1' THEN '<22 sem'   WHEN '2' THEN '22-27 sem'
                WHEN '3' THEN '28-31 sem' WHEN '4' THEN '32-36 sem'
                WHEN '5' THEN '37-41 sem' WHEN '6' THEN '≥42 sem'
            END AS GESTACAO,
            CASE trim(PARTO)
                WHEN '1' THEN 'Vaginal' WHEN '2' THEN 'Cesáreo' WHEN '9' THEN 'Ignorado'
            END AS PARTO,
            CASE trim(OBITOPARTO)
                WHEN '1' THEN 'Antes' WHEN '2' THEN 'Durante'
                WHEN '3' THEN 'Depois' WHEN '9' THEN 'Ignorado'
            END AS OBITOPARTO,
            CASE trim(OBITOGRAV)
                WHEN '1' THEN 'Sim' WHEN '2' THEN 'Não' WHEN '9' THEN 'Ignorado'
            END AS OBITOGRAV,
            CASE trim(OBITOPUERP)
                WHEN '1' THEN 'Sim ≤42d' WHEN '2' THEN 'Sim 43d-1a'
                WHEN '3' THEN 'Não'      WHEN '9' THEN 'Ignorado'
            END AS OBITOPUERP,
            TRY_CAST(trim(PESO) AS INTEGER) AS PESO,

            -- ── Investigação ──────────────────────────────────
            CASE trim(TPPOS)
                WHEN '1' THEN 'Investigado' WHEN '2' THEN 'Não investigado'
            END AS TPPOS,
            trim(FONTEINV) AS FONTEINV

        FROM obitos
    )

    SELECT
        ANO_OBITO, MES_OBITO, DTOBITO, DTNASC,
        TIPOBITO, IDADE_ANOS, FAIXA_ETARIA,
        SEXO, RACACOR, ESTCIV, ESC2010,
        CODMUNRES, CODMUNOCOR, LOCOCOR,
        CAUSABAS, CAUSABAS_O, CAP_CID10,
        LINHAA, LINHAB, LINHAC, LINHAD, LINHAII,
        CIRCOBITO, ASSISTMED, NECROPSIA,
        IDADEMAE, ESCMAE2010, GRAVIDEZ, GESTACAO,
        PARTO, OBITOPARTO, OBITOGRAV, OBITOPUERP, PESO,
        TPPOS, FONTEINV
    FROM transformado

) TO '$output'
(FORMAT PARQUET, COMPRESSION ZSTD, ROW_GROUP_SIZE 100000);
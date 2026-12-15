-- PropertyScout: Salgsindhold til detaljesiden

ALTER TABLE public."EJENDOM"
    ADD COLUMN overskrift TEXT,            -- Salgslinje, fx "Fra slidt murstensejendom til moderne byhus"
    ADD COLUMN salgstekst TEXT,            -- Kort tekst om projektet (1-2 sætninger)
    ADD COLUMN fordele TEXT[],             -- Grunde til at investere (typisk 3)
    ADD COLUMN boligtype TEXT,             -- Fx "Ejerlejligheder"
    ADD COLUMN antal_boliger INTEGER,
    ADD COLUMN areal_m2 INTEGER,           -- Gennemsnitligt areal pr. bolig
    ADD COLUMN forventet_faerdig INTEGER;  -- Årstal

ALTER TABLE public."EJENDOM"
    ADD CONSTRAINT ejendom_salgsindhold_check
        CHECK (
            (antal_boliger IS NULL OR antal_boliger > 0)
            AND (areal_m2 IS NULL OR areal_m2 > 0)
            AND (forventet_faerdig IS NULL OR forventet_faerdig BETWEEN 2000 AND 2100)
        );

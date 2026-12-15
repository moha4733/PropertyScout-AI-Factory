-- PropertyScout: Før/efter-markering på fotos

-- 'foer' = ejendommen i dag, 'efter' = visualisering efter renovering.
-- NULL for almindelige fotos og plantegninger.
ALTER TABLE public."EJENDOMSMEDIE"
    ADD COLUMN fase TEXT;

ALTER TABLE public."EJENDOMSMEDIE"
    ADD CONSTRAINT ejendomsmedie_fase_check
        CHECK (fase IS NULL OR fase IN ('foer', 'efter'));

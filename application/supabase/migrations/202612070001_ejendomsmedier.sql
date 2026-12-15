-- PropertyScout: Adgang til billeder og plantegninger

-- 1. Alle må læse ejendommenes medier (appen har ingen login).
CREATE POLICY "Alle kan læse ejendomsmedier"
    ON public."EJENDOMSMEDIE"
    FOR SELECT
    TO anon, authenticated
    USING (true);

-- 2. Offentlig Storage-bucket til filerne.
--    EJENDOMSMEDIE.filsti er stien i bucket'en, fx 'aarhus/facade.jpg'.
INSERT INTO storage.buckets (id, name, public)
VALUES ('ejendomsmedier', 'ejendomsmedier', true)
ON CONFLICT (id) DO NOTHING;

-- PropertyScout: Udkast til salgsindhold (fiktivt eksamensindhold – ret frit).
-- Kør i SQL Editor for at opdatere teksterne.

UPDATE public."EJENDOM" SET
    overskrift = 'Fra slidt murstensejendom til moderne byhus',
    salgstekst = 'En klassisk murstensejendom på hjørnegrund totalrenoveres til lyse boliger med store vinduespartier og tagterrasse.',
    fordele = ARRAY[
        'Tydeligt værdiløft gennem totalrenovering',
        'Roligt boligkvarter tæt på Esbjerg centrum',
        'Moderne boliger med altaner og tagterrasse'
    ],
    boligtype = 'Ejerlejligheder', antal_boliger = 6, areal_m2 = 85, forventet_faerdig = 2028
WHERE navn = 'Boligprojekt Esbjerg';

UPDATE public."EJENDOM" SET
    overskrift = 'Byliv ved åen i hjertet af Aarhus',
    salgstekst = 'Byboliger i flere størrelser på Åboulevarden med cafeer, butikker og uddannelsessteder lige uden for døren.',
    fordele = ARRAY[
        'Centralt beliggende ved Aarhus Å',
        'Boliger fra 1 til 4 værelser til både studerende og familier',
        'Stor efterspørgsel fra studerende og unge'
    ],
    boligtype = 'Ejerlejligheder', antal_boliger = 10, areal_m2 = 74, forventet_faerdig = 2027
WHERE navn = 'Boligprojekt Aarhus';

UPDATE public."EJENDOM" SET
    overskrift = 'Midt i Aalborgs puls',
    salgstekst = 'Moderniserede lejligheder i gåafstand til Jomfru Ane Gade, havnefronten og byens uddannelser.',
    fordele = ARRAY[
        'Gåafstand til centrum og havnefront',
        'Attraktiv for studerende og unge par',
        'Renovering, der løfter boligernes standard'
    ],
    boligtype = 'Ejerlejligheder', antal_boliger = 10, areal_m2 = 95, forventet_faerdig = 2027
WHERE navn = 'Boligprojekt Aalborg';

UPDATE public."EJENDOM" SET
    overskrift = 'Klassisk Amager-karré tæt på strand og metro',
    salgstekst = 'Lyse 3-værelses lejligheder med altan i en rød murstensejendom i Sundbyøster – tæt på Amagerbrogade, Amager Strand og Filipsparken.',
    fordele = ARRAY[
        'Kort afstand til Amager Strand og Filipsparken',
        'Tæt på Amagerbrogade og metroen',
        'Stabil efterspørgsel på boliger i København'
    ],
    boligtype = 'Ejerlejligheder', antal_boliger = 12, areal_m2 = 70, forventet_faerdig = 2028
WHERE navn = 'Boligprojekt København';

UPDATE public."EJENDOM" SET
    overskrift = 'Klassisk bygård i Odense centrum',
    salgstekst = 'En karakterfuld bygård på Nørregade moderniseres med nye køkkener, bad og energiforbedringer.',
    fordele = ARRAY[
        'Central placering tæt på banegården',
        'Karakterfuld ejendom med moderne standard',
        'Energiforbedringer, der sænker driftsudgifterne'
    ],
    boligtype = 'Ejerlejligheder', antal_boliger = 8, areal_m2 = 75, forventet_faerdig = 2027
WHERE navn = 'Boligprojekt Odense';

UPDATE public."EJENDOM" SET
    overskrift = 'Lys familiebolig med privat terrasse',
    salgstekst = 'Rummelige lejligheder med altan og privat terrasse i en klassisk boligejendom tæt på Roskilde Fjord og havnen.',
    fordele = ARRAY[
        'Privat terrasse og altan',
        'Grønne omgivelser tæt på fjorden og havnen',
        'Kort togtur til København'
    ],
    boligtype = 'Ejerlejligheder', antal_boliger = 9, areal_m2 = 78, forventet_faerdig = 2028
WHERE navn = 'Boligprojekt Roskilde';

UPDATE public."EJENDOM" SET
    overskrift = 'Nybyggeri med gavlhuse midt i Silkeborg',
    salgstekst = 'Nyt byggeri i røde mursten med lejligheder og boliger i to plan, altaner og terrasser – midt i Silkeborg med butikker i stueetagen.',
    fordele = ARRAY[
        'Nybyggeri med moderne standard og lave driftsudgifter',
        'Boliger på ét og to plan med altan eller terrasse',
        'Centralt i en by med høj livskvalitet tæt på søerne'
    ],
    boligtype = 'Ejerlejligheder', antal_boliger = 7, areal_m2 = 100, forventet_faerdig = 2028
WHERE navn = 'Boligprojekt Silkeborg';

UPDATE public."EJENDOM" SET
    overskrift = 'Moderne lejligheder med overdækket altan',
    salgstekst = 'Lyse lejligheder i nyere byggeri med store vinduer, overdækket altan og grønne arealer – i vækstbyen Vejle.',
    fordele = ARRAY[
        'Nyere byggeri med lave driftsudgifter',
        'Grønne omgivelser og overdækket altan',
        'Vejle er en vækstby i Trekantområdet'
    ],
    boligtype = 'Ejerlejligheder', antal_boliger = 8, areal_m2 = 74, forventet_faerdig = 2027
WHERE navn = 'Boligprojekt Vejle';

-- Investeringsbeløb = projektets samlede markedsværdi (antal boliger × m² × kr./m²).
-- Kr./m² for ejerlejligheder (dec. 2026): Boligsidens markedsindeks pr. kommune, afrundet.
-- København: 65.000 kr./m² ud fra faktiske salg i Parmagade 36 (lavere end kommunens snit).
-- Silkeborg: 32.000 kr./m² (nybyggeri i Midtbyen, ud fra udbudspriser i området).
UPDATE public."EJENDOM" e SET investeringsbeloeb_dkk = v.beloeb
FROM (VALUES
    ('Boligprojekt København', 54600000),  -- 12 × 70 m² × 65.000
    ('Boligprojekt Aarhus',    38100000),  -- 10 × 74 m² × 51.500
    ('Boligprojekt Silkeborg', 22400000),  --  7 × 100 m² × 32.000
    ('Boligprojekt Roskilde',  21800000),  --  9 × 78 m² × 31.000
    ('Boligprojekt Aalborg',   20400000),  -- 10 × 95 m² × 21.500
    ('Boligprojekt Odense',    15900000),  --  8 × 75 m² × 26.500
    ('Boligprojekt Vejle',     11800000),  --  8 × 74 m² × 20.000
    ('Boligprojekt Esbjerg',    9200000)   --  6 × 85 m² × 18.000
) AS v(navn, beloeb)
WHERE e.navn = v.navn;

# Brugerflow

## Procesmodel

Den eksisterende model ligger i `Procesflow for ejendomsinvestering med JM.png`. Teamet vedligeholder selv modellen.

## Forløb

1. Brugeren åbner appen på velkomstskærmen, som viser udvalgte projekter.
2. Brugeren går til Danmarkskortet med ejendomsprojekter eller åbner et udvalgt projekt direkte.
3. Brugeren vælger en pin og åbner ejendommens detaljeside.
4. Brugeren ser før/efter-billeder, plantegninger, adresse, salgstekst, projektets værdi, estimeret afkast og investorpladser.
5. Brugeren vælger “Vis interesse” i bjælken i bunden og indtaster navn, e-mail og eventuelt telefonnummer.
6. Appen sender henvendelsen, viser en bekræftelse ved succes, og investoren får en kvittering på mail.
7. JM behandler interessen uden for appen.

Opdatering af optagede pladser, når JM har godkendt en investor, er fremtidig udvikling (se [krav.md](krav.md#fremtidig-udvikling)).

## Fejl og alternative forløb

- Indlæsning, tomt resultat og netværksfejl skal have tydelige visninger.
- Ugyldig formular vises med feltfejl.
- Mislykket afsendelse må ikke vise en succesbesked.
- Gentagne tryk under afsendelse skal undgås. Knappen er deaktiveret, mens henvendelsen sendes.
- For mange henvendelser fra samme afsender (over 5 i timen) afvises med en besked om at prøve igen senere.
- Fejler kvitteringsmailen, er henvendelsen stadig gemt.
- Adfærd ved fuldt optagede projekter er ikke besluttet. I dag kan man stadig vise interesse.

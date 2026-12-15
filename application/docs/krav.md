# Krav

## Formål og målgruppe

PropertyScout hjælper potentielle ejendomsinvestorer med at finde ejendomsprojekter i Danmark og sende en interessetilkendegivelse til JM. Appen er udviklet som eksamensprojekt på 4. semester.

## Funktioner i første version

1. Interaktivt Danmarkskort med pins for ejendomsprojekter. Tryk åbner projektets detaljeside.
2. Detaljeside med billeder, plantegninger, adresse, projektbeskrivelse og samlet investeringsbeløb.
3. Estimeret årligt afkast i procent, eventuelt et interval som 10–15 %. Det skal fremgå, at afkastet ikke er garanteret.
4. Antal samlede, optagede og ledige investorpladser. Eksempel: 20 mio. kr., fire pladser og to optagede.
5. Interesseformular med navn og e-mail, som sender en henvendelse til JM.

Antallet af optagede pladser vises ud fra databasen. Det opdateres ikke, når nogen viser interesse.

## Afgrænsning

Ingen betaling, automatisk godkendelse eller reservation af investorpladser ved indsendelse af interesse. En administratorgrænseflade er ikke en del af den beskrevne første version.

## Acceptkriterier

- En pin åbner den rigtige ejendom.
- Detaljer viser de angivne projektoplysninger og markerer afkast som et estimat.
- Ledige pladser beregnes som samlede minus optagede pladser.
- Formularen kræver navn og gyldig e-mail og viser succes eller fejl.
- En interessetilkendegivelse ændrer ikke antallet af investorpladser.

## Afklaringer

### Besluttet

- **Opdatering af pladser:** Er ikke en del af første version (se *Fremtidig udvikling*).
- **Brugerlogin:** Ingen. Alle kan se projekterne og vise interesse.
- **Kvittering:** Investoren får en kvittering på mail via Resend.

### Stadig åbent

- Hvilken adresse eller kanal skal JM modtage henvendelser på? I dag gemmes henvendelsen i databasen, men JM får ingen besked.
- Skal interessen kunne sendes, når alle pladser er optaget? I dag kan den.

## Fremtidig udvikling

Følgende er ikke en del af første version, men er tænkt som næste skridt:

- **Opdatering af investorpladser:** JM godkender investorer uden for appen og opdaterer antallet af optagede pladser, fx manuelt i databasen eller via en administratorgrænseflade. Appen viser de opdaterede tal, når ejendommen hentes igen.

# Arkitektur

Dokumentet beskriver PropertyScout, som appen er bygget i dag. Databasens tabeller og regler står i [er-diagram.md](er-diagram.md), og opsætning af mail står i [resend.md](resend.md).

## Overblik

| Del | Teknologi |
|---|---|
| App | Expo 58, React Native 0.88, JavaScript |
| Navigation | React Navigation (native stack) |
| Kort | `react-native-maps` |
| Backend | Supabase: Postgres med Row Level Security, Storage og Edge Functions |
| Mail | Resend, kaldt fra Edge-funktionen `submit-interest` |

```mermaid
flowchart TB
    subgraph App["App (Expo + React Native)"]
        direction LR
        Komponenter["Komponenter<br/>galleri, kort, bjælke"]
        Skaerme["Skærme<br/>4 skærme i en stack"]
        Services["Services<br/>properties, interests"]
        Skaerme --> Komponenter
        Skaerme --> Services
    end

    subgraph Supabase
        direction LR
        Database["Database<br/>4 tabeller + RLS"]
        Storage["Storage<br/>billeder pr. by"]
        Funktion["submit-interest<br/>Edge-funktion"]
    end

    Resend["Resend<br/>kvittering til investor"]

    Services -- "læser ejendomme og medier<br/>(offentlig nøgle)" --> Database
    Services -- "billed-URL'er" --> Storage
    Services -- "sender interesse" --> Funktion
    Funktion --> Database
    Funktion --> Resend
```

## Lag og ansvar

- **Skærme** (`src/screens/`) styrer, hvad brugeren ser, og håndterer indlæsning og fejl. En skærm henter data via services og bygger siden af komponenter. Ingen skærm taler direkte med databasen.
- **Komponenter** (`src/components/`) er genbrugelige dele af siderne, fx billedgalleriet, nøgletalskortet, investorpladserne og den faste "Vis interesse"-bjælke. De får data som props og henter ikke selv noget.
- **Services** (`src/services/`) samler alle kald til Supabase:
  - `supabase.js` opretter klienten med den offentlige nøgle fra `.env`.
  - `properties.js` henter ejendomme og medier og laver billed-URL'er.
  - `interests.js` sender en interesse til Edge-funktionen.
- **`theme.js`** samler farver, serif-skrift og fælles stilarter til kortene på detaljesiden.
- **Supabase** gemmer data, styrer adgangen med RLS og har billederne i bucket'en `ejendomsmedier`.
- **Edge-funktionen `submit-interest`** (`supabase/functions/`) er det eneste sted med hemmelige nøgler. Den validerer, gemmer og sender mail.

## Mappestruktur

```text
App.js                  Starter appen (SafeAreaProvider + navigation)
src/
  screens/              WelcomeScreen, MapScreen, PropertyDetailsScreen, ContactScreen
  components/           PhotoGallery, PropertyIntro, WhyInvestList, KeyFiguresCard,
                        ProcessSteps, InvestorSeatsCard, InterestBar,
                        PropertyMarker
  services/             supabase.js, properties.js, interests.js
  navigation/           AppNavigator.js
  theme.js
supabase/
  migrations/           Tabeller, adgangsregler, bucket, før/efter, salgsfelter, spambeskyttelse
  functions/            submit-interest
  seed_salgsindhold.sql Salgstekster og investeringsbeløb
media/                  Billeder og plantegninger pr. by (kopi af det, der ligger i Storage; ikke en del af denne kopi, findes i det oprindelige repo)
docs/                   Krav, brugerflow, ER-diagram, arkitektur, teknisk status, Resend
```

## Navigation

Appen bruger én stack-navigator i `AppNavigator.js`:

Velkomst → Kort → Ejendomsdetaljer → Vis interesse

Velkomstskærmen kan også åbne et udvalgt projekt direkte på detaljesiden. Detaljesiden og formularen får ejendommens `ejendom_id` med som parameter, så hver skærm selv henter de data, den skal bruge.

## Dataflow

### Visning af ejendomme

1. Velkomstskærmen og kortet henter alle ejendomme med `getProperties()`.
2. Når brugeren trykker på en pin, åbner detaljesiden og henter ejendommen (`getPropertyById()`) og dens medier (`getPropertyMedia()`) samtidig. Kan medierne ikke hentes, vises ejendommen alligevel uden billeder.
3. Billed-URL'er laves ud fra `filsti` i bucket'en `ejendomsmedier`. Hver URL får filens version fra Storage på (`?v=...`), så et billede, der er blevet erstattet, ikke vises fra telefonens cache.
4. Detaljesiden beregner ledige pladser, pris pr. plads og afkast pr. plads ud fra ejendommens tal.

### Interesse fra en investor

1. Formularen kalder `submitInterest()`, som sender felterne og et nyt `request_id` til `submit-interest`.
2. Edge-funktionen validerer input og tjekker, at afsenderens IP højst har sendt 5 interesser den seneste time (`check_interest_rate_limit`).
3. Interessen gemmes i `INTERESSETILKENDEGIVELSE`. Kommer den samme forespørgsel (samme `request_id`) ind to gange, fx ved en netværksfejl, gemmes den kun én gang.
4. Funktionen finder ejendommens første efter-foto (`type = 'foto'`, `fase = 'efter'`) og sender en kvittering til investoren via Resend. Mangler der et efter-foto, sendes kvitteringen uden billede.
5. `investor_mailstatus` sættes til `sendt` eller `fejlet`. Interessen bliver gemt, selvom mailen fejler.

### Investorpladser

Appen viser `samlede_pladser` og `optagede_pladser` fra databasen og beregner de ledige pladser. En interesse ændrer ikke antallet af pladser. At JM opdaterer pladserne, når en investor er godkendt, er fremtidig udvikling (se [krav.md](krav.md#fremtidig-udvikling)).

## Sikkerhed

- Appen har kun Supabases offentlige nøgle. RLS giver den adgang til at læse `EJENDOM` og `EJENDOMSMEDIE`, men ikke til at skrive.
- Interesser kan kun oprettes gennem Edge-funktionen. Service-nøglen og Resend-nøglen findes kun som hemmeligheder i Supabase og må aldrig i appen eller i git.
- Spamgrænsen gemmer kun en hash af IP-adressen, ikke selve adressen. Tabellen `interest_rate_limits` kan kun bruges af serveren.
- Billederne ligger i en offentlig bucket, fordi de skal vises i appen og i mails.

## Beslutninger

### Truffet

- **Navigation:** React Navigation med en native stack. Expo Router bruges ikke.
- **Login:** Ingen. Alle kan se ejendommene og sende en interesse.
- **Opdatering af pladser:** Ikke en del af første version. Pladserne vises, som de står i databasen.
- **Kvittering:** Mail til investoren via Resend. "Sendt" betyder, at Resend har taget imod mailen, ikke at den er læst.
- **Billeder:** I Supabase Storage med én mappe pr. by. Før- og efter-billeder skelnes med `fase`.
- **Investeringsbeløb:** Projektets samlede markedsværdi. Udregningen står i `seed_salgsindhold.sql`.

### Stadig åbent

- **Besked til JM:** Kolonnen `jm_mailstatus` findes, men Edge-funktionen sender i dag kun mail til investoren. Hvordan JM skal have besked, er ikke besluttet (se også `krav.md`).

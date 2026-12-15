# PropertyScout

**Eksamensprojekt i mobiludvikling · 4. semester · Efterår 2026**

PropertyScout hjælper potentielle investorer med at finde boligprojekter i Danmark. På et interaktivt kort kan brugeren vælge en ejendom, se planerne for den og vurdere projektets økonomi. Brugeren kan derefter bede om at blive kontaktet uden at oprette en konto.

Appen er en undervisningsdemo. Investeringsbeløb og afkast er simulerede. En henvendelse er uforpligtende og reserverer ingen investorplads.

## Start appen på en telefon

Du skal bruge Git, Node.js med npm (fx Node.js 24.3 eller nyere i 24-serien) og en iPhone eller Android-telefon med en version af Expo Go, der understøtter Expo SDK 58. Forbind telefon og computer til samme Wi-Fi med internetadgang.

**Inden du starter** skal du have projektets Supabase-URL og offentlige klientnøgle fra projektgruppen. Med disse to værdier bruger appen gruppens eksisterende database, billeder og serverfunktion. Du behøver hverken en lokal database, en Resend-konto eller en simulator.

### 1. Hent projektet og installér pakkerne

```bash
git clone https://github.com/moha4733/PropertyScout.git
cd PropertyScout
npm ci
```

### 2. Forbind appen til Supabase

Kopiér [`.env.example`](.env.example) til en ny fil med navnet `.env` i samme mappe som `package.json`. Behold din eksisterende `.env`, hvis den allerede er udfyldt.

På macOS og Linux kan du bruge `cp -n .env.example .env`. I PowerShell kan du bruge `Copy-Item .env.example .env -Confirm`.

Åbn `.env` i en teksteditor, og erstat pladsholderne med værdierne fra projektgruppen.

```dotenv
EXPO_PUBLIC_SUPABASE_URL=https://PROJEKT-ID.supabase.co
EXPO_PUBLIC_SUPABASE_ANON_KEY=OFFENTLIG_KLIENTNOEGLE
```

Brug kun den offentlige klientnøgle. Resend-nøglen og Supabases service-role-nøgle hører udelukkende til på serveren.

### 3. Start Expo

```bash
npm start
```

Lad terminalen stå åben. Scan QR-koden med Kamera på iPhone eller med QR-scanneren i Expo Go på Android. Når appen er klar, vises velkomstskærmen med knappen **Start**. Stop serveren med `Ctrl+C`, når du er færdig.

## Afprøv appen

| Trin | Hvad du kan se eller afprøve |
| --- | --- |
| 1. Tryk på **Start** | Danmarkskortet viser en markør for hvert boligprojekt. |
| 2. Vælg en markør, fx i Esbjerg | Detaljesiden viser den valgte ejendoms navn, adresse og projektbeskrivelse. |
| 3. Gå gennem galleriet | Se billeder og plantegninger. Nogle projekter har også en visualisering af den planlagte renovering. |
| 4. Gennemgå nøgletallene | Se det samlede investeringsbeløb, det estimerede årlige afkast og antallet af ledige investorpladser. |
| 5. Tryk på **Vis interesse** | Prøv at sende formularen med en ugyldig e-mail for at se valideringen. Telefonnummeret er valgfrit. |

**Valgfri test af indsendelse**
Brug et testnavn og en e-mailadresse, du selv har adgang til. Tryk på **Send interesse**. Kontaktoplysningerne gemmes i projektets Supabase-database, og serverfunktionen forsøger at sende en kvittering via Resend. Beskeden **Tak for din interesse!** bekræfter, at henvendelsen er gemt. Tjek indbakken for at kontrollere mailleveringen.

Den nuværende version sender kun kvitteringen til investoren. JM får endnu ingen automatisk mail om nye henvendelser.

## Hvis appen ikke starter

| Problem | Løsning |
| --- | --- |
| Appen mangler Supabase-URL eller API-nøgle | Kontrollér filnavnet `.env`, placeringen og begge værdier. Stop Expo og kør `npx expo start --clear`. |
| Telefonen kan ikke åbne QR-koden | Kontrollér, at enhederne kan nå hinanden på netværket. På et isoleret skolenetværk kan du prøve et privat hotspot. |
| Expo Go melder om en inkompatibel SDK-version | Kontrollér, at Expo Go på telefonen understøtter SDK 58. |
| Kortet viser ingen projekter | Kontrollér internetforbindelsen og Supabase-værdierne. Brug **Prøv igen**, hvis knappen vises. |

## Sådan er appen bygget

React Native og Expo driver mobilappen. React Navigation styrer skærmskift, og `react-native-maps` viser ejendommene på kortet. Når brugeren vælger en markør, sender appen ejendommens id videre til detaljesiden, som henter projektets data fra Supabase.

| Placering | Indhold |
| --- | --- |
| [Skærme](src/screens) og [navigation](src/navigation) | Velkomst, kort, ejendomsdetaljer og interesseformular |
| [Komponenter](src/components) | Blandt andet billedgalleri, kortmarkører og nøgletal |
| [Datatjenester](src/services) | Forbindelse til Supabase, hentning af ejendomme og indsendelse af interesse |
| [Database](supabase/migrations) | Tabeller og adgangsregler i PostgreSQL |
| [Serverfunktion](supabase/functions/submit-interest/index.ts) | Behandling af henvendelser og afsendelse af kvitteringer |

## Dokumentation

- [Projektkrav](docs/krav.md) og [brugerflow](docs/brugerflow.md)
- [Arkitektur](docs/arkitektur.md), [ER-diagram](docs/er-diagram.md) og [teknisk plan](docs/teknisk-plan.md)
- [Opsætning af serverfunktionen og Resend](docs/resend.md)
- Screenshots til aflevering (ikke en del af denne kopi) · [Junes](https://github.com/moha4733/PropertyScout/tree/main/junes/screenshots) · [Mohamed](https://github.com/moha4733/PropertyScout/tree/main/mohamed/screenshots)

## Licens

PropertyScout er udgivet under [MIT-licensen](LICENSE).

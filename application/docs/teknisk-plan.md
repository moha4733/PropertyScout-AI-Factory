# Teknisk status

Status for teknikken bag PropertyScout. Opbygning og dataflow står i [arkitektur.md](arkitektur.md).

## Dependencies

Versionerne er fastlagt i `package-lock.json`. Installér altid med `npm ci`, og tilføj nye Expo-pakker med `npx expo install`, så versionerne passer til Expo 58.

| Dependency | Versionskrav | Bruges til |
| --- | --- | --- |
| `expo` | `~58.0.25` | Expo SDK 58 |
| `expo-status-bar` | `~58.0.5` | Statuslinjen |
| `react` | `19.3.0` | React |
| `react-native` | `0.88.1` | React Native |
| `@react-navigation/native` | `^7.5.2` | Navigation |
| `@react-navigation/native-stack` | `^7.21.1` | Stack med de fire skærme |
| `react-native-screens` | `~4.30.1` | Kræves af React Navigation |
| `react-native-safe-area-context` | `~5.11.1` | Skærmens kanter, bl.a. til "Vis interesse"-bjælken |
| `react-native-maps` | `1.29.11` | Danmarkskortet |
| `@supabase/supabase-js` | `^2.119.2` | Database, Storage og Edge-funktion |
| `@react-native-async-storage/async-storage` | `2.2.0` | Installeret, men ikke importeret i koden |
| `react-native-url-polyfill` | `^4.0.0` | Installeret, men ikke importeret i koden |

De to sidste blev installeret til Supabase fra starten. Test appen på telefon, før de eventuelt fjernes.

Udviklingsafhængigheder: `typescript` og `@types/react`, som Expo bruger til `tsconfig.json`. Appens kode er JavaScript. Kun Edge-funktionen er TypeScript og kører på Deno i Supabase.

## Opstart og miljø

- Kopiér `.env.example` til `.env` og udfyld `EXPO_PUBLIC_SUPABASE_URL` og `EXPO_PUBLIC_SUPABASE_ANON_KEY`. `.gitignore` beskytter `.env` og lokale miljøfiler.
- Start med `npm start` og åbn appen i Expo Go på telefonen.
- Kun offentlige værdier må ligge i appen. Service-role-nøglen og Resend-nøglen sættes som Supabase secrets (se [resend.md](resend.md)).
- Databasen bygges med migrationerne i `supabase/migrations/`. Salgstekster og investeringsbeløb ligger i `supabase/seed_salgsindhold.sql`.

## Kvalitet og kontrol

- Der er ikke opsat lint, typekontrol eller automatiske tests.
- Funktionerne er afprøvet manuelt i Expo Go og ved at køre appens Supabase-forespørgsler med den offentlige nøgle.
- `npm audit --omit=dev` (december 2026) finder 6 sårbarheder: 1 kritisk, 4 moderate og 1 lav. Alle ligger i pakker, som Expo bruger til at bygge og køre udviklingsserveren (`cross-spawn`, `minimatch`, `@expo/fingerprint`, `node-forge`, `terser`). `npm audit fix --force` er ikke kørt, fordi det ville kræve en ny Expo-version.

## Kendte mangler

- JM får ingen besked, når der kommer en ny interesse. Kun investoren får en kvittering.
- Det er ikke besluttet, hvad der skal ske, når alle pladser på et projekt er optaget.
- Flere billeder og plantegninger kommer fra boligannoncer og mæglermateriale. Rettighederne skal afklares, før appen vises offentligt.

## Afprøvning

Afprøv på telefon:

- en pin åbner den rigtige detaljeside
- billeder og plantegninger vises, og før/efter-knappen virker
- afkastet er markeret som estimat, og ledige pladser er korrekte
- formularen viser fejl ved ugyldigt input og succes ved gyldigt
- kvitteringsmailen kommer frem
- appen opfører sig ordentligt uden netværk og ved tomme data

SDK-reference: https://docs.expo.dev/versions/v58.0.0/

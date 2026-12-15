# ER-diagram for PropertyScout

Eksamensversionen har ingen brugerlogin. Modellen omfatter ejendomme, medier, interessetilkendegivelser og en hjælpetabel til at begrænse spam på interesseformularen. Diagrammet svarer til databasen i Supabase efter migrationerne i `supabase/migrations/` (senest december 2026).

```mermaid
erDiagram
    EJENDOM ||--o{ EJENDOMSMEDIE : har
    EJENDOM ||--o{ INTERESSETILKENDEGIVELSE : modtager

    EJENDOM {
        uuid id PK
        text navn
        text adresse
        text beskrivelse "forbehold om fiktivt projekt"
        decimal breddegrad
        decimal laengdegrad
        decimal investeringsbeloeb_dkk "projektets markedsværdi"
        decimal afkast_min_pct
        decimal afkast_max_pct
        int samlede_pladser
        int optagede_pladser
        text overskrift "salgsoverskrift"
        text salgstekst
        text[] fordele "grunde til at investere"
        text boligtype
        int antal_boliger
        int areal_m2 "gns. pr. bolig"
        int forventet_faerdig "årstal"
        timestamptz oprettet
        timestamptz opdateret
    }

    EJENDOMSMEDIE {
        uuid id PK
        uuid ejendom_id FK
        text type "foto eller plantegning"
        text fase "foer eller efter, kun fotos"
        text filsti "sti i Storage-bucket"
        text alternativ_tekst
        int sortering
    }

    INTERESSETILKENDEGIVELSE {
        uuid id PK
        uuid ejendom_id FK
        text navn
        text email
        text telefon "valgfrit"
        text status "ny, kontaktet, afsluttet"
        text investor_mailstatus "afventer, sendt, fejlet"
        text jm_mailstatus "afventer, sendt, fejlet"
        uuid request_id UK "forhindrer dobbelt-indsendelse"
        timestamptz oprettet
    }

    interest_rate_limits {
        text ip_hash PK "hash af afsenderens IP"
        timestamptz window_started_at
        int request_count
    }
```

## Relationer

- En ejendom kan have nul eller flere medier. Hvert medie tilhører præcis én ejendom via `ejendom_id`.
- En ejendom kan have nul eller flere interessetilkendegivelser. Hver interessetilkendegivelse tilhører præcis én ejendom via `ejendom_id`.
- Begge relationer er en-til-mange, og medier og interessetilkendegivelser slettes sammen med ejendommen (`ON DELETE CASCADE`).
- `interest_rate_limits` har ingen relationer. Den bruges kun af funktionen `check_interest_rate_limit`, som tillader højst 5 indsendelser pr. IP pr. time.

## Regler i databasen

| Tabel | Regel |
|---|---|
| `EJENDOM` | `optagede_pladser` ligger mellem 0 og `samlede_pladser` |
| `EJENDOM` | `afkast_min_pct` er mindre end eller lig med `afkast_max_pct` |
| `EJENDOM` | `antal_boliger` og `areal_m2` er større end 0, og `forventet_faerdig` ligger mellem 2000 og 2100 |
| `EJENDOMSMEDIE` | `type` er `foto` eller `plantegning` |
| `EJENDOMSMEDIE` | `fase` er `foer`, `efter` eller tom |
| `INTERESSETILKENDEGIVELSE` | `navn` og `email` må ikke være tomme |
| `INTERESSETILKENDEGIVELSE` | `status` er `ny`, `kontaktet` eller `afsluttet`, og mailstatus er `afventer`, `sendt` eller `fejlet` |
| `INTERESSETILKENDEGIVELSE` | `request_id` er unik, når den er udfyldt |

## Adgang og filer

- Alle tabeller har Row Level Security. Appen må læse `EJENDOM` og `EJENDOMSMEDIE`. Interessetilkendegivelser oprettes via Edge-funktionen `submit-interest`, og `interest_rate_limits` kan kun bruges af serveren.
- Billeder og plantegninger ligger i den offentlige Storage-bucket `ejendomsmedier` i én mappe pr. by, fx `aarhus/foer.jpg`. `EJENDOMSMEDIE.filsti` er stien i bucket'en.

# Cereal API

Et REST API bygget med FastAPI til at hente, filtrere, oprette, opdatere og slette cereal-data i PostgreSQL. API'et kan også returnere produktbilleder.

## Krav

- Python
- PostgreSQL
- Billederne i `Cereal Pictures/Cereal Pictures/`

## Installation

Kør kommandoerne fra projektmappen i PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Redigér `.env`, og sæt databaseoplysningerne samt `DB_PASSWORD`. Sæt også `API_USERNAME` og `API_PASSWORD`; de bruges til at beskytte skrive-endpoints. Del eller commit ikke `.env`.

## Databaseopsætning

Opret en PostgreSQL-database, fx `cereal_api`, og tilpas `DB_NAME`, `DB_USER` og eventuelt `DB_HOST` og `DB_PORT` i `.env`.

For en ny database skal du køre `create_table.sql` mod den database. Hvis du allerede har en ældre `cereal`-tabel uden `id`, skal migrationen `migrations/001_add_cereal_id.sql` køres én gang i stedet. `Table.SQL` er den ældre tabeldefinition og skal ikke bruges til en ny opsætning.

## Start API'et

```powershell
uvicorn main:app --reload
```

API'et kører som standard på <http://127.0.0.1:8000>. Swagger-dokumentationen findes på <http://127.0.0.1:8000/docs>.

## Frontend

Et enkelt, afhængighedsfrit cereal-katalog ligger i `frontend/`. Det henter data og produktbilleder fra API'et og giver mulighed for at søge, filtrere og sortere produkterne.

Start API'et først, og serv derefter frontend-mappen fra projektmappen i en separat terminal:

```powershell
python -m http.server 5500 --directory frontend
```

Åbn <http://127.0.0.1:5500>. Frontendens standardadresse er `http://127.0.0.1:8000`; den kan ændres nederst på siden. API'et tillader browserkald fra `localhost:5500` og `127.0.0.1:5500` til udvikling.

## Endpoints

- `GET /health` — kontrollerer forbindelsen til databasen.
- `GET /cereals` — henter cereals; understøtter filtrering, sortering og flere filterudtryk.
- `GET /cereals/{cereal_id}` — henter en cereal via ID.
- `GET /cereals/by-name/{name}` — henter en cereal via navn.
- `GET /cereals/{cereal_id}/image` — henter cerealens produktbillede.
- `POST /cereals` — opretter en cereal eller opdaterer en eksisterende via ID. Kræver HTTP Basic Authentication.
- `DELETE /cereals/{cereal_id}` — sletter en cereal. Kræver HTTP Basic Authentication.

I `/docs` kan du afprøve endpoints. Brug **Authorize** til at indtaste `API_USERNAME` og `API_PASSWORD`, før du tester `POST` eller `DELETE`.

`GET /cereals` accepterer bl.a. `mfr`, `type` (`C`, `H`, `cold` eller `hot`), `fat`, `sort_by` og `sort_order`. Gentag `filter` for flere betingelser, fx:

```text
/cereals?filter=calories>=100&filter=sugars!=0
```

## Import af CSV-data

Importværktøjet bruger `cereal.csv` som standard. Først kan filen valideres uden at ændre databasen:

```powershell
python import_cereals.py
```

For at importere data til databasen skal du tilføje `--apply`:

```powershell
python import_cereals.py --apply
```

Et CSV-filnavn kan også angives som argument. `--apply` indsætter nye cereals og opdaterer eksisterende rækker med samme navn.

## Tests

Kør de automatiserede tests fra projektmappen:

```powershell
python -m unittest discover -s tests -v
```

Testene dækker CSV-validering/-importlogik og opslag af produktbilleder.

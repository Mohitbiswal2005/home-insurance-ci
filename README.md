# Home Insurance Practical (Flask + FastAPI + SQLAlchemy)

Two HTTP services sharing a single SQLAlchemy ORM layer and MySQL database to register homeowners and homes (Flask) and manage home insurance policies with retained history (FastAPI).

## Setup and Startup

1. Start MySQL and install dependencies:

~~~powershell
docker compose -f "..\..\Docker-compose\compose.yaml" up -d mysql
python -m pip install -r requirements.txt
~~~

2. Copy `.env.example` to `.env` and set `DATABASE_URL`.
3. Create tables (idempotent):

~~~powershell
python -m insurance.init_db
~~~

4. Start both servers from `home-insurance`:

~~~powershell
# Terminal A (Flask registration desk)
python -m flask --app insurance.flask_app run --port 5002

# Terminal B (FastAPI policy desk)
python -m uvicorn insurance.fastapi_app:app --port 8002
~~~

5. Run tests and linting:

~~~powershell
python -m pytest -q --cov=insurance --cov-report=term-missing
python -m ruff check .
python -m ruff format --check .
~~~

## Database Design and Relationships

~~~text
hi_homeowners (PK: id, UNIQUE: email)
    1 ---------- 0..*
hi_homes (PK: id, FK: owner_id -> hi_homeowners.id)
    1 ---------- 0..*
hi_policies (PK: id, FK: home_id -> hi_homes.id, UNIQUE: policy_number)
~~~

- **Why a policy does not store `owner_id`:** Each policy references `hi_homes.id`, and each home references `hi_homeowners.id`, so `policy.home.owner` resolves the owner without duplicating foreign keys.
- **Why `hi_policies.home_id` must not be unique:** Making `home_id` unique would prevent issuing a replacement policy after cancelling an earlier one while retaining history.
- **Why an owner summary needs policy data:** `GET /owners/{owner_id}` returns each home's `active_policy_number` (or `null`), so `RegistrationService` queries `PolicyRepository` on the same session.

## Stage 6 Verification Evidence

- **Pune `active_policy_number` states:**
  1. Before cancellation: `HOME-101` (Kochi: `null`)
  2. Immediately after cancellation: `null` (Kochi: `null`; `HOME-101` still readable as `CANCELLED`)
  3. After replacement: `HOME-102` (Kochi: `null`)
- **Active-policy join result after replacement:**
  `[('Mira Demo', 'Pune', 'HOME-102', Decimal('3000.00'))]`
- **Swagger / Postman:** Verified at `http://127.0.0.1:8002/docs` (confirmed `annual_premium` is excluded from request input) and imported OpenAPI JSON plus Flask curl into Postman.

## Pytest Coverage Summary

~~~text
Name                                                Stmts   Miss  Cover   Missing
---------------------------------------------------------------------------------
insurance\__init__.py                                   0      0   100%
insurance\config\__init__.py                            0      0   100%
insurance\config\database.py                           27     10    63%   15-19, 31-32, 37-39
insurance\fastapi_app.py                               19      1    95%   32
insurance\flask_app.py                                 29      1    97%   37
insurance\init_db.py                                    9      9     0%   1-14
insurance\models\__init__.py                            5      0   100%
insurance\models\base.py                                3      0   100%
insurance\models\home.py                               15      0   100%
insurance\models\homeowner.py                          11      0   100%
insurance\models\policy.py                             15      0   100%
insurance\repositories\__init__.py                      0      0   100%
insurance\repositories\policy_repository.py            34      0   100%
insurance\repositories\registration_repository.py      32      0   100%
insurance\routes\__init__.py                            0      0   100%
insurance\routes\policy_routes.py                      28      3    89%   20-22
insurance\routes\registration_routes.py                45      1    98%   18
insurance\schemas\__init__.py                           0      0   100%
insurance\schemas\policy.py                            33      2    94%   21, 24
insurance\schemas\registration.py                      98     11    89%   17, 21, 24-25, 28, 35, 41, 46, 65, 68, 70
insurance\services\__init__.py                          7      0   100%
insurance\services\policy_service.py                   64      9    86%   55-60, 88-90
insurance\services\registration_service.py             45      9    80%   29-34, 48-50
---------------------------------------------------------------------------------
TOTAL                                                 519     56    89%
22 passed, 1 warning in 9.91s
~~~

- **Uncovered lines explanation:** `insurance/routes/policy_routes.py` lines 20-22 (`get_db_session`) are not hit during `pytest` because `tests/conftest.py` overrides that FastAPI dependency with an isolated temporary SQLite session. Similarly, `insurance/init_db.py` (0%) is executed directly via `python -m insurance.init_db` against MySQL rather than inside automated tests.

- Uncovered line explanation: insurance/routes/policy_routes.py lines 20-22 (get_db_session) are uncovered in pytest because tests/conftest.py overrides that dependency with a temporary SQLite session. insurance/init_db.py (0%) is run directly via python -m insurance.init_db against MySQL.

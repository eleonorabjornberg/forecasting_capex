Repository: https://github.com/eleonorabjornberg/forecasting_capex

Final commit: tag {{tagname}} (commit {{commit}}).

Demo: the system is a command-line workflow, not a hosted app, so there is no demo link. The live demo runs from the {{tagname}} checkout: `python -m capex.score --ticker AVGO --layer chips` scores a firm from its SEC filings. Every firm in the panel can also be scored offline from the cache, for example `python -m capex.score --cik 1326801 --layer infrastructure --offline`.

Setup and access: Python 3.12. Follow the README: create the venv, install requirements.txt, set SEC_USER_AGENT to a name and email (the SEC requires a contact in the User-Agent; no account or key is needed), then run `make data` (about 765 files from EDGAR, about 4 minutes) and `make test`. Later runs make no network requests. The experiments are `python -m capex.model` (30 seconds) and `python -m capex.similarity` (about 7 minutes). All data are public SEC filings plus the Florida-UCLA-LoPucki Bankruptcy Research Database, which the build downloads itself. Fresh clones that followed only the README reproduced the outputs byte for byte (2026-12-08, and on 2026-12-10 after two portability fixes); see the system card, "Reproducing it".

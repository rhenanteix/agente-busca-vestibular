# Testes

```bash
python -m unittest discover -s tests
pytest --cov=crawler --cov=api --cov=workers --cov-report=term-missing
ruff check crawler api workers migrations tests
bandit -q -r crawler api workers
DATABASE_URL=sqlite:///./ci.db alembic upgrade head
```

Testes padrão usam fixtures e mocks, sem depender de internet.
Integração completa: fonte simulada → coleta → extração → SQLite temporário → exportação.
Testes da Fase 2 cobrem API, jobs, cache condicional, revisão e migração SQLite→PostgreSQL.
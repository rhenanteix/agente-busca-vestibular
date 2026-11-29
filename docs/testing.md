# Testes

```bash
python -m unittest discover -s tests
pytest --cov=crawler --cov-report=term-missing
ruff check crawler tests
bandit -q -r crawler
```

Testes padrão usam fixtures e mocks, sem depender de internet.
Integração completa: fonte simulada → coleta → extração → SQLite temporário → exportação.
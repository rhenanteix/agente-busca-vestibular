# Adaptadores educacionais

Adaptadores são coletores locais, versionados e configuráveis. Não há execução de plugins remotos arbitrários.

Um adaptador declara:

- `adapter_id`, `institution_id`, `region`;
- `domains` autorizados;
- `capabilities` e `data_types`;
- `frequency_hours`, `extraction_strategy`, `max_bytes`;
- `version` e `maintainer`.

Exemplo: `crawler/adapters/example.py`.

Registro: `crawler.adapters.registry`.

Para contribuir:

1. Crie o adaptador em `crawler/adapters/`.
2. Registre no `registry`.
3. Adicione fixtures sintéticas em `tests/fixtures/`.
4. Cubra validação, privacidade e limites.
5. Documente a matriz de cobertura em `docs/source-health.md`.
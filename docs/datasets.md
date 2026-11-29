# Datasets

Os datasets são gerados a partir do PostgreSQL e expostos em:

- `GET /api/v1/datasets`
- `GET /api/v1/datasets/{id}?fmt=json|csv|jsonl`
- `GET /api/v1/datasets/{id}/latest`

Cada manifesto inclui quantidade de registros, checksum SHA-256, formatos, licença e cobertura.

A distribuição respeita `crawler/privacy.py`: CPF, e-mail e telefone são mascarados. Documentos protegidos e dados pessoais não entram nos índices.

Licença do código: MIT. Licença dos dados: depende dos termos de cada fonte oficial.
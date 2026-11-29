# Segurança

- Não versionar `agenda.db` com dados de produção, tokens ou credenciais.
- Segredos somente via GitHub Secrets ou variáveis de ambiente.
- Webhooks de produção exigem HTTPS; HTTP local requer `ALLOW_HTTP_WEBHOOK=1`.
- Downloads respeitam robots.txt, limites de tamanho, redirects validados e bloqueio SSRF.
- O painel e a revisão usam escape de saída e serialização segura de JSON.
- CSV usa prefixo seguro para evitar formula injection.
- Dados pessoais são mascarados por `crawler/privacy.py`.
- Endpoints públicos não expõem registros ocultos, credenciais ou logs internos.
- API administrativa exige `X-API-Key`; segredos nunca em `fontes.json`, logs ou exports.
- PostgreSQL deve usar usuário dedicado e senha via ambiente/secret.
- `ADMIN_API_KEY` e `INTEGRATION_API_KEY` são obrigatórias em produção.
- Migração SQLite→PostgreSQL é idempotente e não apaga `agenda.db`.
- Snapshots públicos não devem conter dados pessoais ou trechos protegidos.

## Relato de vulnerabilidade

Reporte privadamente ao mantenedor: rhenancontato@gmail.com. Inclua impacto, reprodução e evidências mínimas. Não divulgue dados pessoais ou credenciais ativos.
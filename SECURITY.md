# Segurança

- Não versionar `agenda.db` com dados de produção, tokens ou credenciais.
- Segredos somente via GitHub Secrets ou variáveis de ambiente.
- Webhooks de produção exigem HTTPS; HTTP local requer `ALLOW_HTTP_WEBHOOK=1`.
- Downloads respeitam robots.txt, limites de tamanho, redirects validados e bloqueio SSRF.
- O painel e a revisão usam escape de saída e serialização segura de JSON.
- CSV usa prefixo seguro para evitar formula injection.
- Em caso de credencial exposta, rotacionar imediatamente e reescrever o histórico não é necessário; invalidar o segredo é obrigatório.
- Reportar vulnerabilidades privadamente ao mantenedor antes de divulgação pública.
- API administrativa exige `X-API-Key`; segredos nunca em `fontes.json`, logs ou exports.
- PostgreSQL deve usar usuário dedicado e senha via ambiente/secret.
- `ADMIN_API_KEY` e `INTEGRATION_API_KEY` são obrigatórias em produção.
- Migração SQLite→PostgreSQL é idempotente e não apaga `agenda.db`.
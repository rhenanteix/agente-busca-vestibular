# Integração com a Ribeira Connect

A Rota Universitária consome a Rota Education API. Não altere o repositório da plataforma consumidora a partir deste projeto.

## Next.js

```ts
const base = process.env.ROTA_API_URL!;
const page = await fetch(`${base}/api/v1/instituicoes?estado=SP`, { next: { revalidate: 60 } }).then(r => r.json());
```

## Chat com IA

```ts
await fetch(`${base}/api/v1/ai/chat`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ message: "Quais vestibulares estão abertos?" })
});
```

## Sincronização incremental

Use `GET /api/v1/changes?since=...` e `ETag`/`If-None-Match` nos datasets. Preserve os exports JSON/CSV/ICS e webhooks legados durante a transição.
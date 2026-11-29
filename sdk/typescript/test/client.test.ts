import { test } from "node:test";
import assert from "node:assert/strict";
import { RotaClient } from "../src/index.ts";

test("institutions returns page", async () => {
  const client = new RotaClient({
    baseUrl: "https://api.example",
    fetch: async () => new Response(JSON.stringify({ data: [{ id: "i1" }], pagination: { page: 1, page_size: 20, total: 1, total_pages: 1 } }), { status: 200 }),
  });
  const page = await client.institutions({ cidade: "Registro" });
  assert.equal(page.data[0].id, "i1");
});
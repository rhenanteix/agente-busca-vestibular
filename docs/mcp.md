# MCP Server

O servidor MCP expõe ferramentas de leitura da Rota Education API sem acesso direto ao banco.

Ferramentas: `list_institutions`, `get_institution`, `search_courses`, `list_open_admissions`, `search_scholarships`, `list_academic_events`, `get_document`, `search_documents`, `compare_courses`, `get_upcoming_deadlines`, `get_data_sources`.

Execução:

```bash
ROTA_BASE_URL=http://127.0.0.1:8000 python -m mcp.server
```

O servidor usa JSON-RPC sobre stdin/stdout, schemas tipados, limites de resultado e não expõe ferramentas administrativas.
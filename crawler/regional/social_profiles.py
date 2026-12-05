"""Perfis oficiais de Instagram do Agente Escolar.

Perfis validados em 2026-12-04 via conta profissional conectada:
todos públicos, do tipo business, em Registro/SP. A lista é
expansível para os outros municípios do Vale do Ribeira, mas nenhum
perfil novo entra aqui sem validação do ``@`` — nunca inventar.

O cadastro no banco é idempotente (``upsert_social_profiles``): rodar
duas vezes não duplica nada. Os perfis passam a aparecer no endpoint
``GET /api/v1/social/profiles`` e as publicações classificadas em
``GET /api/v1/social/posts``.
"""
from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from ..persistence.models import SocialProfile

PERFIS_AGENTE_ESCOLAR: list[dict[str, Any]] = [
    {
        "id": "sp-unespregistro",
        "instituicao_id": "i-unesp-registro",
        "username": "unespregistro",
        "url": "https://www.instagram.com/unespregistro/",
        "nome": "UNESP Registro | FCAVR",
        "municipio": "Registro",
        "site_oficial": "https://www.registro.unesp.br/",
        "account_type": "business",
        "provider": "meta_business_discovery",
        "validado_em": "2026-12-04",
        "seguidores": 2304,
        "posts": 184,
    },
    {
        "id": "sp-fatecregistro",
        "instituicao_id": "i-fatec-registro",
        "username": "fatecregistro",
        "url": "https://www.instagram.com/fatecregistro/",
        "nome": "Fatec Registro",
        "municipio": "Registro",
        "site_oficial": "https://fatecregistro.cps.sp.gov.br/",
        "account_type": "business",
        "provider": "meta_business_discovery",
        "validado_em": "2026-12-04",
        "seguidores": 2910,
        "posts": 61,
    },
    {
        "id": "sp-rgtifsp",
        "instituicao_id": "i-ifsp-registro",
        "username": "rgtifsp",
        "url": "https://www.instagram.com/rgtifsp/",
        "nome": "IFSP Campus Registro Oficial",
        "municipio": "Registro",
        "site_oficial": "https://www.ifsp.edu.br/",
        "account_type": "business",
        "provider": "meta_business_discovery",
        "validado_em": "2026-12-04",
        "seguidores": 3896,
        "posts": 756,
    },
]


def listar_perfis() -> list[dict[str, Any]]:
    return [dict(perfil) for perfil in PERFIS_AGENTE_ESCOLAR]


def perfil_por_username(username: str) -> dict[str, Any] | None:
    return next(
        (perfil for perfil in PERFIS_AGENTE_ESCOLAR if perfil["username"] == username),
        None,
    )


def upsert_social_profiles(session: Session) -> list[str]:
    """Cadastra ou atualiza os 3 perfis (idempotente, sem duplicar)."""
    ids: list[str] = []
    for perfil in PERFIS_AGENTE_ESCOLAR:
        row = (
            session.query(SocialProfile)
            .filter_by(platform="instagram", username=perfil["username"])
            .one_or_none()
        )
        if row is None:
            row = SocialProfile(
                id=perfil["id"],
                instituicao_id=perfil["instituicao_id"],
                platform="instagram",
                username=perfil["username"],
                url=perfil["url"],
                account_type=perfil["account_type"],
                verification_status="pendente",
                provider=perfil["provider"],
                status="ativo",
            )
            session.add(row)
        else:
            row.url = perfil["url"]
            row.instituicao_id = perfil["instituicao_id"]
            row.account_type = perfil["account_type"]
            row.provider = perfil["provider"]
            row.status = "ativo"
        ids.append(row.id)
    session.flush()
    return ids

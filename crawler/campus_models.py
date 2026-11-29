import hashlib
from dataclasses import dataclass, field


@dataclass
class Curso:
    id: str
    instituicao: str
    nome: str
    modalidade: str
    turno: str
    grau: str
    duracao: str | None = None
    vagas: str | None = None
    url_fonte: str | None = None
    atualizado_em: str | None = None

    @staticmethod
    def gerar_id(instituicao: str, nome: str) -> str:
        return hashlib.sha1(f"{instituicao}|{nome}".encode(), usedforsecurity=False).hexdigest()[:16]

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "instituicao": self.instituicao,
            "nome": self.nome,
            "modalidade": self.modalidade,
            "turno": self.turno,
            "grau": self.grau,
            "duracao": self.duracao,
            "vagas": self.vagas,
            "url_fonte": self.url_fonte,
            "atualizado_em": self.atualizado_em,
        }


@dataclass
class Edital:
    id: str
    instituicao: str
    titulo: str
    numero: str | None = None
    data_publicacao: str | None = None
    tipo: str | None = None
    url_pdf: str | None = None
    texto_extraido: str | None = None
    atualizado_em: str | None = None

    @staticmethod
    def gerar_id(instituicao: str, titulo: str) -> str:
        return hashlib.sha1(f"{instituicao}|{titulo}".encode(), usedforsecurity=False).hexdigest()[:16]

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "instituicao": self.instituicao,
            "titulo": self.titulo,
            "numero": self.numero,
            "data_publicacao": self.data_publicacao,
            "tipo": self.tipo,
            "url_pdf": self.url_pdf,
            "texto_extraido": self.texto_extraido,
            "atualizado_em": self.atualizado_em,
        }


@dataclass
class CalendarioAcademico:
    id: str
    instituicao: str
    ano: int
    semestre: int
    descricao: str | None = None
    url_pdf: str | None = None
    data_inicio: str | None = None
    data_fim: str | None = None
    atualizado_em: str | None = None

    @staticmethod
    def gerar_id(instituicao: str, ano: int, semestre: int) -> str:
        return hashlib.sha1(f"{instituicao}|{ano}|{semestre}".encode(), usedforsecurity=False).hexdigest()[:16]

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "instituicao": self.instituicao,
            "ano": self.ano,
            "semestre": self.semestre,
            "descricao": self.descricao,
            "url_pdf": self.url_pdf,
            "data_inicio": self.data_inicio,
            "data_fim": self.data_fim,
            "atualizado_em": self.atualizado_em,
        }


@dataclass
class EventoCampus:
    id: str
    instituicao: str
    titulo: str
    data_inicio: str
    data_fim: str | None = None
    tipo: str | None = None
    url: str | None = None
    descricao: str | None = None
    local: str | None = None
    atualizado_em: str | None = None

    @staticmethod
    def gerar_id(instituicao: str, titulo: str, data_inicio: str) -> str:
        return hashlib.sha1(f"{instituicao}|{titulo}|{data_inicio}".encode(), usedforsecurity=False).hexdigest()[:16]

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "instituicao": self.instituicao,
            "titulo": self.titulo,
            "data_inicio": self.data_inicio,
            "data_fim": self.data_fim,
            "tipo": self.tipo,
            "url": self.url,
            "descricao": self.descricao,
            "local": self.local,
            "atualizado_em": self.atualizado_em,
        }


@dataclass
class BolsaAuxilio:
    id: str
    instituicao: str
    nome: str
    tipo: str
    descricao: str | None = None
    edital_url: str | None = None
    prazo_inscricao: str | None = None
    valor: str | None = None
    requisitos: str | None = None
    atualizado_em: str | None = None

    @staticmethod
    def gerar_id(instituicao: str, nome: str) -> str:
        return hashlib.sha1(f"{instituicao}|{nome}".encode(), usedforsecurity=False).hexdigest()[:16]

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "instituicao": self.instituicao,
            "nome": self.nome,
            "tipo": self.tipo,
            "descricao": self.descricao,
            "edital_url": self.edital_url,
            "prazo_inscricao": self.prazo_inscricao,
            "valor": self.valor,
            "requisitos": self.requisitos,
            "atualizado_em": self.atualizado_em,
        }


@dataclass
class Vestibular:
    id: str
    instituicao: str
    edicao: str
    url: str | None = None
    inscricoes_inicio: str | None = None
    inscricoes_fim: str | None = None
    prova_data: str | None = None
    resultado_data: str | None = None
    edital_url: str | None = None
    cursos: list[str] = field(default_factory=list)
    atualizado_em: str | None = None

    @staticmethod
    def gerar_id(instituicao: str, edicao: str) -> str:
        return hashlib.sha1(f"{instituicao}|{edicao}".encode(), usedforsecurity=False).hexdigest()[:16]

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "instituicao": self.instituicao,
            "edicao": self.edicao,
            "url": self.url,
            "inscricoes_inicio": self.inscricoes_inicio,
            "inscricoes_fim": self.inscricoes_fim,
            "prova_data": self.prova_data,
            "resultado_data": self.resultado_data,
            "edital_url": self.edital_url,
            "cursos": self.cursos,
            "atualizado_em": self.atualizado_em,
        }


@dataclass
class CampusData:
    instituicao: str
    cursos: list[Curso] = field(default_factory=list)
    editais: list[Edital] = field(default_factory=list)
    calendarios: list[CalendarioAcademico] = field(default_factory=list)
    eventos: list[EventoCampus] = field(default_factory=list)
    bolsas: list[BolsaAuxilio] = field(default_factory=list)
    vestibular: Vestibular | None = None
    atualizado_em: str | None = None

    def to_dict(self) -> dict:
        return {
            "instituicao": self.instituicao,
            "cursos": [c.to_dict() for c in self.cursos],
            "editais": [e.to_dict() for e in self.editais],
            "calendarios": [c.to_dict() for c in self.calendarios],
            "eventos": [e.to_dict() for e in self.eventos],
            "bolsas": [b.to_dict() for b in self.bolsas],
            "vestibular": self.vestibular.to_dict() if self.vestibular else None,
            "atualizado_em": self.atualizado_em,
        }
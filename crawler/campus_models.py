from dataclasses import dataclass, field
from typing import Optional, List
from datetime import date
from .common import hashlib


@dataclass
class Curso:
    id: str
    instituicao: str
    nome: str
    modalidade: str
    turno: str
    grau: str
    duracao: Optional[str] = None
    vagas: Optional[str] = None
    url_fonte: Optional[str] = None
    atualizado_em: Optional[str] = None

    @staticmethod
    def gerar_id(instituicao: str, nome: str) -> str:
        return hashlib.sha1(f"{instituicao}|{nome}".encode()).hexdigest()[:16]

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
    numero: Optional[str] = None
    data_publicacao: Optional[str] = None
    tipo: Optional[str] = None
    url_pdf: Optional[str] = None
    texto_extraido: Optional[str] = None
    atualizado_em: Optional[str] = None

    @staticmethod
    def gerar_id(instituicao: str, titulo: str) -> str:
        return hashlib.sha1(f"{instituicao}|{titulo}".encode()).hexdigest()[:16]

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
    descricao: Optional[str] = None
    url_pdf: Optional[str] = None
    data_inicio: Optional[str] = None
    data_fim: Optional[str] = None
    atualizado_em: Optional[str] = None

    @staticmethod
    def gerar_id(instituicao: str, ano: int, semestre: int) -> str:
        return hashlib.sha1(f"{instituicao}|{ano}|{semestre}".encode()).hexdigest()[:16]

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
    data_fim: Optional[str] = None
    tipo: Optional[str] = None
    url: Optional[str] = None
    descricao: Optional[str] = None
    local: Optional[str] = None
    atualizado_em: Optional[str] = None

    @staticmethod
    def gerar_id(instituicao: str, titulo: str, data_inicio: str) -> str:
        return hashlib.sha1(f"{instituicao}|{titulo}|{data_inicio}".encode()).hexdigest()[:16]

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
    descricao: Optional[str] = None
    edital_url: Optional[str] = None
    prazo_inscricao: Optional[str] = None
    valor: Optional[str] = None
    requisitos: Optional[str] = None
    atualizado_em: Optional[str] = None

    @staticmethod
    def gerar_id(instituicao: str, nome: str) -> str:
        return hashlib.sha1(f"{instituicao}|{nome}".encode()).hexdigest()[:16]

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
    url: Optional[str] = None
    inscricoes_inicio: Optional[str] = None
    inscricoes_fim: Optional[str] = None
    prova_data: Optional[str] = None
    resultado_data: Optional[str] = None
    edital_url: Optional[str] = None
    cursos: List[str] = field(default_factory=list)
    atualizado_em: Optional[str] = None

    @staticmethod
    def gerar_id(instituicao: str, edicao: str) -> str:
        return hashlib.sha1(f"{instituicao}|{edicao}".encode()).hexdigest()[:16]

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
    cursos: List[Curso] = field(default_factory=list)
    editais: List[Edital] = field(default_factory=list)
    calendarios: List[CalendarioAcademico] = field(default_factory=list)
    eventos: List[EventoCampus] = field(default_factory=list)
    bolsas: List[BolsaAuxilio] = field(default_factory=list)
    vestibular: Optional[Vestibular] = None
    atualizado_em: Optional[str] = None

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
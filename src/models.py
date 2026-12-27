"""Contratos Pydantic v2 alinhados a docs/F1_ARQUITETURA_GRAFO.md."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

TipoSinal = Literal[
    "RNTRC_ANTT",
    "LICITACAO_PNCP",
    "VAGA_MOTORISTA_DE",
    "PAGINA_FROTA",
]

StatusProcessamento = Literal[
    "QUALIFICADO_AGUARDANDO_REVISAO",
    "PRIORIDADE_MEDIA",
    "BAIXA_ADERENCIA",
    "BLOQUEADO_INATIVA",
    "BLOQUEADO_BLOCKLIST",
    "REVISAO_MANUAL_API",
]

StatusEnvio = Literal[
    "AGUARDANDO_APROVACAO_HUMANA",
    "NAO_APLICAVEL",
]

AlertaLGPD = Literal[
    "OK_SOMENTE_PJ",
    "PII_BLOQUEADA",
]


class SinalFrotaVerificavel(BaseModel):
    tipo: TipoSinal
    resumo_factual: str
    url_fonte: str
    verificado: bool = True


class EmpresaInput(BaseModel):
    cnpj: str
    nome_informado: str
    em_blocklist: bool = False
    sinais_manuais: list[SinalFrotaVerificavel] = Field(default_factory=list)


class DadosPublicosCNPJ(BaseModel):
    cnpj: str
    razao_social: str
    nome_fantasia: str = ""
    situacao_cadastral: str
    data_inicio_atividade: date
    porte: str
    capital_social: float = Field(ge=0.0)
    cnae_principal_codigo: str
    cnae_principal_descricao: str
    cnaes_secundarios: list[str] = Field(default_factory=list)
    uf: str
    municipio: str
    site_oficial_verificado: str = ""
    pagina_corporativa_verificada: str = ""
    fonte_api: str
    fonte_url: str
    coletado_em_utc: str


class DetalhamentoScore(BaseModel):
    cnae_aderencia: float = Field(ge=0.0, le=3.0)
    porte_financeiro: float = Field(ge=0.0, le=2.0)
    situacao_maturidade: float = Field(ge=0.0, le=1.0)
    sinais_frota_verificaveis: float = Field(ge=0.0, le=3.0)
    presenca_digital: float = Field(ge=0.0, le=1.0)


class ResultadoQualificacao(BaseModel):
    cnpj: str
    cnpj_formatado: str
    razao_social: str
    nome_fantasia: str = ""
    uf: str = ""
    municipio: str = ""
    situacao_cadastral: str = ""
    porte: str = ""
    capital_social: float = 0.0
    cnae_principal: str = ""
    status_processamento: StatusProcessamento
    score_total: float = Field(ge=0.0, le=10.0)
    detalhamento_score: DetalhamentoScore
    elegivel_llm: bool
    justificativa_auditavel: str
    fontes_urls: list[str] = Field(default_factory=list)
    assunto_rascunho: str = ""
    rascunho_abordagem: str = ""
    status_envio: StatusEnvio
    alerta_lgpd: AlertaLGPD = "OK_SOMENTE_PJ"
    alertas_pii: list[str] = Field(default_factory=list)
    fonte_api: str = ""


class ResumoPiloto(BaseModel):
    modo_execucao: str
    data_referencia: str
    total_empresas_entrada: int
    total_processadas: int
    duplicadas_removidas: int
    quentes_acima_7: int
    mornas_5_a_7: int
    baixa_aderencia: int
    bloqueadas_inativas: int
    bloqueadas_blocklist: int
    revisao_manual_api: int
    chamadas_api_cnpj: int
    chamadas_llm: int
    economia_llm_percentual: float
    registros_pii_bloqueada: int
    custo_estimado_piloto_brl: float
    score_medio_ativas: float

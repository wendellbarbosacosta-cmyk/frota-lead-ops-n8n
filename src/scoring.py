"""Motor determinístico de scoring 0–10 conforme docs/F1_MATRIZ_SCORING_CUSTOS.md."""

from __future__ import annotations

import re
from datetime import date

from src.cnpj_utils import formatar_cnpj, limpar_cnpj
from src.models import (
    DadosPublicosCNPJ,
    DetalhamentoScore,
    ResultadoQualificacao,
    SinalFrotaVerificavel,
)

# Prefixos CNAE de alta aderência direta à locação/terceirização de frotas pesadas.
_CNAE_ALTA_PREFIXOS = (
    "4930",  # Transporte rodoviário de carga
    "4211",  # Construção de rodovias e ferrovias
    "4212",  # Obras de artes especiais
    "4213",  # Obras de urbanização
    "4221",  # Obras para geração/distribuição de energia
    "4222",  # Construção de redes de abastecimento/coleta
    "4292",  # Montagem de instalações industriais
    "4299",  # Obras de engenharia civil
    "4313",  # Obras de terraplenagem
    "3811",  # Coleta de resíduos não-perigosos
    "3812",  # Coleta de resíduos perigosos
    "0810",  # Extração de pedra, areia e argila
    "0710",  # Extração de minério de ferro
    "7719",  # Locação de meios de transporte / equipamentos pesados
    "7732",  # Aluguel de máquinas e equipamentos para construção
)

# Prefixos CNAE de aderência média (operação com distribuição física / agro / atacado).
_CNAE_MEDIA_PREFIXOS = (
    "4639",  # Atacado de produtos alimentícios
    "4649",  # Atacado de equipamentos/artigos
    "4671",  # Atacado de madeira e produtos derivados
    "4679",  # Atacado de materiais de construção
    "5211",  # Armazenamento
    "5212",  # Carga e descarga
    "0111",  # Cultivo de cereais (agro logística)
    "0115",  # Cultivo de soja (agro logística)
    "1011",  # Frigorífico / abate de bovinos
    "2330",  # Artefatos de concreto/cimento
)

_DOMINIOS_SOCIAIS_PESSOAIS = (
    "instagram.com",
    "facebook.com",
    "tiktok.com",
    "twitter.com",
    "x.com",
)


def _limpar_cnae(codigo: str) -> str:
    return re.sub(r"\D", "", codigo or "")


def _url_valida(url: str) -> bool:
    return url.startswith(("https://", "http://")) and "." in url


def _pontuar_cnae(principal: str, secundarios: list[str]) -> tuple[float, str]:
    c_pri = _limpar_cnae(principal)
    if any(c_pri.startswith(p) for p in _CNAE_ALTA_PREFIXOS):
        return 3.0, f"CNAE principal {c_pri} aderente a frota pesada (+3,0)"
    if any(c_pri.startswith(p) for p in _CNAE_MEDIA_PREFIXOS):
        return 1.5, f"CNAE principal {c_pri} de distribuição/operação física (+1,5)"
    for sec in secundarios:
        c_sec = _limpar_cnae(sec)
        if any(c_sec.startswith(p) for p in _CNAE_ALTA_PREFIXOS):
            return 1.5, f"CNAE secundário {c_sec} aderente a frota pesada (+1,5)"
    return 0.0, f"CNAE {c_pri or 'ausente'} sem aderência direta (+0,0)"


def _pontuar_porte_capital(porte: str, capital_social: float) -> tuple[float, str]:
    porte_up = (porte or "").upper()
    if "DEMAIS" in porte_up or "MÉDIO" in porte_up or "GRANDE" in porte_up:
        return 2.0, f"Porte {porte_up} (+2,0)"
    if capital_social >= 1_000_000.0:
        return 2.0, "Capital social >= R$ 1M (+2,0)"
    if "EPP" in porte_up or "PEQUENO" in porte_up or capital_social >= 100_000.0:
        return 1.0, f"Porte {porte_up or 'N/I'} / capital >= R$ 100k (+1,0)"
    return 0.0, f"Porte {porte_up or 'ME/MEI'} / capital < R$ 100k (+0,0)"


def _pontuar_maturidade(data_inicio: date, data_ref: date) -> tuple[float, str]:
    anos = (data_ref - data_inicio).days / 365.25
    if anos >= 5.0:
        return 1.0, f"ATIVA há {anos:.1f} anos (+1,0)"
    if anos >= 2.0:
        return 0.5, f"ATIVA há {anos:.1f} anos (+0,5)"
    return 0.0, f"ATIVA há {anos:.1f} anos (<2 anos) (+0,0)"


def _pontuar_sinais(sinais: list[SinalFrotaVerificavel]) -> tuple[float, list[str], str]:
    urls_validas: list[str] = []
    vistos: set[str] = set()
    for s in sinais:
        if not s.verificado or not _url_valida(s.url_fonte):
            continue
        if s.url_fonte in vistos:
            continue
        vistos.add(s.url_fonte)
        urls_validas.append(s.url_fonte)
    qtd_contada = min(len(urls_validas), 2)
    pontos = qtd_contada * 1.5
    if qtd_contada == 0:
        return 0.0, [], "Sem sinais públicos verificáveis (+0,0)"
    return (
        pontos,
        urls_validas[:2],
        f"{qtd_contada} sinal(is) público(s) verificável(is) (+{pontos:.1f})".replace(".", ","),
    )


def _pontuar_presenca_digital(site: str, pagina_corp: str) -> tuple[float, str, str]:
    if _url_valida(site) and not any(d in site.lower() for d in _DOMINIOS_SOCIAIS_PESSOAIS):
        return 1.0, site, "Site institucional próprio verificável (+1,0)"
    if _url_valida(pagina_corp):
        return 0.5, pagina_corp, "Página corporativa verificável (+0,5)"
    return 0.0, "", "Sem presença digital institucional verificável (+0,0)"


def calcular_qualificacao(
    dados: DadosPublicosCNPJ,
    sinais: list[SinalFrotaVerificavel],
    data_referencia: date = date(2026, 12, 27),
) -> ResultadoQualificacao:
    """Calcula a pontuação determinística 0–10 e define elegibilidade ao LLM."""
    cnpj_limpo = limpar_cnpj(dados.cnpj)
    cnpj_fmt = formatar_cnpj(cnpj_limpo)
    fontes: list[str] = [dados.fonte_url] if _url_valida(dados.fonte_url) else []

    if (dados.situacao_cadastral or "").upper() != "ATIVA":
        return ResultadoQualificacao(
            cnpj=cnpj_limpo,
            cnpj_formatado=cnpj_fmt,
            razao_social=dados.razao_social,
            nome_fantasia=dados.nome_fantasia,
            uf=dados.uf,
            municipio=dados.municipio,
            situacao_cadastral=(dados.situacao_cadastral or "").upper(),
            porte=dados.porte,
            capital_social=dados.capital_social,
            cnae_principal=dados.cnae_principal_codigo,
            status_processamento="BLOQUEADO_INATIVA",
            score_total=0.0,
            detalhamento_score=DetalhamentoScore(
                cnae_aderencia=0.0,
                porte_financeiro=0.0,
                situacao_maturidade=0.0,
                sinais_frota_verificaveis=0.0,
                presenca_digital=0.0,
            ),
            elegivel_llm=False,
            justificativa_auditavel=(
                f"Trava de segurança: situação cadastral {dados.situacao_cadastral.upper()} "
                "(diferente de ATIVA) → score zerado automaticamente."
            ),
            fontes_urls=fontes,
            status_envio="NAO_APLICAVEL",
            fonte_api=dados.fonte_api,
        )

    p_cnae, j_cnae = _pontuar_cnae(dados.cnae_principal_codigo, dados.cnaes_secundarios)
    p_porte, j_porte = _pontuar_porte_capital(dados.porte, dados.capital_social)
    p_mat, j_mat = _pontuar_maturidade(dados.data_inicio_atividade, data_referencia)
    p_sinais, urls_sinais, j_sinais = _pontuar_sinais(sinais)
    p_dig, url_dig, j_dig = _pontuar_presenca_digital(
        dados.site_oficial_verificado, dados.pagina_corporativa_verificada
    )

    for url in [*urls_sinais, *([url_dig] if url_dig else [])]:
        if url not in fontes:
            fontes.append(url)

    score_total = round(min(10.0, p_cnae + p_porte + p_mat + p_sinais + p_dig), 1)
    elegivel_llm = score_total > 7.0

    if elegivel_llm:
        status_proc = "QUALIFICADO_AGUARDANDO_REVISAO"
        status_envio = "AGUARDANDO_APROVACAO_HUMANA"
    elif score_total >= 5.0:
        status_proc = "PRIORIDADE_MEDIA"
        status_envio = "NAO_APLICAVEL"
    else:
        status_proc = "BAIXA_ADERENCIA"
        status_envio = "NAO_APLICAVEL"

    justificativa = "; ".join([j_cnae, j_porte, j_mat, j_sinais, j_dig]) + "."

    return ResultadoQualificacao(
        cnpj=cnpj_limpo,
        cnpj_formatado=cnpj_fmt,
        razao_social=dados.razao_social,
        nome_fantasia=dados.nome_fantasia,
        uf=dados.uf,
        municipio=dados.municipio,
        situacao_cadastral="ATIVA",
        porte=dados.porte,
        capital_social=dados.capital_social,
        cnae_principal=dados.cnae_principal_codigo,
        status_processamento=status_proc,
        score_total=score_total,
        detalhamento_score=DetalhamentoScore(
            cnae_aderencia=p_cnae,
            porte_financeiro=p_porte,
            situacao_maturidade=p_mat,
            sinais_frota_verificaveis=p_sinais,
            presenca_digital=p_dig,
        ),
        elegivel_llm=elegivel_llm,
        justificativa_auditavel=justificativa,
        fontes_urls=fontes,
        status_envio=status_envio,
        fonte_api=dados.fonte_api,
    )

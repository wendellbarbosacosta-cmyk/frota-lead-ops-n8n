"""Guardrail automático de LGPD para bloqueio de dados pessoais (PF) em textos livres."""

from __future__ import annotations

import re

_PLACEHOLDER = "[REMOVIDO_LGPD]"

_PADRAO_CNPJ_FORMATADO = re.compile(r"\b\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}\b")
_PADRAO_CPF = re.compile(r"(?<!\d)\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?!\d)")
_PADRAO_CELULAR_BR = re.compile(r"(?<!\d)(?:\+?55\s?)?\(?\d{2}\)?\s?9\d{4}-?\d{4}(?!\d)")
_DOMINIOS_PESSOAIS = (
    "gmail.com",
    "hotmail.com",
    "outlook.com",
    "yahoo.com",
    "yahoo.com.br",
    "icloud.com",
    "uol.com.br",
    "bol.com.br",
    "live.com",
)
_PADRAO_EMAIL_PESSOAL = re.compile(
    r"\b[\w.+-]+@(?:" + "|".join(re.escape(d) for d in _DOMINIOS_PESSOAIS) + r")\b",
    re.IGNORECASE,
)


def sanitizar_texto_lgpd(texto: str) -> tuple[str, str, list[str]]:
    """Varre texto contra CPF, celulares BR e e-mails pessoais preservando CNPJs.

    Retorna (texto_sanitizado, status_alerta, categorias_detectadas).
    """
    if not texto:
        return "", "OK_SOMENTE_PJ", []

    # Protege CNPJs formatados para evitar falso positivo parcial.
    cnpjs_guardados: dict[str, str] = {}

    def _proteger_cnpj(match: re.Match[str]) -> str:
        token = f"__CNPJ_SAFE_{len(cnpjs_guardados)}__"
        cnpjs_guardados[token] = match.group(0)
        return token

    limpo = _PADRAO_CNPJ_FORMATADO.sub(_proteger_cnpj, texto)
    alertas: list[str] = []

    limpo, n_cpf = _PADRAO_CPF.subn(_PLACEHOLDER, limpo)
    if n_cpf:
        alertas.append(f"CPF:{n_cpf}")

    limpo, n_cel = _PADRAO_CELULAR_BR.subn(_PLACEHOLDER, limpo)
    if n_cel:
        alertas.append(f"CELULAR_PF:{n_cel}")

    limpo, n_email = _PADRAO_EMAIL_PESSOAL.subn(_PLACEHOLDER, limpo)
    if n_email:
        alertas.append(f"EMAIL_PESSOAL:{n_email}")

    for token, cnpj_original in cnpjs_guardados.items():
        limpo = limpo.replace(token, cnpj_original)

    status = "PII_BLOQUEADA" if alertas else "OK_SOMENTE_PJ"
    return limpo, status, alertas

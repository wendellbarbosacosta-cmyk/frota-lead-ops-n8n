"""Utilitários de normalização, validação (Módulo 11) e geração de CNPJs válidos."""

from __future__ import annotations

import re

_PESOS_DV1 = (5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)
_PESOS_DV2 = (6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)


def limpar_cnpj(valor: str) -> str:
    """Remove caracteres não numéricos de um CNPJ."""
    return re.sub(r"\D", "", valor or "")


def formatar_cnpj(valor: str) -> str:
    """Formata um CNPJ de 14 dígitos como XX.XXX.XXX/XXXX-XX."""
    digitos = limpar_cnpj(valor)
    if len(digitos) != 14:
        return digitos
    return (
        f"{digitos[:2]}.{digitos[2:5]}.{digitos[5:8]}/"
        f"{digitos[8:12]}-{digitos[12:]}"
    )


def _calcular_digito(base: str, pesos: tuple[int, ...]) -> str:
    soma = sum(int(d) * p for d, p in zip(base, pesos, strict=True))
    resto = soma % 11
    return "0" if resto < 2 else str(11 - resto)


def validar_cnpj(valor: str) -> bool:
    """Valida se a string representa um CNPJ matematicamente válido (Módulo 11)."""
    digitos = limpar_cnpj(valor)
    if len(digitos) != 14 or len(set(digitos)) == 1:
        return False
    dv1 = _calcular_digito(digitos[:12], _PESOS_DV1)
    dv2 = _calcular_digito(digitos[:12] + dv1, _PESOS_DV2)
    return digitos[12:] == dv1 + dv2


def gerar_cnpj_valido(raiz12: str) -> str:
    """Gera um CNPJ de 14 dígitos válido a partir de uma raiz numérica de 12 dígitos."""
    base = limpar_cnpj(raiz12)
    if len(base) != 12 or len(set(base)) == 1:
        raise ValueError("raiz12 deve conter exatamente 12 dígitos não repetidos.")
    dv1 = _calcular_digito(base, _PESOS_DV1)
    dv2 = _calcular_digito(base + dv1, _PESOS_DV2)
    return base + dv1 + dv2

"""Gerador de rascunhos curtos de abordagem (somente para leads ATIVA com score > 7,0)."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

from src.lgpd_guard import sanitizar_texto_lgpd
from src.models import ResultadoQualificacao, SinalFrotaVerificavel


def _chamar_llm_compativel(
    resultado: ResultadoQualificacao,
    sinais: list[SinalFrotaVerificavel],
    api_key: str,
    base_url: str,
    model: str,
) -> tuple[str, str]:
    fatos = [
        f"Razão social: {resultado.razao_social}",
        f"Local: {resultado.municipio}/{resultado.uf}",
    ]
    fatos.append(f"Porte: {resultado.porte} | CNAE: {resultado.cnae_principal}")
    for s in sinais:
        if s.verificado:
            fatos.append(f"Sinal verificado ({s.tipo}): {s.resumo_factual} [{s.url_fonte}]")

    prompt = (
        "Escreva um rascunho curto de abordagem comercial B2B em português brasileiro "
        "(máx. 450 caracteres), sem inventar dados além dos fatos listados, sem pedir "
        "dados pessoais e focado em locação/terceirização de frotas pesadas. "
        "Responda SOMENTE JSON com chaves 'assunto' e 'rascunho'.\n\n"
        + "\n".join(fatos)
    )
    payload = {
        "model": model,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": "Você é um analista comercial B2B factual e objetivo."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
    }
    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    content = json.loads(data["choices"][0]["message"]["content"])
    return str(content.get("assunto", "")).strip(), str(content.get("rascunho", "")).strip()


def _rascunho_deterministico_demo(
    resultado: ResultadoQualificacao,
    sinais: list[SinalFrotaVerificavel],
) -> tuple[str, str]:
    nome = resultado.nome_fantasia or resultado.razao_social
    sinal_txt = ""
    for s in sinais:
        if s.verificado:
            sinal_txt = f" Notei o sinal público: {s.resumo_factual.rstrip('.')}."
            break
    assunto = f"Otimização de frota pesada — {nome}"
    rascunho = (
        f"Olá, equipe da {nome}. Acompanhando empresas de {resultado.municipio}/{resultado.uf} "
        f"com aderência operacional (CNAE {resultado.cnae_principal}), estruturei um comparativo "
        f"objetivo de terceirização de frotas pesadas.{sinal_txt} "
        "Caso faça sentido avaliar redução de custo de manutenção e disponibilidade, "
        "posso enviar um resumo técnico de 1 página sem compromisso."
    )
    return assunto, rascunho


def gerar_rascunho_seguro(
    resultado: ResultadoQualificacao,
    sinais: list[SinalFrotaVerificavel],
    modo: str = "demo",
) -> ResultadoQualificacao:
    """Gera rascunho apenas se elegivel_llm=True e aplica guardrail LGPD."""
    if not resultado.elegivel_llm:
        return resultado

    api_key = os.getenv("LLM_API_KEY", "").strip()
    if modo == "live" and api_key:
        base_url = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
        model = os.getenv("LLM_MODEL", "gpt-4o-mini")
        try:
            assunto, rascunho = _chamar_llm_compativel(resultado, sinais, api_key, base_url, model)
        except (urllib.error.URLError, TimeoutError, KeyError, ValueError, OSError):
            assunto, rascunho = _rascunho_deterministico_demo(resultado, sinais)
    else:
        assunto, rascunho = _rascunho_deterministico_demo(resultado, sinais)

    assunto_limpo, st_a, al_a = sanitizar_texto_lgpd(assunto)
    rascunho_limpo, st_r, al_r = sanitizar_texto_lgpd(rascunho)
    just_limpa, st_j, al_j = sanitizar_texto_lgpd(resultado.justificativa_auditavel)

    alertas = [*al_a, *al_r, *al_j]
    status_lgpd = "PII_BLOQUEADA" if "PII_BLOQUEADA" in (st_a, st_r, st_j) else "OK_SOMENTE_PJ"

    return resultado.model_copy(
        update={
            "assunto_rascunho": assunto_limpo,
            "rascunho_abordagem": rascunho_limpo,
            "justificativa_auditavel": just_limpa,
            "alerta_lgpd": status_lgpd,
            "alertas_pii": alertas,
            "status_envio": "AGUARDANDO_APROVACAO_HUMANA",
        }
    )

"""Testes automatizados de segurança, zero segredos e integridade dos workflows n8n/Make."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
N8N_FILE = ROOT / "workflows/n8n/prospeccao_b2b_frotas_n8n.json"
MAKE_FILE = ROOT / "workflows/make/prospeccao_b2b_frotas_make_blueprint.json"
ENV_EXAMPLE = ROOT / ".env.example"

FORBIDDEN_NODE_KEYWORDS = (
    "sendemail",
    "emailsend",
    "gmail",
    "smtp",
    "mailgun",
    "sendgrid",
    "whatsapp",
    "evolution",
    "telegram",
    "twilio",
    "slack",
    "linkedin",
    "discord",
    "teams",
    "sms",
)

SECRET_PATTERNS = (
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"AIza[0-9A-Za-z\-_]{20,}"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"xox[baprs]-[A-Za-z0-9\-]{10,}"),
)


def _coletar_modulos_make(flow: list[dict[str, object]]) -> list[str]:
    modulos: list[str] = []
    for node in flow:
        if "module" in node:
            modulos.append(str(node["module"]).lower())
        if isinstance(node.get("onerror"), list):
            modulos.extend(_coletar_modulos_make(node["onerror"]))  # type: ignore[arg-type]
        if isinstance(node.get("routes"), list):
            for route in node["routes"]:  # type: ignore[union-attr]
                if isinstance(route, dict) and isinstance(route.get("flow"), list):
                    modulos.extend(_coletar_modulos_make(route["flow"]))
    return modulos


def test_n8n_estrutura_e_conexoes_validas() -> None:
    wf = json.loads(N8N_FILE.read_text(encoding="utf-8"))
    assert wf["active"] is False
    nodes = wf["nodes"]
    ids = [n["id"] for n in nodes]
    names = [n["name"] for n in nodes]
    assert len(ids) == len(set(ids)), "IDs de nós n8n duplicados"
    assert len(names) == len(set(names)), "Nomes de nós n8n duplicados"

    node_set = set(names)
    for origem, outputs in wf["connections"].items():
        assert origem in node_set, f"Conexão de origem inexistente: {origem}"
        for branch_list in outputs.get("main", []):
            for edge in branch_list:
                assert edge["node"] in node_set, f"Destino inexistente: {edge['node']}"

    # Fallback BrasilAPI -> ReceitaWS precisa estar conectado na saída de erro (índice 1)
    br_branches = wf["connections"]["Consultar BrasilAPI (CNPJ)"]["main"]
    assert len(br_branches) == 2
    assert any(e["node"] == "Fallback ReceitaWS (CNPJ)" for e in br_branches[1])


def test_n8n_zero_nos_envio_automatico() -> None:
    wf = json.loads(N8N_FILE.read_text(encoding="utf-8"))
    for node in wf["nodes"]:
        tipo = str(node.get("type", "")).lower()
        for proibido in FORBIDDEN_NODE_KEYWORDS:
            assert proibido not in tipo, f"Nó proibido [{tipo}] encontrado no n8n!"


def test_make_estrutura_e_zero_modulos_envio() -> None:
    bp = json.loads(MAKE_FILE.read_text(encoding="utf-8"))
    assert bp["active"] is False
    modulos = _coletar_modulos_make(bp["flow"])
    assert len(modulos) >= 6
    for mod in modulos:
        for proibido in FORBIDDEN_NODE_KEYWORDS:
            assert proibido not in mod, f"Módulo proibido [{mod}] encontrado no Make!"


def test_invariantes_seguranca_e_env_example() -> None:
    raw_n8n = N8N_FILE.read_text(encoding="utf-8")
    assert "AGUARDANDO_APROVACAO_HUMANA" in raw_n8n
    assert "[REMOVIDO_LGPD]" in raw_n8n
    assert "SCORING_THRESHOLD_LLM" in raw_n8n

    env_vars_declaradas: set[str] = set()
    for linha in ENV_EXAMPLE.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if linha and not linha.startswith("#") and "=" in linha:
            env_vars_declaradas.add(linha.split("=", 1)[0].strip())

    env_usadas = set(re.findall(r"\$env\.([A-Z0-9_]+)", raw_n8n))
    assert env_usadas, "Esperado ao menos uma variável $env.* no n8n"
    faltantes = env_usadas - env_vars_declaradas
    assert not faltantes, f"Variáveis não documentadas em .env.example: {sorted(faltantes)}"


def test_zero_segredos_em_todo_repositorio() -> None:
    extensoes = {".json", ".md", ".py", ".yml", ".yaml", ".example", ".toml", ".csv"}
    for arq in ROOT.rglob("*"):
        if ".git" in arq.parts or ".pytest_cache" in arq.parts or ".ruff_cache" in arq.parts:
            continue
        if arq.is_file() and arq.suffix in extensoes and arq.name != "test_workflow_security.py":
            txt = arq.read_text(encoding="utf-8", errors="ignore")
            for pat in SECRET_PATTERNS:
                assert not pat.search(txt), f"Possível chave secreta detectada em {arq}"

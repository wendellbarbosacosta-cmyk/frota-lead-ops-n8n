"""Testes unitários, de segurança LGPD e ponta a ponta (E2E) da Fase 2 (F2)."""

from __future__ import annotations

import csv
import json
import urllib.error
from datetime import date
from pathlib import Path

import pytest
from openpyxl import load_workbook

from src.cnpj_client import CNPJClient
from src.cnpj_utils import formatar_cnpj, gerar_cnpj_valido, validar_cnpj
from src.lgpd_guard import sanitizar_texto_lgpd
from src.models import DadosPublicosCNPJ, SinalFrotaVerificavel
from src.pipeline import carregar_blocklist, carregar_empresas, executar_pipeline
from src.scoring import calcular_qualificacao

ROOT = Path(__file__).resolve().parent.parent


def _dados_base(**overrides: object) -> DadosPublicosCNPJ:
    base: dict[str, object] = {
        "cnpj": gerar_cnpj_valido("202002020001"),
        "razao_social": "Empresa Teste LTDA",
        "nome_fantasia": "Teste Log",
        "situacao_cadastral": "ATIVA",
        "data_inicio_atividade": date(2015, 1, 1),
        "porte": "DEMAIS",
        "capital_social": 2_000_000.0,
        "cnae_principal_codigo": "4930202",
        "cnae_principal_descricao": "Transporte rodoviario de carga",
        "cnaes_secundarios": [],
        "uf": "DF",
        "municipio": "BRASILIA",
        "site_oficial_verificado": "https://teste-log.example",
        "pagina_corporativa_verificada": "",
        "fonte_api": "BrasilAPI",
        "fonte_url": "https://brasilapi.com.br/api/cnpj/v1/20200202000100",
        "coletado_em_utc": "2026-12-27T22:00:00Z",
    }
    base.update(overrides)
    return DadosPublicosCNPJ.model_validate(base)


def test_validar_e_gerar_cnpj() -> None:
    cnpj = gerar_cnpj_valido("112223330001")
    assert len(cnpj) == 14
    assert validar_cnpj(cnpj) is True
    assert validar_cnpj(formatar_cnpj(cnpj)) is True
    assert validar_cnpj("00000000000000") is False
    assert validar_cnpj(cnpj[:-1] + ("0" if cnpj[-1] != "0" else "1")) is False


def test_todos_20_cnpjs_entrada_validos_e_unicos() -> None:
    bl = carregar_blocklist(ROOT / "data/input/blocklist_cnpjs.csv")
    empresas, duplicadas = carregar_empresas(ROOT / "data/input/empresas_piloto_20.csv", bl)
    assert len(empresas) == 20
    assert duplicadas == 0
    assert all(validar_cnpj(e.cnpj) for e in empresas)


def test_scoring_trava_inativa_zera_score() -> None:
    for situacao in ("BAIXADA", "INAPTA", "SUSPENSA"):
        res = calcular_qualificacao(_dados_base(situacao_cadastral=situacao), [])
        assert res.score_total == 0.0
        assert res.elegivel_llm is False
        assert res.status_processamento == "BLOQUEADO_INATIVA"
        assert res.status_envio == "NAO_APLICAVEL"


def test_scoring_sem_fonte_verificavel_zero_pontos() -> None:
    sinais = [
        SinalFrotaVerificavel(
            tipo="PAGINA_FROTA",
            resumo_factual="Alegacao sem verificacao",
            url_fonte="nao-eh-url",
            verificado=True,
        ),
        SinalFrotaVerificavel(
            tipo="RNTRC_ANTT",
            resumo_factual="Nao verificado",
            url_fonte="https://demo.frotalead.example/ok",
            verificado=False,
        ),
    ]
    res = calcular_qualificacao(_dados_base(), sinais)
    assert res.detalhamento_score.sinais_frota_verificaveis == 0.0
    assert res.score_total == 7.0
    assert res.elegivel_llm is False  # Gate exige > 7.0!


def test_scoring_gate_7_5_elegivel_e_teto_10() -> None:
    sinais = [
        SinalFrotaVerificavel(
            tipo="PAGINA_FROTA",
            resumo_factual="Frota propria",
            url_fonte="https://demo.frotalead.example/a",
            verificado=True,
        ),
        SinalFrotaVerificavel(
            tipo="RNTRC_ANTT",
            resumo_factual="RNTRC ativo",
            url_fonte="https://demo.frotalead.example/b",
            verificado=True,
        ),
        SinalFrotaVerificavel(
            tipo="LICITACAO_PNCP",
            resumo_factual="Extra acima do teto",
            url_fonte="https://demo.frotalead.example/c",
            verificado=True,
        ),
    ]
    res = calcular_qualificacao(_dados_base(), sinais)
    assert res.detalhamento_score.sinais_frota_verificaveis == 3.0
    assert res.score_total == 10.0
    assert res.elegivel_llm is True
    assert res.status_envio == "AGUARDANDO_APROVACAO_HUMANA"

    # Exatamente 7.5: CNAE 3.0 + Porte 2.0 + Maturidade 1.0 + Sinal 1.5 + Digital 0.0
    res_75 = calcular_qualificacao(
        _dados_base(site_oficial_verificado=""),
        sinais[:1],
    )
    assert res_75.score_total == 7.5
    assert res_75.elegivel_llm is True


def test_lgpd_guard_bloqueia_pii_e_preserva_cnpj() -> None:
    texto = (
        "CNPJ 11.222.333/0001-81 com contato joao@gmail.com, "
        "CPF 123.456.789-00 e celular (61) 98888-7777."
    )
    limpo, status, alertas = sanitizar_texto_lgpd(texto)
    assert status == "PII_BLOQUEADA"
    assert "11.222.333/0001-81" in limpo
    assert "123.456.789-00" not in limpo
    assert "joao@gmail.com" not in limpo
    assert "98888-7777" not in limpo
    assert len(alertas) == 3

    pj_limpo, st_pj, al_pj = sanitizar_texto_lgpd(
        "CNPJ 11.222.333/0001-81 contato@empresa-log.com.br"
    )
    assert st_pj == "OK_SOMENTE_PJ"
    assert al_pj == []
    assert "contato@empresa-log.com.br" in pj_limpo


def test_cnpj_client_fallback_brasilapi_para_receitaws(tmp_path: Path) -> None:
    cnpj = gerar_cnpj_valido("303003030001")

    def fake_get(url: str) -> dict[str, object]:
        if "brasilapi" in url:
            raise urllib.error.URLError("timeout simulado")
        return {
            "status": "OK",
            "nome": "Fallback Transportes LTDA",
            "fantasia": "Fallback Log",
            "situacao": "ATIVA",
            "abertura": "10/05/2018",
            "porte": "DEMAIS",
            "capital_social": "1.500.000,00",
            "atividade_principal": [{"code": "49.30-2-02", "text": "Transporte"}],
            "atividades_secundarias": [],
            "uf": "SP",
            "municipio": "CAMPINAS",
        }

    client = CNPJClient(
        modo="live",
        cache_dir=tmp_path / "cache",
        http_getter=fake_get,
        max_retries=1,
        backoff_segundos=0.0,
    )
    dados = client.consultar(cnpj)
    assert dados is not None
    assert dados.fonte_api == "ReceitaWS"
    assert dados.cnae_principal_codigo == "4930202"
    assert dados.capital_social == 1_500_000.0


def test_cnpj_client_ambas_apis_falham_retorna_none(tmp_path: Path) -> None:
    cnpj = gerar_cnpj_valido("404004040001")

    def always_fail(url: str) -> dict[str, object]:
        raise urllib.error.URLError("offline")

    client = CNPJClient(
        modo="live",
        cache_dir=tmp_path / "cache",
        http_getter=always_fail,
        max_retries=1,
        backoff_segundos=0.0,
    )
    assert client.consultar(cnpj) is None


def test_pipeline_e2e_20_empresas(tmp_path: Path) -> None:
    resultados, resumo = executar_pipeline(
        input_path=ROOT / "data/input/empresas_piloto_20.csv",
        blocklist_path=ROOT / "data/input/blocklist_cnpjs.csv",
        snapshot_path=ROOT / "data/demo/snapshot_api_20_empresas.json",
        output_dir=tmp_path,
        modo="demo",
    )

    assert len(resultados) == 20
    assert resumo.total_processadas == 20
    assert resumo.quentes_acima_7 == 9
    assert resumo.mornas_5_a_7 == 5
    assert resumo.baixa_aderencia == 3
    assert resumo.bloqueadas_inativas == 2
    assert resumo.bloqueadas_blocklist == 1
    assert resumo.chamadas_api_cnpj == 19  # blocklist nunca chama API
    assert resumo.chamadas_llm == 9  # somente score > 7.0
    assert resumo.registros_pii_bloqueada == 0

    for r in resultados:
        if r.elegivel_llm:
            assert r.score_total > 7.0
            assert r.status_envio == "AGUARDANDO_APROVACAO_HUMANA"
            assert r.rascunho_abordagem != ""
            assert r.alerta_lgpd == "OK_SOMENTE_PJ"
        else:
            assert r.rascunho_abordagem == ""

    xlsx = tmp_path / "piloto_20_empresas.xlsx"
    assert xlsx.exists()
    wb = load_workbook(xlsx)
    assert wb.sheetnames == [
        "Resultados_20_Empresas",
        "Auditoria_Fontes",
        "Rascunhos_Aprovacao_Humana",
        "Estimativa_Custos_API",
    ]
    assert wb["Resultados_20_Empresas"].max_row == 21
    assert wb["Rascunhos_Aprovacao_Humana"].max_row == 10  # header + 9 leads

    with (tmp_path / "rascunhos_aprovacao_humana.csv").open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 9
    assert all(row["Status Envio"] == "AGUARDANDO_APROVACAO_HUMANA" for row in rows)

    resumo_json = json.loads((tmp_path / "resumo_piloto.json").read_text(encoding="utf-8"))
    assert resumo_json["chamadas_llm"] == 9


@pytest.mark.parametrize("termo", ["praf", "bacharelado", "99688", "011.383", "3.457"])
def test_higiene_privacidade_repositorio(termo: str) -> None:
    extensoes = {".md", ".py", ".csv", ".json", ".toml", ".txt", ".html"}
    for arq in ROOT.rglob("*"):
        if ".git" in arq.parts or ".pytest_cache" in arq.parts or ".ruff_cache" in arq.parts:
            continue
        if arq.is_file() and arq.suffix in extensoes and arq.name != "test_f2_motor.py":
            conteudo = arq.read_text(encoding="utf-8", errors="ignore").lower()
            assert termo not in conteudo, f"Termo proibido [{termo}] encontrado em {arq}"

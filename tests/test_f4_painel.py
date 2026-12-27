"""Testes de integridade e reconciliação de KPIs do painel e gráficos (F4)."""

from __future__ import annotations

from pathlib import Path

from PIL import Image

from src.gerar_painel import gerar_tudo

ROOT = Path(__file__).resolve().parent.parent


def test_gerar_painel_e_graficos(tmp_path: Path) -> None:
    html_out = tmp_path / "painel_piloto_frotas.html"
    charts_dir = tmp_path / "graficos"
    gerar_tudo(
        results_csv=ROOT / "outputs/resultados_20_empresas.csv",
        resumo_json=ROOT / "outputs/resumo_piloto.json",
        html_out=html_out,
        charts_dir=charts_dir,
    )

    assert html_out.exists()
    conteudo = html_out.read_text(encoding="utf-8")
    assert len(conteudo) > 5000
    assert "7,12" in conteudo
    assert "55,0%" in conteudo
    assert "0,045" in conteudo
    assert "AGUARDANDO_APROVACAO_HUMANA" in conteudo
    assert "OK_SOMENTE_PJ" in conteudo
    assert "Planalto Pesado" in conteudo
    assert "Cerrado Forte" in conteudo

    for nome_png in ("01_funil_qualificacao.png", "02_ranking_scores.png"):
        caminho = charts_dir / nome_png
        assert caminho.exists()
        with Image.open(caminho) as img:
            w, h = img.size
            assert w >= 1800 and h >= 900


def test_capa_portfolio_dimensoes_exatas() -> None:
    capa = ROOT / "outputs/capa_frota_lead_ops_1280x769.png"
    assert capa.exists()
    assert capa.stat().st_size > 20_000
    with Image.open(capa) as img:
        assert img.size == (1280, 769)
        assert img.mode == "RGB"

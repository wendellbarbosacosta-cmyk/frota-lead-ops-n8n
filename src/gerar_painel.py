"""Gerador do painel HTML executivo e gráficos 300 DPI da Fase 4 (FrotaLead Ops)."""

from __future__ import annotations

import csv
import html
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import plotly.graph_objects as go  # noqa: E402

DEFAULT_RESULTS_CSV = Path("outputs/resultados_20_empresas.csv")
DEFAULT_RESUMO_JSON = Path("outputs/resumo_piloto.json")
DEFAULT_HTML_OUT = Path("outputs/painel_piloto_frotas.html")
DEFAULT_CHARTS_DIR = Path("outputs/graficos")


def _fmt_br(valor: float, casas: int = 2) -> str:
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def _carregar_dados(
    results_csv: Path, resumo_json: Path
) -> tuple[list[dict[str, str]], dict[str, object]]:
    with results_csv.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    resumo = json.loads(resumo_json.read_text(encoding="utf-8"))
    return rows, resumo


def _gerar_png_funil(resumo: dict[str, object], out_path: Path) -> None:
    etapas = [
        "Entrada\ndo lote",
        "Pós-blocklist\n(API CNPJ)",
        "Empresas\nATIVAS",
        "Quentes\n(score > 7,0)",
    ]
    valores = [
        int(resumo["total_processadas"]),
        int(resumo["chamadas_api_cnpj"]),
        int(resumo["chamadas_api_cnpj"]) - int(resumo["bloqueadas_inativas"]),
        int(resumo["quentes_acima_7"]),
    ]
    cores = ["#334155", "#2563EB", "#0EA5E9", "#10B981"]

    fig, ax = plt.subplots(figsize=(9.6, 4.9), facecolor="#0B1120")
    ax.set_facecolor("#111827")
    barras = ax.bar(etapas, valores, color=cores, width=0.58, edgecolor="#1E293B", linewidth=1.2)

    for b, v in zip(barras, valores, strict=True):
        pct = (v / valores[0]) * 100.0 if valores[0] else 0.0
        ax.text(
            b.get_x() + b.get_width() / 2,
            v + 0.55,
            f"{v} ({pct:.0f}%)",
            ha="center",
            va="bottom",
            color="#F8FAFC",
            fontsize=11,
            fontweight="bold",
            parse_math=False,
        )

    ax.set_ylim(0, max(valores) * 1.24)
    ax.set_ylabel("Empresas (CNPJ)", color="#CBD5E1", fontsize=10)
    ax.set_title(
        "FrotaLead Ops — Funil de Qualificação e Travas de Segurança (Piloto 20 Empresas)",
        color="#F8FAFC",
        fontsize=12.5,
        fontweight="bold",
        pad=14,
        parse_math=False,
    )
    ax.tick_params(colors="#E2E8F0", labelsize=9.5)
    ax.grid(axis="y", color="#1F2937", linestyle="--", linewidth=0.7)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color("#334155")

    rodape = (
        f"Economia de LLM: {_fmt_br(float(resumo['economia_llm_percentual']), 1)}%  |  "
        f"Custo estimado de tokens: R$ {_fmt_br(float(resumo['custo_estimado_piloto_brl']), 3)}"
        "  |  0 disparos automáticos"
    )
    fig.text(0.5, 0.02, rodape, ha="center", color="#94A3B8", fontsize=8.8, parse_math=False)
    fig.tight_layout(rect=(0, 0.055, 1, 1))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor="#0B1120")
    plt.close(fig)


def _gerar_png_ranking(rows: list[dict[str, str]], out_path: Path) -> None:
    ativas = [r for r in rows if r["Situação"] == "ATIVA"]
    ativas.sort(key=lambda r: (float(r["Score Total"]), r["Razão Social"]))
    nomes = [
        (r["Nome Fantasia"] or r["Razão Social"])[:26] for r in ativas
    ]
    scores = [float(r["Score Total"]) for r in ativas]
    cores = [
        "#10B981" if s > 7.0 else ("#F59E0B" if s >= 5.0 else "#64748B")
        for s in scores
    ]

    fig, ax = plt.subplots(figsize=(10.2, 6.4), facecolor="#0B1120")
    ax.set_facecolor("#111827")
    barras = ax.barh(nomes, scores, color=cores, height=0.66, edgecolor="#1E293B", linewidth=0.8)
    ax.axvline(7.0, color="#38BDF8", linestyle="--", linewidth=1.6, label="Corte LLM (score > 7,0)")

    for b, s in zip(barras, scores, strict=True):
        ax.text(
            s + 0.14,
            b.get_y() + b.get_height() / 2,
            f"{s:.1f}".replace(".", ","),
            va="center",
            ha="left",
            color="#F8FAFC",
            fontsize=8.6,
            fontweight="bold",
            parse_math=False,
        )

    ax.set_xlim(0, 11.1)
    ax.set_xlabel("Score Determinístico (0 a 10)", color="#CBD5E1", fontsize=10)
    ax.set_title(
        "Ranking das 17 Empresas ATIVAS — Qualificação para Abordagem (Verde > 7,0)",
        color="#F8FAFC",
        fontsize=12.2,
        fontweight="bold",
        pad=14,
        parse_math=False,
    )
    ax.tick_params(colors="#E2E8F0", labelsize=8.6)
    ax.grid(axis="x", color="#1F2937", linestyle="--", linewidth=0.7)
    ax.set_axisbelow(True)
    ax.legend(
        loc="lower right",
        facecolor="#0F172A",
        edgecolor="#334155",
        labelcolor="#E2E8F0",
        fontsize=9,
    )
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color("#334155")

    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300, facecolor="#0B1120")
    plt.close(fig)


def _layout_plotly(titulo: str, altura: int = 340) -> dict[str, object]:
    return {
        "title": {"text": titulo, "font": {"color": "#F8FAFC", "size": 15}},
        "paper_bgcolor": "#111827",
        "plot_bgcolor": "#111827",
        "font": {"color": "#CBD5E1", "family": "Segoe UI, Inter, Arial, sans-serif"},
        "height": altura,
        "margin": {"l": 56, "r": 28, "t": 56, "b": 52},
    }


def gerar_painel_html(
    rows: list[dict[str, str]],
    resumo: dict[str, object],
    html_out: Path,
) -> None:
    total = int(resumo["total_processadas"])
    quentes = int(resumo["quentes_acima_7"])
    mornas = int(resumo["mornas_5_a_7"])
    baixas = int(resumo["baixa_aderencia"])
    inativas = int(resumo["bloqueadas_inativas"])
    blocklist = int(resumo["bloqueadas_blocklist"])
    economia = float(resumo["economia_llm_percentual"])
    custo = float(resumo["custo_estimado_piloto_brl"])
    score_medio = float(resumo["score_medio_ativas"])

    # Gráfico 1: Funil
    fig_funil = go.Figure(
        go.Bar(
            x=["Entrada", "Pós-Blocklist", "ATIVAS", "Quentes (> 7,0)"],
            y=[total, int(resumo["chamadas_api_cnpj"]), quentes + mornas + baixas, quentes],
            marker_color=["#475569", "#2563EB", "#0EA5E9", "#10B981"],
            text=[
                f"{total} (100%)",
                f"{resumo['chamadas_api_cnpj']} (95%)",
                f"{quentes + mornas + baixas} (85%)",
                f"{quentes} (45%)",
            ],
            textposition="outside",
            textfont={"color": "#F8FAFC", "size": 12},
        )
    )
    lay_funil = _layout_plotly("Funil de Qualificação e Travas", 340)
    lay_funil["yaxis"] = {"range": [0, 25], "gridcolor": "#1F2937"}
    fig_funil.update_layout(**lay_funil)

    # Gráfico 2: Distribuição
    fig_dist = go.Figure(
        go.Pie(
            labels=[
                "Quentes (> 7,0)",
                "Mornas (5,0–7,0)",
                "Baixa Aderência",
                "Inativas (Score 0)",
                "Blocklist (0 API)",
            ],
            values=[quentes, mornas, baixas, inativas, blocklist],
            hole=0.52,
            marker={"colors": ["#10B981", "#F59E0B", "#64748B", "#EF4444", "#8B5CF6"]},
            textinfo="value+percent",
            textposition="inside",
            insidetextorientation="horizontal",
            textfont={"color": "#F8FAFC", "size": 11.5},
        )
    )
    lay_dist = _layout_plotly("Classificação das 20 Empresas", 340)
    lay_dist["showlegend"] = True
    lay_dist["legend"] = {
        "orientation": "v",
        "x": 1.0,
        "y": 0.5,
        "yanchor": "middle",
        "font": {"color": "#E2E8F0", "size": 11.5},
    }
    lay_dist["margin"] = {"l": 16, "r": 140, "t": 56, "b": 18}
    fig_dist.update_layout(**lay_dist)

    # Gráfico 3: Ranking das 17 ATIVAS
    ativas = sorted(
        [r for r in rows if r["Situação"] == "ATIVA"],
        key=lambda r: (float(r["Score Total"]), r["Razão Social"]),
    )
    fig_rank = go.Figure(
        go.Bar(
            y=[(r["Nome Fantasia"] or r["Razão Social"])[:26] for r in ativas],
            x=[float(r["Score Total"]) for r in ativas],
            orientation="h",
            marker_color=[
                "#10B981" if float(r["Score Total"]) > 7.0 else (
                    "#F59E0B" if float(r["Score Total"]) >= 5.0 else "#64748B"
                )
                for r in ativas
            ],
            text=[f"{float(r['Score Total']):.1f}".replace(".", ",") for r in ativas],
            textposition="outside",
            textfont={"color": "#F8FAFC", "size": 11},
        )
    )
    fig_rank.add_vline(
        x=7.0,
        line_dash="dash",
        line_color="#38BDF8",
        line_width=2,
        annotation_text="Corte LLM > 7,0",
        annotation_position="top",
        annotation_font_color="#38BDF8",
    )
    lay_rank = _layout_plotly("Ranking de Score (0–10) — Empresas ATIVAS", 470)
    lay_rank["xaxis"] = {"range": [0, 11.2], "gridcolor": "#1F2937"}
    lay_rank["margin"] = {"l": 180, "r": 32, "t": 60, "b": 40}
    fig_rank.update_layout(**lay_rank)

    # Gráfico 4: Composição média Quentes vs Mornas
    criterios = [
        "CNAE (0-3)",
        "Porte/Cap (0-2)",
        "Maturidade (0-1)",
        "Sinais (0-3)",
        "Digital (0-1)",
    ]
    rotulos = ["CNAE", "Porte/Capital", "Maturidade", "Sinais Frota", "Digital"]
    q_rows = [r for r in rows if r["Elegível LLM"] == "SIM"]
    m_rows = [r for r in rows if r["Status Processamento"] == "PRIORIDADE_MEDIA"]
    q_medias = [round(sum(float(r[c]) for r in q_rows) / len(q_rows), 2) for c in criterios]
    m_medias = [round(sum(float(r[c]) for r in m_rows) / len(m_rows), 2) for c in criterios]

    fig_comp = go.Figure(
        data=[
            go.Bar(
                name="Quentes (> 7,0)",
                x=rotulos,
                y=q_medias,
                marker_color="#10B981",
                text=[f"{v:.2f}".replace(".", ",") for v in q_medias],
                textposition="outside",
            ),
            go.Bar(
                name="Mornas (5,0–7,0)",
                x=rotulos,
                y=m_medias,
                marker_color="#F59E0B",
                text=[f"{v:.2f}".replace(".", ",") for v in m_medias],
                textposition="outside",
            ),
        ]
    )
    lay_comp = _layout_plotly("Pontuação Média por Critério (Quentes vs Mornas)", 470)
    lay_comp["barmode"] = "group"
    lay_comp["yaxis"] = {"range": [0, 3.6], "gridcolor": "#1F2937"}
    lay_comp["legend"] = {"orientation": "h", "y": 1.02, "x": 0.5, "xanchor": "center"}
    lay_comp["margin"] = {"l": 48, "r": 24, "t": 78, "b": 48}
    fig_comp.update_layout(**lay_comp)

    # Tabela dos 9 leads quentes
    linhas_html: list[str] = []
    for idx, r in enumerate(q_rows, start=1):
        score_fmt = f"{float(r['Score Total']):.1f}".replace(".", ",")
        linhas_html.append(
            "<tr>"
            f"<td>{idx}</td>"
            f"<td><strong>{html.escape(r['Nome Fantasia'] or r['Razão Social'])}</strong><br>"
            f"<span class='sub'>{html.escape(r['CNPJ'])}</span></td>"
            f"<td>{html.escape(r['Município'])}/{html.escape(r['UF'])}</td>"
            f"<td>{html.escape(r['Porte'])}</td>"
            f"<td>{html.escape(r['CNAE Principal'])}</td>"
            f"<td><span class='badge score'>{score_fmt}</span></td>"
            f"<td><span class='badge wait'>{html.escape(r['Status Envio'])}</span></td>"
            f"<td><span class='badge lgpd'>{html.escape(r['Alerta LGPD'])}</span></td>"
            "</tr>"
        )

    plotly_cfg = {"responsive": True, "displayModeBar": False}
    div_funil = fig_funil.to_html(full_html=False, include_plotlyjs="cdn", config=plotly_cfg)
    div_dist = fig_dist.to_html(full_html=False, include_plotlyjs=False, config=plotly_cfg)
    div_rank = fig_rank.to_html(full_html=False, include_plotlyjs=False, config=plotly_cfg)
    div_comp = fig_comp.to_html(full_html=False, include_plotlyjs=False, config=plotly_cfg)

    documento = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>FrotaLead Ops — Painel Executivo do Piloto (20 Empresas)</title>
<style>
  :root {{
    --bg: #0B1120; --card: #111827; --border: #1F2937;
    --text: #F8FAFC; --muted: #94A3B8; --accent: #38BDF8; --green: #10B981;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; padding: 28px; background: var(--bg); color: var(--text);
    font-family: "Segoe UI", Inter, system-ui, Arial, sans-serif;
  }}
  .container {{ max-width: 1360px; margin: 0 auto; }}
  header {{
    display: flex; justify-content: space-between; align-items: flex-end;
    border-bottom: 1px solid var(--border); padding-bottom: 18px; margin-bottom: 24px;
    gap: 16px; flex-wrap: wrap;
  }}
  h1 {{ margin: 0 0 6px; font-size: 26px; letter-spacing: -0.3px; }}
  .subtitle {{ margin: 0; color: var(--muted); font-size: 14px; }}
  .pill {{
    background: rgba(16, 185, 129, 0.14); color: #34D399; border: 1px solid #059669;
    padding: 7px 14px; border-radius: 999px; font-size: 12px; font-weight: 600;
  }}
  .kpis {{
    display: grid; grid-template-columns: repeat(6, minmax(0, 1fr));
    gap: 14px; margin-bottom: 22px;
  }}
  .kpi {{
    background: var(--card); border: 1px solid var(--border); border-radius: 12px;
    padding: 16px;
  }}
  .kpi-label {{ color: var(--muted); font-size: 12px; margin-bottom: 8px; }}
  .kpi-value {{ font-size: 26px; font-weight: 700; color: var(--text); }}
  .kpi-sub {{ color: #64748B; font-size: 11px; margin-top: 6px; }}
  .grid-2 {{
    display: grid; grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 18px; margin-bottom: 20px;
  }}
  .card {{
    background: var(--card); border: 1px solid var(--border); border-radius: 12px;
    padding: 14px; overflow: hidden;
  }}
  h2 {{ font-size: 17px; margin: 4px 0 12px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{
    padding: 10px 10px; border-bottom: 1px solid var(--border); text-align: left;
  }}
  th {{ color: var(--muted); font-weight: 600; font-size: 11.5px; text-transform: uppercase; }}
  .sub {{ color: #64748B; font-size: 11px; }}
  .badge {{
    display: inline-block; padding: 3px 9px; border-radius: 999px;
    font-size: 11px; font-weight: 600; white-space: nowrap;
  }}
  .badge.score {{ background: rgba(16,185,129,0.16); color: #34D399; }}
  .badge.wait {{ background: rgba(245,158,11,0.16); color: #FBBF24; }}
  .badge.lgpd {{ background: rgba(56,189,248,0.16); color: #7DD3FC; }}
  footer {{
    margin-top: 22px; color: var(--muted); font-size: 12px; text-align: center;
    padding-top: 14px; border-top: 1px solid var(--border);
  }}
</style>
</head>
<body>
<div class="container">
  <header>
    <div>
      <h1>FrotaLead Ops — Painel Executivo do Piloto (20 Empresas)</h1>
      <p class="subtitle">
        Automação de prospecção B2B em n8n &amp; Make · Scoring determinístico 0–10 ·
        Dados sintéticos de demonstração
      </p>
    </div>
    <span class="pill">✓ 0 disparos automáticos · LGPD ativo</span>
  </header>

  <section class="kpis">
    <div class="kpi">
      <div class="kpi-label">Empresas Processadas</div>
      <div class="kpi-value">{total}</div>
      <div class="kpi-sub">CNPJs válidos (Módulo 11)</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Leads Quentes (&gt; 7,0)</div>
      <div class="kpi-value" style="color:#34D399">{quentes}</div>
      <div class="kpi-sub">45% do lote elegíveis ao LLM</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Economia de LLM</div>
      <div class="kpi-value" style="color:#38BDF8">{_fmt_br(economia, 1)}%</div>
      <div class="kpi-sub">9 chamadas em vez de 20</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Score Médio (Ativas)</div>
      <div class="kpi-value">{_fmt_br(score_medio, 2)}</div>
      <div class="kpi-sub">17 empresas ATIVAS</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Custo Estimado (Piloto)</div>
      <div class="kpi-value">R$ {_fmt_br(custo, 3)}</div>
      <div class="kpi-sub">Tokens LLM + APIs gratuitas</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">PII Bloqueada / Travas</div>
      <div class="kpi-value">0 / {inativas + blocklist}</div>
      <div class="kpi-sub">2 inativas + 1 blocklist</div>
    </div>
  </section>

  <section class="grid-2">
    <div class="card">{div_funil}</div>
    <div class="card">{div_dist}</div>
  </section>

  <section class="grid-2">
    <div class="card">{div_rank}</div>
    <div class="card">{div_comp}</div>
  </section>

  <section class="card">
    <h2>Fila de Revisão Humana — 9 Leads Quentes (Score &gt; 7,0)</h2>
    <table>
      <thead>
        <tr>
          <th>#</th>
          <th>Empresa / CNPJ</th>
          <th>Localidade</th>
          <th>Porte</th>
          <th>CNAE</th>
          <th>Score</th>
          <th>Status de Envio</th>
          <th>LGPD</th>
        </tr>
      </thead>
      <tbody>
        {"".join(linhas_html)}
      </tbody>
    </table>
  </section>

  <footer>
    FrotaLead Ops · Portfólio técnico de Wendell Barbosa Costa
    (Tecnólogo em Ciência de Dados e Inteligência Artificial — Instituto Infnet) ·
    Saída travada em AGUARDANDO_APROVACAO_HUMANA.
  </footer>
</div>
</body>
</html>
"""
    html_out.parent.mkdir(parents=True, exist_ok=True)
    html_out.write_text(documento, encoding="utf-8")


def gerar_tudo(
    results_csv: Path = DEFAULT_RESULTS_CSV,
    resumo_json: Path = DEFAULT_RESUMO_JSON,
    html_out: Path = DEFAULT_HTML_OUT,
    charts_dir: Path = DEFAULT_CHARTS_DIR,
) -> None:
    rows, resumo = _carregar_dados(results_csv, resumo_json)
    gerar_painel_html(rows, resumo, html_out)
    _gerar_png_funil(resumo, charts_dir / "01_funil_qualificacao.png")
    _gerar_png_ranking(rows, charts_dir / "02_ranking_scores.png")


def main() -> None:
    gerar_tudo()
    print(f"Painel e gráficos gerados em {DEFAULT_HTML_OUT} e {DEFAULT_CHARTS_DIR}/")


if __name__ == "__main__":
    main()

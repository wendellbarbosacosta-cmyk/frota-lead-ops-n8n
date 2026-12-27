"""Pipeline CLI ponta a ponta do FrotaLead Ops (piloto 20 empresas + planilha 4 abas)."""

from __future__ import annotations

import argparse
import csv
import json
from datetime import date
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from src.cnpj_client import DEFAULT_SNAPSHOT, CNPJClient
from src.cnpj_utils import formatar_cnpj, limpar_cnpj, validar_cnpj
from src.draft_generator import gerar_rascunho_seguro
from src.lgpd_guard import sanitizar_texto_lgpd
from src.models import (
    DetalhamentoScore,
    EmpresaInput,
    ResultadoQualificacao,
    ResumoPiloto,
    SinalFrotaVerificavel,
)
from src.scoring import calcular_qualificacao

DEFAULT_INPUT = Path("data/input/empresas_piloto_20.csv")
DEFAULT_BLOCKLIST = Path("data/input/blocklist_cnpjs.csv")
DEFAULT_OUTPUT_DIR = Path("outputs")


def carregar_blocklist(path: Path) -> set[str]:
    if not path.exists():
        return set()
    bloqueados: set[str] = set()
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            cnpj = limpar_cnpj(row.get("cnpj", ""))
            if cnpj:
                bloqueados.add(cnpj)
    return bloqueados


def carregar_empresas(path: Path, blocklist: set[str]) -> tuple[list[EmpresaInput], int]:
    empresas: list[EmpresaInput] = []
    vistos: set[str] = set()
    duplicadas = 0
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            cnpj = limpar_cnpj(row.get("cnpj", ""))
            if cnpj in vistos:
                duplicadas += 1
                continue
            vistos.add(cnpj)
            sinais_raw = (row.get("sinais_json") or "[]").strip()
            sinais = [
                SinalFrotaVerificavel.model_validate(item) for item in json.loads(sinais_raw)
            ]
            empresas.append(
                EmpresaInput(
                    cnpj=cnpj,
                    nome_informado=(row.get("nome_informado") or "").strip(),
                    em_blocklist=(cnpj in blocklist),
                    sinais_manuais=sinais,
                )
            )
    return empresas, duplicadas


def _score_zero() -> DetalhamentoScore:
    return DetalhamentoScore(
        cnae_aderencia=0.0,
        porte_financeiro=0.0,
        situacao_maturidade=0.0,
        sinais_frota_verificaveis=0.0,
        presenca_digital=0.0,
    )


def _aplicar_estilo_cabecalho(ws: object, num_colunas: int) -> None:
    fill = PatternFill(start_color="0F2942", end_color="0F2942", fill_type="solid")
    font = Font(color="FFFFFF", bold=True, size=10)
    for col in range(1, num_colunas + 1):
        cell = ws.cell(row=1, column=col)  # type: ignore[attr-defined]
        cell.fill = fill
        cell.font = font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[1].height = 24  # type: ignore[attr-defined]
    ws.freeze_panes = "A2"  # type: ignore[attr-defined]
    ws.auto_filter.ref = f"A1:{get_column_letter(num_colunas)}1"  # type: ignore[attr-defined]


def _ajustar_larguras(ws: object, max_largura: int = 48) -> None:
    for col_idx, col_cells in enumerate(ws.columns, start=1):  # type: ignore[attr-defined]
        tamanho = max((len(str(c.value or "")) for c in col_cells), default=12)
        ws.column_dimensions[get_column_letter(col_idx)].width = min(  # type: ignore[attr-defined]
            max(tamanho + 2, 12), max_largura
        )


def _escrever_csv(path: Path, cabecalhos: list[str], linhas: list[list[object]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(cabecalhos)
        writer.writerows(linhas)


def exportar_saidas(
    resultados: list[ResultadoQualificacao],
    resumo: ResumoPiloto,
    output_dir: Path,
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)

    cab_res = [
        "CNPJ",
        "Razão Social",
        "Nome Fantasia",
        "UF",
        "Município",
        "Situação",
        "Porte",
        "Capital Social (R$)",
        "CNAE Principal",
        "Score Total",
        "CNAE (0-3)",
        "Porte/Cap (0-2)",
        "Maturidade (0-1)",
        "Sinais (0-3)",
        "Digital (0-1)",
        "Status Processamento",
        "Elegível LLM",
        "Status Envio",
        "Alerta LGPD",
        "Fonte API",
        "Justificativa Auditável",
    ]
    linhas_res = [
        [
            r.cnpj_formatado,
            r.razao_social,
            r.nome_fantasia,
            r.uf,
            r.municipio,
            r.situacao_cadastral,
            r.porte,
            r.capital_social,
            r.cnae_principal,
            r.score_total,
            r.detalhamento_score.cnae_aderencia,
            r.detalhamento_score.porte_financeiro,
            r.detalhamento_score.situacao_maturidade,
            r.detalhamento_score.sinais_frota_verificaveis,
            r.detalhamento_score.presenca_digital,
            r.status_processamento,
            "SIM" if r.elegivel_llm else "NAO",
            r.status_envio,
            r.alerta_lgpd,
            r.fonte_api,
            r.justificativa_auditavel,
        ]
        for r in resultados
    ]

    cab_fontes = ["CNPJ", "Razão Social", "Ordem", "URL Verificável", "Fonte API"]
    linhas_fontes: list[list[object]] = []
    for r in resultados:
        if not r.fontes_urls:
            linhas_fontes.append([r.cnpj_formatado, r.razao_social, 0, "SEM_FONTE", r.fonte_api])
        else:
            for idx, url in enumerate(r.fontes_urls, start=1):
                linhas_fontes.append([r.cnpj_formatado, r.razao_social, idx, url, r.fonte_api])

    cab_rasc = [
        "CNPJ",
        "Razão Social",
        "Score Total",
        "Assunto",
        "Rascunho de Abordagem",
        "Status Envio",
        "Aprovado Por (Humano)",
        "Alerta LGPD",
        "Fontes Verificadas",
    ]
    linhas_rasc = [
        [
            r.cnpj_formatado,
            r.razao_social,
            r.score_total,
            r.assunto_rascunho,
            r.rascunho_abordagem,
            r.status_envio,
            "",
            r.alerta_lgpd,
            " | ".join(r.fontes_urls),
        ]
        for r in resultados
        if r.elegivel_llm
    ]

    cab_custos = ["Componente", "Piloto (20)", "Escala Média (500/mês)", "Escala Alta (2.000/mês)"]
    linhas_custos: list[list[object]] = [
        [
            "API pública CNPJ (BrasilAPI + fallback)",
            "R$ 0,00",
            "R$ 0,00 (cache 90d)",
            "R$ 0,00 - R$ 99,00",
        ],
        [
            "Busca pública sinais (opcional)",
            "R$ 0,00 (curada)",
            "R$ 0,00 - R$ 15,00",
            "R$ 30,00 - R$ 60,00",
        ],
        [
            f"Tokens LLM (score > 7,0: {resumo.chamadas_llm} leads no piloto)",
            f"R$ {resumo.custo_estimado_piloto_brl:.2f}".replace(".", ","),
            "R$ 0,50 - R$ 1,50",
            "R$ 2,00 - R$ 6,00",
        ],
        [
            "Orquestrador n8n self-hosted (VPS)",
            "R$ 0,00 (local)",
            "R$ 30,00 - R$ 60,00",
            "R$ 50,00 - R$ 90,00",
        ],
        ["Planilha (Google Sheets / Excel)", "R$ 0,00", "R$ 0,00", "R$ 0,00"],
    ]

    _escrever_csv(output_dir / "resultados_20_empresas.csv", cab_res, linhas_res)
    _escrever_csv(output_dir / "auditoria_fontes.csv", cab_fontes, linhas_fontes)
    _escrever_csv(output_dir / "rascunhos_aprovacao_humana.csv", cab_rasc, linhas_rasc)
    (output_dir / "resumo_piloto.json").write_text(
        resumo.model_dump_json(indent=2), encoding="utf-8"
    )

    wb = Workbook()
    abas = [
        ("Resultados_20_Empresas", cab_res, linhas_res),
        ("Auditoria_Fontes", cab_fontes, linhas_fontes),
        ("Rascunhos_Aprovacao_Humana", cab_rasc, linhas_rasc),
        ("Estimativa_Custos_API", cab_custos, linhas_custos),
    ]
    for i, (titulo, cab, linhas) in enumerate(abas):
        ws = wb.active if i == 0 else wb.create_sheet(title=titulo)
        ws.title = titulo
        ws.append(cab)
        for row in linhas:
            ws.append(row)
        _aplicar_estilo_cabecalho(ws, len(cab))
        _ajustar_larguras(ws)

    xlsx_path = output_dir / "piloto_20_empresas.xlsx"
    wb.save(xlsx_path)
    return xlsx_path


def executar_pipeline(
    input_path: Path = DEFAULT_INPUT,
    blocklist_path: Path = DEFAULT_BLOCKLIST,
    snapshot_path: Path = DEFAULT_SNAPSHOT,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    modo: str = "demo",
    data_referencia: date = date(2026, 12, 27),
) -> tuple[list[ResultadoQualificacao], ResumoPiloto]:
    blocklist = carregar_blocklist(blocklist_path)
    empresas, duplicadas = carregar_empresas(input_path, blocklist)
    client = CNPJClient(modo=modo, snapshot_path=snapshot_path)

    resultados: list[ResultadoQualificacao] = []
    chamadas_api = 0
    chamadas_llm = 0

    for emp in empresas:
        if emp.em_blocklist:
            resultados.append(
                ResultadoQualificacao(
                    cnpj=emp.cnpj,
                    cnpj_formatado=formatar_cnpj(emp.cnpj),
                    razao_social=emp.nome_informado,
                    status_processamento="BLOQUEADO_BLOCKLIST",
                    score_total=0.0,
                    detalhamento_score=_score_zero(),
                    elegivel_llm=False,
                    justificativa_auditavel="Empresa em blocklist/opt-out (0 API / 0 LLM).",
                    status_envio="NAO_APLICAVEL",
                )
            )
            continue

        if not validar_cnpj(emp.cnpj):
            resultados.append(
                ResultadoQualificacao(
                    cnpj=emp.cnpj,
                    cnpj_formatado=formatar_cnpj(emp.cnpj),
                    razao_social=emp.nome_informado,
                    status_processamento="REVISAO_MANUAL_API",
                    score_total=0.0,
                    detalhamento_score=_score_zero(),
                    elegivel_llm=False,
                    justificativa_auditavel="CNPJ inválido (dígito verificador Módulo 11).",
                    status_envio="NAO_APLICAVEL",
                )
            )
            continue

        chamadas_api += 1
        dados = client.consultar(emp.cnpj)
        if dados is None:
            resultados.append(
                ResultadoQualificacao(
                    cnpj=emp.cnpj,
                    cnpj_formatado=formatar_cnpj(emp.cnpj),
                    razao_social=emp.nome_informado,
                    status_processamento="REVISAO_MANUAL_API",
                    score_total=0.0,
                    detalhamento_score=_score_zero(),
                    elegivel_llm=False,
                    justificativa_auditavel="Falha nas APIs públicas (sem alucinação).",
                    status_envio="NAO_APLICAVEL",
                )
            )
            continue

        res = calcular_qualificacao(dados, emp.sinais_manuais, data_referencia=data_referencia)
        if res.elegivel_llm:
            chamadas_llm += 1
            res = gerar_rascunho_seguro(res, emp.sinais_manuais, modo=modo)
        else:
            just_limpa, st_lgpd, al_lgpd = sanitizar_texto_lgpd(res.justificativa_auditavel)
            res = res.model_copy(
                update={
                    "justificativa_auditavel": just_limpa,
                    "alerta_lgpd": st_lgpd,
                    "alertas_pii": al_lgpd,
                }
            )
        resultados.append(res)

    resultados.sort(key=lambda r: (-r.score_total, r.razao_social))

    ativas_scores = [r.score_total for r in resultados if r.situacao_cadastral == "ATIVA"]
    economia_pct = (
        round((1.0 - (chamadas_llm / len(resultados))) * 100.0, 1) if resultados else 0.0
    )
    resumo = ResumoPiloto(
        modo_execucao=modo,
        data_referencia=data_referencia.isoformat(),
        total_empresas_entrada=len(empresas) + duplicadas,
        total_processadas=len(resultados),
        duplicadas_removidas=duplicadas,
        quentes_acima_7=sum(1 for r in resultados if r.elegivel_llm),
        mornas_5_a_7=sum(1 for r in resultados if r.status_processamento == "PRIORIDADE_MEDIA"),
        baixa_aderencia=sum(1 for r in resultados if r.status_processamento == "BAIXA_ADERENCIA"),
        bloqueadas_inativas=sum(
            1 for r in resultados if r.status_processamento == "BLOQUEADO_INATIVA"
        ),
        bloqueadas_blocklist=sum(
            1 for r in resultados if r.status_processamento == "BLOQUEADO_BLOCKLIST"
        ),
        revisao_manual_api=sum(
            1 for r in resultados if r.status_processamento == "REVISAO_MANUAL_API"
        ),
        chamadas_api_cnpj=chamadas_api,
        chamadas_llm=chamadas_llm,
        economia_llm_percentual=economia_pct,
        registros_pii_bloqueada=sum(1 for r in resultados if r.alerta_lgpd == "PII_BLOQUEADA"),
        custo_estimado_piloto_brl=round(chamadas_llm * 0.005, 4),
        score_medio_ativas=round(sum(ativas_scores) / len(ativas_scores), 2)
        if ativas_scores
        else 0.0,
    )

    exportar_saidas(resultados, resumo, output_dir)
    return resultados, resumo


def main() -> None:
    parser = argparse.ArgumentParser(description="Executa o piloto FrotaLead Ops (20 empresas).")
    parser.add_argument("--modo", choices=("demo", "live"), default="demo")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--blocklist", type=Path, default=DEFAULT_BLOCKLIST)
    parser.add_argument("--snapshot", type=Path, default=DEFAULT_SNAPSHOT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args()

    _, resumo = executar_pipeline(
        input_path=args.input,
        blocklist_path=args.blocklist,
        snapshot_path=args.snapshot,
        output_dir=args.output_dir,
        modo=args.modo,
    )
    print(resumo.model_dump_json(indent=2))


if __name__ == "__main__":
    main()

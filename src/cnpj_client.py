"""Cliente de enriquecimento público de CNPJ com fallback (BrasilAPI → ReceitaWS)."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from src.cnpj_utils import limpar_cnpj
from src.models import DadosPublicosCNPJ

DEFAULT_SNAPSHOT = Path("data/demo/snapshot_api_20_empresas.json")
DEFAULT_CACHE_DIR = Path("data/cache")


def _http_get_json(url: str, timeout: float = 10.0) -> dict[str, Any]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "FrotaLeadOps/0.2 (+https://github.com/wendellbarbosacosta-cmyk)",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _parse_data_br_ou_iso(valor: str) -> date:
    if not valor:
        return date(2000, 1, 1)
    if "-" in valor:
        return date.fromisoformat(valor[:10])
    dia, mes, ano = valor.split("/")
    return date(int(ano), int(mes), int(dia))


def _mapear_brasilapi(cnpj: str, raw: dict[str, Any]) -> DadosPublicosCNPJ:
    secundarios = [str(item.get("codigo", "")) for item in raw.get("cnaes_secundarios", [])]
    return DadosPublicosCNPJ(
        cnpj=cnpj,
        razao_social=str(raw.get("razao_social", "")).strip(),
        nome_fantasia=str(raw.get("nome_fantasia", "") or "").strip(),
        situacao_cadastral=str(raw.get("descricao_situacao_cadastral", "")).upper().strip(),
        data_inicio_atividade=_parse_data_br_ou_iso(str(raw.get("data_inicio_atividade", ""))),
        porte=str(raw.get("porte", "") or "").upper().strip(),
        capital_social=float(raw.get("capital_social") or 0.0),
        cnae_principal_codigo=str(raw.get("cnae_fiscal", "")).strip(),
        cnae_principal_descricao=str(raw.get("cnae_fiscal_descricao", "")).strip(),
        cnaes_secundarios=[s for s in secundarios if s],
        uf=str(raw.get("uf", "")).upper().strip(),
        municipio=str(raw.get("municipio", "")).upper().strip(),
        fonte_api="BrasilAPI",
        fonte_url=f"https://brasilapi.com.br/api/cnpj/v1/{cnpj}",
        coletado_em_utc=datetime.now(UTC).isoformat(),
    )


def _mapear_receitaws(cnpj: str, raw: dict[str, Any]) -> DadosPublicosCNPJ:
    pri = (raw.get("atividade_principal") or [{}])[0]
    secs = [str(item.get("code", "")) for item in raw.get("atividades_secundarias", [])]
    cap_str = str(raw.get("capital_social") or "0").replace(".", "").replace(",", ".")
    try:
        capital = float(cap_str)
    except ValueError:
        capital = 0.0
    return DadosPublicosCNPJ(
        cnpj=cnpj,
        razao_social=str(raw.get("nome", "")).strip(),
        nome_fantasia=str(raw.get("fantasia", "") or "").strip(),
        situacao_cadastral=str(raw.get("situacao", "")).upper().strip(),
        data_inicio_atividade=_parse_data_br_ou_iso(str(raw.get("abertura", ""))),
        porte=str(raw.get("porte", "") or "").upper().strip(),
        capital_social=capital,
        cnae_principal_codigo=str(pri.get("code", "")).replace(".", "").replace("-", ""),
        cnae_principal_descricao=str(pri.get("text", "")).strip(),
        cnaes_secundarios=[s.replace(".", "").replace("-", "") for s in secs if s],
        uf=str(raw.get("uf", "")).upper().strip(),
        municipio=str(raw.get("municipio", "")).upper().strip(),
        fonte_api="ReceitaWS",
        fonte_url=f"https://receitaws.com.br/v1/cnpj/{cnpj}",
        coletado_em_utc=datetime.now(UTC).isoformat(),
    )


class CNPJClient:
    """Consulta CNPJ em modo demo (snapshot local) ou live (APIs públicas com fallback)."""

    def __init__(
        self,
        modo: str = "demo",
        snapshot_path: Path = DEFAULT_SNAPSHOT,
        cache_dir: Path = DEFAULT_CACHE_DIR,
        http_getter: Any = None,
        max_retries: int = 2,
        backoff_segundos: float = 0.5,
    ) -> None:
        self.modo = modo
        self.snapshot_path = snapshot_path
        self.cache_dir = cache_dir
        self._http_get = http_getter or _http_get_json
        self.max_retries = max_retries
        self.backoff_segundos = backoff_segundos
        self._snapshot: dict[str, dict[str, Any]] = {}
        if modo == "demo" and snapshot_path.exists():
            self._snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))

    def _ler_cache(self, cnpj: str) -> DadosPublicosCNPJ | None:
        arq = self.cache_dir / f"{cnpj}.json"
        if arq.exists():
            return DadosPublicosCNPJ.model_validate_json(arq.read_text(encoding="utf-8"))
        return None

    def _salvar_cache(self, dados: DadosPublicosCNPJ) -> None:
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        (self.cache_dir / f"{dados.cnpj}.json").write_text(
            dados.model_dump_json(indent=2), encoding="utf-8"
        )

    def _consultar_provedor(self, url: str) -> dict[str, Any] | None:
        for tentativa in range(self.max_retries):
            try:
                return self._http_get(url)
            except (urllib.error.URLError, TimeoutError, ValueError, OSError):
                if tentativa < self.max_retries - 1 and self.backoff_segundos > 0:
                    time.sleep(self.backoff_segundos * (tentativa + 1))
        return None

    def consultar(self, cnpj: str) -> DadosPublicosCNPJ | None:
        cnpj_limpo = limpar_cnpj(cnpj)
        if self.modo == "demo":
            item = self._snapshot.get(cnpj_limpo)
            return DadosPublicosCNPJ.model_validate(item) if item else None

        em_cache = self._ler_cache(cnpj_limpo)
        if em_cache:
            return em_cache

        raw_br = self._consultar_provedor(f"https://brasilapi.com.br/api/cnpj/v1/{cnpj_limpo}")
        if raw_br and raw_br.get("razao_social"):
            dados = _mapear_brasilapi(cnpj_limpo, raw_br)
            self._salvar_cache(dados)
            return dados

        raw_rw = self._consultar_provedor(f"https://receitaws.com.br/v1/cnpj/{cnpj_limpo}")
        if raw_rw and raw_rw.get("status", "OK") != "ERROR" and raw_rw.get("nome"):
            dados = _mapear_receitaws(cnpj_limpo, raw_rw)
            self._salvar_cache(dados)
            return dados

        return None

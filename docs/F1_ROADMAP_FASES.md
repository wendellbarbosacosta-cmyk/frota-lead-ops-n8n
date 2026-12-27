# F1 — Roadmap de Fases e Portões de Verificação (`FrotaLead Ops`)

> Organização hierárquica por fases (`F1`–`F5`) e subfases, garantindo evolução auditável, testes automatizados e zero regressões antes de cada merge em `main`.

## 1. Grafo de dependências entre fases

```mermaid
flowchart LR
    F1["F1: Arquitetura, Scoring, Custos & LGPD"] --> F2["F2: Motor Python + 20 Empresas + Planilha 4 Abas"]
    F2 --> F3["F3: Workflows n8n & Make + Testes de Segurança"]
    F2 --> F4["F4: Melhorias Consultivas V2 + Painel HTML"]
    F3 --> F4
    F3 --> F5["F5: Handover, Capa 1280x769, CI & Auditor"]
    F4 --> F5
```

---

## 2. Escopo e portões de verificação por fase

### `F1` — Arquitetura e Governança ✅
- `F1.1` Criação do repositório `frota-lead-ops-n8n`, `.gitignore` e `README.md`.
- `F1.2` Grafo de arquitetura (5 camadas), diagrama de sequência e contratos JSON (`docs/F1_ARQUITETURA_GRAFO.md`).
- `F1.3` Matriz determinística `0–10` e projeção de custos (`docs/F1_MATRIZ_SCORING_CUSTOS.md`).
- `F1.4` Governança LGPD, 3 travas anti-envio, entrega *zero lock-in* e respostas consultivas (`docs/F1_GOVERNANCA_LGPD_SEGURANCA.md`).
- **Portão de saída:** 0 links relativos quebrados, 0 vazamentos de privacidade/termos proibidos, Mermaid válido, PR #1 revisado e mergeado em `main`.

### `F2` — Motor Determinístico e Piloto Real de 20 Empresas ✅
- `F2.1` Estrutura Python (`pyproject.toml`, `requirements.txt`, `src/models.py` Pydantic v2, `src/scoring.py`, `src/lgpd_guard.py`).
- `F2.2` Cliente HTTP com fallback (`BrasilAPI` → `ReceitaWS`) e cache local para consultar **20 CNPJs públicos de demonstração** (empresas de transporte, construção, agro/logística e casos de controle inativos/baixa aderência para provar que o filtro funciona).
- `F2.3` Gerador da planilha final (`outputs/piloto_20_empresas.xlsx` + CSVs `utf-8-sig`) com 4 abas:
  1. `Resultados_20_Empresas`
  2. `Auditoria_Fontes`
  3. `Rascunhos_Aprovacao_Humana`
  4. `Estimativa_Custos_API`
- **Portão de saída:** `ruff check` limpo + suíte `pytest` cobrindo validação de DV, blocklist, trava de inativa (`score = 0`), teto `10,0`, regra *"sem fonte = 0"*, gate `score > 7,0` e bloqueio LGPD.

### `F3` — Workflows Exportáveis (`n8n` + `Make`) e Testes de Segurança ✅
- `F3.1` Workflow executável `workflows/n8n/prospeccao_b2b_frotas_n8n.json` (rate limit, retry, fallback, gate `> 7,0`, saída segura em planilha, zero chaves).
- `F3.2` Blueprint equivalente `workflows/make/prospeccao_b2b_frotas_make_blueprint.json` + mapa de configuração.
- `F3.3` Prompts estruturados (`prompts/rascunho_abordagem_b2b.md`) e `.env.example`.
- `F3.4` Testes automatizados de segurança (`tests/test_workflow_security.py`) que validam JSONs e **falham o CI** se houver nó de envio automático ou credencial embutida.
- **Portão de saída:** JSON válido, `pytest` 100% verde, zero nós proibidos e zero segredos.

### `F4` — Melhorias Consultivas (V2) e Painel Executivo do Piloto ✅
- `F4.1` Documento `docs/RECOMENDACOES_MELHORIAS_V2.md` em formato consultivo (blocklist, cache 90 dias, sinais públicos RNTRC/PNCP/vagas D-E, fila de aprovação em 1 clique com log e métricas de custo por lead qualificado).
- `F4.2` Painel executivo HTML estático (`outputs/painel_piloto_frotas.html`) com KPIs e gráficos do lote de 20 empresas.
- **Portão de saída:** **inspeção visual real** via navegador/screenshot (`proof-first`) corrigindo qualquer sobreposição ou corte antes do merge.

### `F5` — Handover (15 min), Capa `1280×769`, CI e Auditor Independente ✅
- `F5.1` Guia prático de operação/importação e checklist de exclusão segura (`docs/GUIA_HANDOVER_OPERACAO.md`).
- `F5.2` Capa de portfólio em `1280×769` RGB inspecionada visualmente (`outputs/capa_frota_lead_ops_1280x769.png`).
- `F5.3` Workflow `.github/workflows/ci.yml` (`ruff` + `pytest` + auditoria do workflow `n8n`).
- `F5.4` Revisão final por **auditor independente** (links, consistência de KPIs, privacidade, ausência de *slop* e zero menções indevidas).
- **Portão de saída:** GitHub Actions verde em `main`, auditoria aprovada e pronto para publicação no LinkedIn/Softdex/Workana/99Freelas.

---

## 3. Painel de acompanhamento

| Fase | Entregável Principal | Status |
| :--- | :--- | :--- |
| **F1** | Documentação de arquitetura, grafo, scoring, custos, LGPD e roadmap | ✅ Concluída |
| **F2** | Motor Python + enriquecimento de 20 empresas + planilha 4 abas | ✅ Concluída |
| **F3** | `n8n` `.json` + `Make` blueprint + prompts + testes de segurança | ✅ Concluída |
| **F4** | Recomendações consultivas V2 + painel HTML do piloto | ✅ Concluída |
| **F5** | Guia handover + capa `1280×769` + CI verde + auditoria independente | ✅ Concluída |

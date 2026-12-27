# Guia de Handover e Operação (15 Minutos) — `FrotaLead Ops`

> Roteiro prático para transferir o projeto ao contratante **sem nenhuma dependência das credenciais do prestador**, colocar o piloto de 20 empresas em funcionamento em ~15 minutos e concluir a limpeza segura das cópias de trabalho (LGPD).

## 1. Transferência em 3 passos (Zero *lock-in*)

### Passo 1 — Importar o fluxo na própria conta (3 min)
- **`n8n` (principal):** **Workflows → Import from File** → selecione [prospeccao_b2b_frotas_n8n.json](../workflows/n8n/prospeccao_b2b_frotas_n8n.json). O fluxo inicia com `active: false` por segurança.
- **`Make` (alternativo):** crie um cenário vazio → menu `...` → **Import Blueprint** → carregue [prospeccao_b2b_frotas_make_blueprint.json](../workflows/make/prospeccao_b2b_frotas_make_blueprint.json).

### Passo 2 — Configurar variáveis e credenciais próprias (7 min)
Copie [`.env.example`](../.env.example) ou cadastre diretamente nas variáveis do `n8n`:
- `CNPJ_API_PRIMARY_URL`: `https://brasilapi.com.br/api/cnpj/v1`
- `CNPJ_API_FALLBACK_URL`: `https://receitaws.com.br/v1/cnpj`
- `LLM_BASE_URL` / `LLM_MODEL`: endpoint compatível (ex.: `gpt-4o-mini` ou `gemini-2.5-flash`)
- `LLM_API_KEY`: **chave criada exclusivamente pelo contratante** (nunca compartilhada)
- `GOOGLE_SHEETS_SPREADSHEET_ID`: ID da planilha da própria empresa
- `N8N_RATE_LIMIT_MS`: `1200` (respeita *rate limit* público)
- `SCORING_THRESHOLD_LLM`: `7` (chama IA apenas se `score > 7,0`)

Vincule a credencial nativa do Google Sheets nos nós `Ler Lista 20 Empresas` e `Gravar Planilha Resultados`.

### Passo 3 — Teste controlado antes do lote completo (5 min)
1. Rode primeiro com **2 CNPJs de teste** (1 empresa ativa aderente + 1 empresa em *blocklist* ou inativa).
2. Confirme que:
   - a linha bloqueada/inativa **não** acionou o nó de LLM;
   - a linha quente gravou `status_envio = AGUARDANDO_APROVACAO_HUMANA` e `alerta_lgpd = OK_SOMENTE_PJ`;
   - nenhum nó de disparo de mensagem existe no fluxo.
3. Estando tudo conforme, processe o lote de **20 empresas**.

---

## 2. Rotina de revisão humana (obrigatória)

1. Abrir a aba **`Rascunhos_Aprovacao_Humana`** da planilha final (`outputs/piloto_20_empresas.xlsx` ou Google Sheets).
2. Conferir os links clicáveis na aba **`Auditoria_Fontes`** (toda afirmação do rascunho precisa bater com a URL real).
3. Validar ausência de dados pessoais de PF (`OK_SOMENTE_PJ`).
4. Aprovar, ajustar ou descartar manualmente — o disparo comercial permanece **100% sob controle humano**.

---

## 3. Troubleshooting rápido

| Sintoma | Causa provável | Solução |
| :--- | :--- | :--- |
| HTTP `429` ou timeout na `BrasilAPI` | Excesso de chamadas simultâneas | Aumentar `N8N_RATE_LIMIT_MS` para `2000–3000`; o fallback `ReceitaWS` assume automaticamente |
| Status `REVISAO_MANUAL_API` | CNPJ com dígito verificador inválido ou ambas APIs indisponíveis | Conferir o CNPJ de origem; **não** preencher dados manualmente sem fonte |
| `score_total = 0,0` em empresa conhecida | Situação cadastral diferente de `ATIVA` ou presença na *blocklist* | Conferir situação na Receita Federal ou motivo da supressão |
| `PII_BLOQUEADA` no guardrail | CPF, celular PF ou e-mail pessoal detectado no texto | Revisar manualmente antes de qualquer contato comercial |

---

## 4. Checklist obrigatório pós-entrega (LGPD)

- [ ] Contratante confirmou importação e execução na própria conta (`n8n` ou `Make`).
- [ ] Planilhas/CSVs temporários de trabalho contendo a lista real foram excluídos pelo prestador.
- [ ] Histórico de execuções locais/caches (`data/cache/`) foi limpo após homologação.
- [ ] Qualquer acesso temporário compartilhado para suporte foi revogado.
- [ ] Repositório de demonstração mantém **exclusivamente dados sintéticos**.

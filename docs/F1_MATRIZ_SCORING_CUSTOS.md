# F1 — Matriz de Scoring (0–10) e Estimativa de Custos

> Critérios determinísticos e auditáveis para qualificação de empresas B2B com potencial de terceirização/locação de frotas pesadas, além da projeção de custos operacionais em três escalas.

## 1. Regras absolutas de qualificação

1. **Trava de situação cadastral:** qualquer empresa com `situacao_cadastral != "ATIVA"` (baixada, inapta, suspensa ou nula) recebe automaticamente **`score_total = 0,0`** e status `BLOQUEADO_INATIVA`.
2. **Sem fonte verificável = `0` pontos:** se um sinal ou atributo não possuir retorno real de API pública ou URL institucional verificável, sua pontuação é obrigatoriamente **`0,0`**. O LLM **nunca** atribui nem altera notas.
3. **Portão de redação (`score > 7,0`):** apenas empresas `ATIVA` com **`score_total > 7,0`** (ou seja, a partir de `7,5` na grade de `0,5`) seguem para geração de rascunho via IA.
4. **Teto exato:** soma máxima = `3,0 + 2,0 + 1,0 + 3,0 + 1,0 = 10,0`.

---

## 2. Matriz determinística de pontuação (`0 a 10`)

| Critério | Peso Máx. | Regra Objetiva | Fonte Obrigatória |
| :--- | :---: | :--- | :--- |
| **1. Aderência do CNAE à frota pesada** | `3,0` | **`3,0`:** CNAE principal em transporte rodoviário de cargas, logística pesada, coleta/resíduos, construção pesada/terraplenagem ou locação de máquinas pesadas (`4930`, `4211–4299`, `3811–3812`, `0810`, `4679` etc.).<br>**`1,5`:** Apenas CNAE secundário aderente OU CNAE principal de atacado/indústria/agro com distribuição física relevante.<br>**`0,0`:** Sem aderência operacional ou CNAE ausente. | Retorno API CNPJ (`cnae_principal` / `cnaes_secundarios`) |
| **2. Porte e capacidade financeira** | `2,0` | **`2,0`:** Porte `DEMAIS` (Média/Grande) **ou** capital social >= R\$ 1.000.000.<br>**`1,0`:** Porte `EPP` **ou** capital social entre R\$ 100.000 e R\$ 999.999.<br>**`0,0`:** `ME`/MEI ou capital < R\$ 100.000 sem sinal contrário. | Retorno API CNPJ (`porte` + `capital_social`) |
| **3. Situação cadastral e maturidade** | `1,0` | **`1,0`:** `ATIVA` há **>= 5 anos**.<br>**`0,5`:** `ATIVA` entre **2 e 5 anos**.<br>**`0,0`:** Menos de 2 anos (se inativa, zera o score inteiro). | Retorno API CNPJ (`situacao_cadastral` + `data_inicio_atividade`) |
| **4. Sinais públicos verificáveis de frota/expansão** | `3,0` | **`1,5` por sinal independente verificado** (limite de 2 sinais = `3,0`): página oficial de frota/logística, registro público RNTRC/ANTT, licitação/contrato público (PNCP) ou vaga aberta para motorista D/E ou mecânico diesel.<br>**`0,0`:** Nenhum sinal com URL verificável. | URL pública real auditável (`sinais_verificaveis[]`) |
| **5. Presença digital institucional** | `1,0` | **`1,0`:** Site institucional próprio ativo (domínio corporativo, não rede social pessoal).<br>**`0,5`:** Apenas página corporativa verificável (ex.: LinkedIn Company / catálogo público).<br>**`0,0`:** Sem presença institucional verificável. | URL institucional pública (`site_oficial_verificado`) |

### Faixas de decisão

| Faixa de Score | Classificação | Ação do Fluxo |
| :---: | :--- | :--- |
| **`7,5 – 10,0`** | **Prioridade Alta (Quente)** | Chama LLM para gerar rascunho curto personalizado + grava em `Rascunhos_Aprovacao_Humana` |
| **`5,0 – 7,0`** | **Prioridade Média (Morna)** | **Não chama LLM** (economiza custo); salva na planilha para acompanhamento futuro |
| **`0,5 – 4,5`** | **Baixa Aderência** | **Não chama LLM**; arquiva apenas para auditoria do lote |
| **`0,0`** | **Descartada / Bloqueada** | Empresa inativa ou em *blocklist* |

---

## 3. Estimativa de custos operacionais

Premissas conservadoras para **execução enxuta** (referência de mercado em dezembro/2026; câmbio referencial ilustrativo `US$ 1 ≈ R$ 5,80` — valores reais variam conforme câmbio e plano contratado):

- **Enriquecimento CNPJ:** `BrasilAPI` (gratuita, respeitando *rate limit*) + fallback `ReceitaWS` (plano público gratuito: até `3 req/min`) ou `CNPJá Open` (gratuito com limite).
- **Sinais públicos (opcional):** piloto usa URLs públicas fornecidas/checadas sem assinatura paga; em escala, busca automatizada (ex.: Serper/Tavily/Brave Search API) ~US\$ 0,001–0,005/consulta.
- **LLM (somente `score > 7,0` — ~40% a 50% do lote):** ~1.200 tokens de entrada + ~250 tokens de saída por lead qualificado usando modelos leves (`gpt-4o-mini` ou `gemini-2.5-flash` ≈ **US\$ 0,0004 – 0,0010 por rascunho**).
- **Planilha:** Google Sheets / Excel (R\$ 0).

| Componente | Piloto (`20` empresas) | Escala Média (`500`/mês) | Escala Alta (`2.000`/mês) |
| :--- | :---: | :---: | :---: |
| **API pública de CNPJ** (`BrasilAPI` + fallback) | R\$ 0,00 | R\$ 0,00 *(c/ cache 90 dias)* | R\$ 0,00 – R\$ 99,00 *(API dedicada se precisar SLA)* |
| **Busca pública automatizada** *(opcional)* | R\$ 0,00 *(manual/curada)* | R\$ 0,00 – R\$ 15,00 | R\$ 30,00 – R\$ 60,00 |
| **Tokens de LLM** *(~45% leads > 7,0)* | **< R\$ 0,10** *(~9 chamadas)* | **R\$ 0,50 – R\$ 1,50** *(~225 chamadas)* | **R\$ 2,00 – R\$ 6,00** *(~900 chamadas)* |
| **Orquestrador `n8n` self-hosted** *(VPS)* | R\$ 0,00 *(local)* | R\$ 30,00 – R\$ 60,00/mês | R\$ 50,00 – R\$ 90,00/mês |
| **Alternativa `n8n` Cloud / `Make` Core** | R\$ 0,00 *(free tier)* | ~R\$ 60 – R\$ 140/mês | ~R\$ 140 – R\$ 280/mês |
| **Planilha (Google Sheets / Excel)** | R\$ 0,00 | R\$ 0,00 | R\$ 0,00 |
| **Total estimado (cenário `n8n` enxuto)** | **≈ R\$ 0,00 – R\$ 0,10** | **≈ R\$ 30 – R\$ 77/mês** | **≈ R\$ 82 – R\$ 255/mês** |

> **Economia pelo gate `score > 7,0`:** em um lote de 2.000 empresas, pular os ~55% que ficam `<= 7,0` reduz mais da metade das chamadas de LLM e evita ruído na fila do time comercial.

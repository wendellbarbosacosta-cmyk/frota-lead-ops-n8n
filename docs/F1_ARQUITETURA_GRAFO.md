# F1 — Arquitetura e Grafo de Dependências (`FrotaLead Ops`)

> Especificação técnica da arquitetura híbrida de prospecção B2B para locação e terceirização de frotas pesadas (**piloto de 20 empresas**), desenhada para execução determinística em **`n8n`** (fluxo principal) e **`Make`** (blueprint equivalente).

## 1. Princípios de projeto

1. **Separação estrita entre fato e linguagem:** consultas de CNPJ, validação de situação cadastral, cálculo de pontuação e travas LGPD são **100% determinísticos** (código + APIs públicas). O modelo de linguagem (LLM) entra **apenas** na redação do rascunho comercial para leads qualificados (`score > 7,0`).
2. **Sem fonte verificável, sem ponto:** cada critério da nota de `0 a 10` exige evidência rastreável (`URL` oficial ou retorno de API pública).
3. **Economia por portão (*cost gate*):** empresas inativas, em *blocklist* ou com `score <= 7,0` **nunca** acionam o LLM.
4. **Fronteira física de segurança:** o fluxo **não contém** nenhum nó ou credencial de envio (Gmail Send, SMTP, WhatsApp, LinkedIn). O destino final é exclusivamente a planilha de revisão com status `AGUARDANDO_APROVACAO_HUMANA`.
5. **Portabilidade total:** zero chaves *hardcoded* — toda credencial entra via variáveis de ambiente / conexões nativas da conta do contratante.

---

## 2. Grafo de arquitetura (5 camadas)

```mermaid
flowchart TD
    A["Camada 1: Entrada (CSV / Planilha: 20 empresas - Nome + CNPJ)"] --> B["Sanitização, Dígito Verificador e Deduplicação"]
    B --> C{"Está na Blocklist / Opt-out?"}
    C -- "Sim" --> Z1["Status: BLOQUEADO_BLOCKLIST (0 API / 0 LLM)"]
    C -- "Não" --> D["Camada 2: BrasilAPI (GET /api/cnpj/v1/{cnpj})"]
    D -- "Timeout / 429 / 5xx" --> E["Fallback: ReceitaWS / CNPJá Open"]
    D -- "200 OK" --> F["Normalização + URL Oficial da Fonte"]
    E -- "200 OK" --> F
    E -- "Falha persistente" --> Z2["Status: REVISAO_MANUAL_API (Sem alucinação)"]
    F --> G["Coleta Opcional de Sinais Públicos de Frota (URL Verificável)"]
    G --> H["Camada 3: Motor de Scoring Determinístico (0 a 10)"]
    H --> I{"Situação ATIVA e score > 7,0?"}
    I -- "Não (<= 7,0 ou Inativa)" --> J["Skip LLM (Custo Zero de Token)"]
    I -- "Sim (> 7,0)" --> K["Camada 4: LLM Structured Output (Rascunho Curto + Justificativa)"]
    J --> L["Camada 5: Guardrail LGPD (Bloqueio CPF / Celular / E-mail Pessoal)"]
    K --> L
    L --> M["Planilha Final (4 abas) - Status: AGUARDANDO_APROVACAO_HUMANA"]
    M --> N["Revisão Humana Obrigatória (Fora da Automação)"]
    style M fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px
    style N fill:#fff3e0,stroke:#ef6c00,stroke-width:2px
```

> **Fronteira de segurança:** o processo automatizado termina em `Planilha Final (4 abas)`. Não existe nenhuma aresta nem conector apontando para disparo automático de mensagens.

---

## 3. Fluxo de execução e tratamento de falhas

```mermaid
sequenceDiagram
    participant U as Gestor Comercial
    participant O as Orquestrador (n8n / Make)
    participant B as BrasilAPI / Fallback CNPJ
    participant S as Motor de Regras (0-10)
    participant L as LLM (Structured JSON)
    participant G as Guardrail LGPD
    participant P as Planilha de Saída

    U->>O: Fornece lote (20 CNPJs) + Blocklist
    loop Para cada CNPJ (rate limit controlado)
        O->>O: Normaliza 14 dígitos + valida DV
        O->>B: GET dados públicos (retry c/ backoff)
        alt API indisponível
            B-->>O: Erro 429/5xx
            O->>B: Consulta fallback secundário
        end
        B-->>O: Porte, CNAE, situação, capital, UF, fonte
        O->>S: Calcula pontuação auditável (sem LLM)
        alt ATIVA e score > 7,0
            S->>L: Envia SOMENTE fatos verificados + URLs
            L-->>O: JSON {assunto, rascunho_curto, ganchos_factuais}
        else Inativa ou score <= 7,0
            S-->>O: rascunho = null (economia de tokens)
        end
        O->>G: Varre saída contra padrões PII (PF)
        G-->>P: Grava linha + auditoria + AGUARDANDO_APROVACAO_HUMANA
    end
    P-->>U: Planilha pronta para revisão humana
```

---

## 4. Contratos de dados (Python/Pydantic e n8n/Make)

Estes esquemas serão compartilhados de forma idêntica entre o motor determinístico da `F2` (Python/Pydantic) e os nós dos workflows da `F3` (`n8n` e `Make`).

### 4.1 `EmpresaInput`
```json
{
  "cnpj": "00000000000191",
  "nome_informado": "Empresa Exemplo S/A",
  "em_blocklist": false,
  "sinais_manuais_urls": []
}
```

### 4.2 `DadosPublicosCNPJ`
```json
{
  "cnpj": "00000000000191",
  "razao_social": "EMPRESA EXEMPLO S/A",
  "nome_fantasia": "EXEMPLO LOG",
  "situacao_cadastral": "ATIVA",
  "data_inicio_atividade": "2016-05-12",
  "porte": "DEMAIS",
  "capital_social": 2500000.0,
  "cnae_principal_codigo": "4930202",
  "cnae_principal_descricao": "Transporte rodoviário de carga intermunicipal",
  "cnaes_secundarios": ["5211799"],
  "uf": "DF",
  "municipio": "BRASILIA",
  "site_oficial_verificado": "https://exemplo-log.com.br",
  "fonte_api": "BrasilAPI",
  "fonte_url": "https://brasilapi.com.br/api/cnpj/v1/00000000000191",
  "coletado_em_utc": "2026-12-27T22:00:00Z"
}
```

### 4.3 `SinalFrotaVerificavel`
```json
{
  "tipo": "RNTRC_ANTT | LICITACAO_PNCP | VAGA_MOTORISTA_DE | PAGINA_FROTA",
  "resumo_factual": "Página institucional descreve operação própria de caminhões pesados",
  "url_fonte": "https://exemplo-log.com.br/frota",
  "verificado": true
}
```

### 4.4 `ResultadoQualificacao`
```json
{
  "cnpj": "00000000000191",
  "razao_social": "EMPRESA EXEMPLO S/A",
  "status_processamento": "QUALIFICADO_AGUARDANDO_REVISAO",
  "score_total": 8.5,
  "detalhamento_score": {
    "cnae_aderencia": 3.0,
    "porte_financeiro": 2.0,
    "situacao_maturidade": 1.0,
    "sinais_frota_verificaveis": 1.5,
    "presenca_digital": 1.0
  },
  "justificativa_auditavel": "CNAE principal 4930202 (+3,0); porte DEMAIS/capital >= R$ 1M (+2,0); ativa há >5 anos (+1,0); 1 sinal verificável (+1,5); site institucional (+1,0).",
  "fontes_urls": [
    "https://brasilapi.com.br/api/cnpj/v1/00000000000191",
    "https://exemplo-log.com.br/frota"
  ],
  "rascunho_abordagem": "Olá, equipe da Exemplo Log...",
  "status_envio": "AGUARDANDO_APROVACAO_HUMANA",
  "alerta_lgpd": "OK_SOMENTE_PJ"
}
```

---

## 5. Equivalência `n8n` (Principal) × `Make` (Blueprint)

| Etapa | `n8n` (Executável `.json`) | `Make` (Blueprint `.json`) |
| :--- | :--- | :--- |
| Leitura do lote | `Manual Trigger` + `Google Sheets / Read Spreadsheet` | `Google Sheets — Search Rows` |
| Sanitização + Blocklist | `Code (JS)` com validação de DV e deduplicação | `Tools (Set Variable)` + `Filter` |
| Rate limit / retry | `Split In Batches` + `Wait` + `Retry On Fail` | `Iterator` + `Sleep` + `Error Handler (Resume)` |
| Enriquecimento CNPJ | `HTTP Request` (BrasilAPI) + fallback (ReceitaWS) | `HTTP — Make a request` + `Router (Fallback)` |
| Scoring `0–10` | `Code (JS)` determinístico (zero LLM) | `Tools / Set Multiple Variables` (fórmulas explícitas) |
| Gate de custo | `IF (situacao == ATIVA && score > 7)` | `Filter (situacao = ATIVA AND score > 7)` |
| Rascunho IA | `HTTP Request` / `OpenAI` / `Gemini` (`JSON schema`) | `OpenAI / Gemini — Create a Completion` |
| Guardrail LGPD | `Code (JS)` regex bloqueando PII pessoal | `Text Parser / Match Pattern` + `Router` |
| Saída segura | `Google Sheets / Append Row` (`AGUARDANDO_APROVACAO_HUMANA`) | `Google Sheets — Add a Row` (`AGUARDANDO_APROVACAO_HUMANA`) |
| Disparo de mensagem | **AUSENTE (proibido por arquitetura)** | **AUSENTE (proibido por arquitetura)** |

**Por que `n8n` como motor principal?**
- Pode rodar *self-hosted* (custo de licença zero em operação), versionar em Git em um único arquivo `.json` e ser auditado automaticamente por testes no CI.
- O blueprint do **Make** acompanha o repositório para equipes que já possuem assinatura Make.

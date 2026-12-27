# Recomendações Consultivas de Evolução (V2) — `FrotaLead Ops`

> Documento escrito como conversa estratégica pós-piloto com a gestão comercial, traduzindo os resultados reais das **20 empresas** em melhorias práticas de ROI, eficiência e governança antes de escalar para 500–2.000 CNPJs/mês.

## 1. Resumo executivo do piloto (`20` empresas)

O piloto comprovou que **separar fatos determinísticos da geração de linguagem** reduz custo, elimina alucinação e protege a operação comercial:

| Indicador do Piloto | Resultado | Leitura Executiva |
| :--- | :---: | :--- |
| **Entrada → Leads Quentes (`> 7,0`)** | **`20 → 9` (`45%`)** | Time comercial foca apenas nas contas com aderência comprovada |
| **Travadas automaticamente** | **`3`** *(2 inativas + 1 blocklist)* | Zero risco de abordar empresa baixada, inapta ou cliente atual |
| **Economia de chamadas de IA** | **`55,0%`** *(9 em vez de 20)* | Escala com custo marginal mínimo |
| **Custo estimado de tokens no piloto** | **R\$ 0,045** | Viável mesmo para lotes semanais recorrentes |
| **Score médio das empresas ativas** | **`7,12 / 10`** | Separação clara entre `9` quentes (`8,0–10,0`), `5` mornas (`5,5–7,0`) e `3` baixa aderência (`1,5–4,0`) |
| **Exposição de dados pessoais (LGPD)** | **`0` vazamentos** | Todos os rascunhos em `AGUARDANDO_APROVACAO_HUMANA` |

---

## 2. Cinco melhorias recomendadas para a V2

### Melhoria 1 — Supressão inteligente e desduplicação pré-API
- **Dor real:** pagar ou consumir limite de API consultando clientes ativos, concorrentes, empresas em negociação ou contatos que pediram *opt-out*.
- **Como evoluir no `n8n`:** conectar uma aba/tabela central `Blocklist_Mestra` alimentada pelo CRM e por registros de *opt-out* LGPD antes do nó `Consultar BrasilAPI`.
- **Esforço:** Baixo (2–3h) · **Impacto:** Alto (evita constrangimento comercial e desperdício de cota).

### Melhoria 2 — Cache de CNPJs por 90 dias
- **Dor real:** listas comerciais repetem CNPJs entre campanhas mensais, pressionando o *rate limit* da `BrasilAPI` e da `ReceitaWS`.
- **Como evoluir no `n8n`:** adicionar tabela auxiliar `Cache_CNPJ` (SQLite, Supabase ou planilha dedicada) com coluna `coletado_em_utc`; se `< 90 dias`, pula a requisição HTTP externa.
- **Esforço:** Baixo (3–4h) · **Impacto:** Alto (reduz **60% a 80%** das consultas externas em operação recorrente).

### Melhoria 3 — Sinais públicos mais fortes de frota pesada
- **Dor real:** dados cadastrais de CNPJ confirmam porte e CNAE, mas **não indicam momento de compra** sozinhos.
- **Como evoluir:** incluir três fontes públicas de alta intenção (todas com URL auditável):
  1. **ANTT / RNTRC público** (validação de operação ativa de transporte rodoviário);
  2. **PNCP (Portal Nacional de Contratações Públicas)** (editais e contratos recém-homologados de obras, logística ou coleta);
  3. **Vagas abertas** para motorista categoria D/E ou mecânico diesel (sinal real de expansão de frota).
- **Esforço:** Médio (6–10h) · **Impacto:** Muito alto (aumenta drasticamente a taxa de resposta da abordagem).

### Melhoria 4 — Fila de aprovação humana em 1 clique + log de auditoria
- **Dor real:** copiar rascunhos entre abas funciona no piloto de 20 empresas, mas fica lento em lotes de 200+.
- **Como evoluir:** acrescentar 3 colunas na aba `Rascunhos_Aprovacao_Humana`: `Decisao_Humana` (`APROVAR` / `AJUSTAR` / `DESCARTAR`), `Aprovado_Por` e `Data_Hora_Aprovacao`. Caso a empresa deseje envio automático no futuro, ele deve ficar em um **segundo workflow totalmente isolado**, que só lê linhas com `Decisao_Humana = APROVAR` e nome do responsável preenchido.
- **Esforço:** Baixo–Médio (4–6h) · **Impacto:** Alto (agilidade sem abrir mão da trava humana).

### Melhoria 5 — Telemetria comercial e calibração da matriz `0–10`
- **Dor real:** pesos iniciais (`CNAE 3,0`, `Sinais 3,0`, `Porte 2,0`, etc.) são uma hipótese educada que melhora com dados reais de fechamento.
- **Como evoluir:** após **100 empresas** abordadas, cruzar a nota inicial com **taxa de aprovação humana**, **taxa de resposta** e **reuniões agendadas** por CNAE e faixa de porte — recalibrando os pesos trimestralmente.
- **Esforço:** Baixo (2–3h no painel executivo) · **Impacto:** Médio–Alto (melhoria contínua baseada em dados reais).

---

## 3. Sequência sugerida de evolução

```mermaid
flowchart LR
    P["Piloto (Atual): 20 empresas + Excel + n8n"] --> V15["V1.5 (Semana 1-2): Blocklist CRM + Cache 90d + Fila 1 Clique"]
    V15 --> V2["V2 (Mês 1-2): Sinais PNCP/RNTRC/Vagas + Workflow Isolado"]
    V2 --> V25["V2.5 (100+ leads): Recalibração da Matriz 0-10 por Conversão"]
```

| Etapa | Entregáveis | Esforço Estimado | Ganho Principal |
| :--- | :--- | :---: | :--- |
| **Piloto (Atual)** | Motor Python + `n8n` + blueprint `Make` + planilha 4 abas + painel HTML | Concluído | Valida arquitetura, custo e segurança |
| **V1.5** | Supressão ligada ao CRM + Cache 90d + Colunas de aprovação com log | 9–13h | Velocidade operacional e economia de API |
| **V2** | Enriquecimento PNCP/RNTRC/vagas D-E + segundo fluxo isolado opcional | 10–16h | Mais leads realmente em momento de compra |
| **V2.5** | Telemetria de conversão + recalibração trimestral dos pesos | 2–3h/ciclo | ROI crescente por lead qualificado |

---

> **Recomendação prática:** rode primeiro 2 lotes quinzenais na versão **V1.5** antes de investir em automação de busca complexa ou disparo. O maior ganho imediato está na qualidade da **blocklist**, do **cache de 90 dias** e da **aprovação humana ágil**.

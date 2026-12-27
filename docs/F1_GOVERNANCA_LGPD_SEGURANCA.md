# F1 — Governança, LGPD e Segurança (`FrotaLead Ops`)

> Controles técnicos, jurídicos e operacionais que garantem conformidade com a **LGPD**, ausência física de disparos automáticos e transferência limpa sem dependência das credenciais do desenvolvedor.

## 1. Minimização e separação PJ × PF (LGPD)

A **Lei Geral de Proteção de Dados (Lei nº 13.709/2018)** protege **dados pessoais de pessoas naturais (PF)** — não dados cadastrais públicos de **pessoas jurídicas (PJ)**.

| Categoria de Dado | Tratamento no `FrotaLead Ops` | Justificativa |
| :--- | :---: | :--- |
| CNPJ, razão social, nome fantasia, porte, capital social, CNAE, situação cadastral, UF/município | ✅ **Permitido** | Dados públicos de PJ em bases oficiais |
| URL institucional, páginas públicas de frota, licitações (PNCP), registro RNTRC | ✅ **Permitido** | Fontes públicas corporativas verificáveis |
| **CPF** (qualquer sequência 11 dígitos) | ⛔ **Bloqueado / Mascarado** | Dado pessoal sensível à exposição desnecessária |
| **Celulares pessoais / WhatsApp PF** | ⛔ **Bloqueado / Descartado** | Fora do escopo de enriquecimento B2B público |
| **E-mails pessoais** (`@gmail`, `@hotmail`, `@outlook`, `@yahoo`, etc.) | ⛔ **Bloqueado / Descartado** | Priorizar apenas canais institucionais (`contato@`, `comercial@`) ou revisão humana |
| **Sócios / nomes individuais do QSA** | ⛔ **Não coletados no piloto** | Minimização de dados (Art. 6º, III, LGPD) |

### Guardrail automático de PII
Antes de gravar qualquer linha na planilha final, uma etapa determinística varre `rascunho_abordagem`, `justificativa_auditavel` e campos livres com expressões regulares:
- Detectou padrão de CPF (`\d{3}\.?\d{3}\.?\d{3}-?\d{2}`), celular BR (`\(?\d{2}\)?\s?9\d{4}-?\d{4}`) ou domínio pessoal gratuito → substitui por `[REMOVIDO_LGPD]`, marca `alerta_lgpd = "PII_BLOQUEADA"` e sinaliza para revisão manual.

---

## 2. Garantia em 3 camadas contra envio automático

1. **Camada arquitetural (ausência física):** o workflow `n8n` e o blueprint `Make` **não possuem nenhum nó** de envio (`Gmail Send`, `SMTP`, `SendGrid`, `WhatsApp`, `Evolution API`, `LinkedIn`, `Slack DM` externo).
2. **Camada de estado operacional:** toda saída termina na planilha com coluna travada `status_envio = "AGUARDANDO_APROVACAO_HUMANA"`. O gestor precisa ler, validar a fonte e copiar/aprovar manualmente.
3. **Camada de auditoria automatizada (CI na `F3`):** um teste `pytest` lê o arquivo JSON do workflow `n8n` e **falha imediatamente** se encontrar:
   - qualquer tipo de nó proibido de mensageria/disparo (`sendEmail`, `gmail`, `whatsApp`, `telegram`, `twilio`, `mailgun`, `smtp`, etc.);
   - qualquer credencial ou chave de API em texto puro (`sk-...`, `AIza...`, `Bearer ...`).

> *Nota para uma eventual V2:* caso a empresa queira automatizar o envio no futuro, ele deve nascer em um **segundo workflow completamente separado**, disparado somente após mudança explícita de coluna (`APROVADO_POR` + `DATA_HORA_APROVACAO`) e mantendo *blocklist* / *opt-out* obrigatórios.

---

## 3. Entrega sem dependência de credenciais (*zero lock-in*)

- Todos os fluxos são exportados com **placeholders parametrizados** (`{{ $env.CNPJ_API_PRIMARY_URL }}`, `{{ $env.CNPJ_API_FALLBACK_URL }}`, `{{ $env.LLM_API_KEY }}`, credencial nativa do Google Sheets selecionada pelo contratante).
- Acompanham um arquivo **`.env.example`** documentando cada variável necessária, sem nenhum valor real.
- Durante a entrega (handover guiado em 15 minutos), o contratante importa o `.json` na **própria conta** `n8n`/`Make`, conecta suas próprias chaves e testa a execução ponta a ponta.
- **Checklist pós-entrega (exclusão de cópias de trabalho):**
  - [ ] Confirmar recebimento e funcionamento na conta da contratante;
  - [ ] Remover planilhas/CSVs temporários com a lista de entrada;
  - [ ] Limpar execuções antigas/caches locais do piloto;
  - [ ] Confirmar revogação de qualquer acesso temporário compartilhado.

---

## 4. Respostas diretas às 5 perguntas típicas de governança B2B

1. **Qual fluxo semelhante já colocou em produção e quais resultados mediu?**
   - Experiência prática em ambiente de produção no **Orion Bootcamp (New Rizon)** com triagem/atendimento automatizado com IA, modelagem e validação de qualidade de dados, somada aos projetos completos de portfólio **EventosOps** (SQLite + Python/Pydantic + MCP + Skills com aprovação humana + painel executivo) e este piloto **FrotaLead Ops** (`n8n` + blueprint `Make` + APIs públicas de CNPJ). Métricas acompanhadas: **% de CNPJs enriquecidos com fonte válida**, **tempo total por lote de 20 empresas**, **% de leads acima de 7,0 (economia de LLM)** e **taxa de aprovação humana dos rascunhos**.
2. **Como garante que nenhuma mensagem seja enviada sem aprovação humana?**
   - Pelas **3 travas** acima: (a) nenhum nó ou credencial de envio existe no workflow; (b) saída gravada somente na planilha como `AGUARDANDO_APROVACAO_HUMANA`; (c) teste automatizado de CI que reprova o JSON se um nó de disparo ou chave aparecer.
3. **Como trataria dados pessoais de contatos em conformidade com a LGPD?**
   - Minimização desde a origem: o piloto consulta apenas dados públicos de **PJ** (CNPJ/CNAE/porte/site oficial), não coleta QSA/sócios, aplica filtro automático bloqueando CPF/celular/e-mail pessoal, registra URL de origem de cada afirmação, suporta lista de supressão (*opt-out*) e conclui com exclusão documentada das cópias de trabalho após o aceite.
4. **Qual prazo propõe para entregar este projeto-piloto?**
   - **24h a 48h úteis** após receber a lista de 20 CNPJs e a matriz de critérios/pesos: `2–4h` de execução técnica + margem para auditoria manual linha a linha das fontes, documentação de custos e demonstração ao vivo.
5. **Como será feita a entrega do fluxo e da documentação, sem dependência das suas credenciais?**
   - Exportação limpa do `.json` (`n8n`) + blueprint (`Make`) sem chaves embutidas, `.env.example`, documentação curta de operação/APIs/custos e importação assistida diretamente na conta da contratante (onde apenas ela insere as próprias chaves).

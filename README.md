# FrotaLead Ops — Automação de Prospecção B2B com n8n, Make & IA

> **Projeto autoral de portfólio** demonstrando uma arquitetura híbrida, auditável e em conformidade com a **LGPD** para enriquecimento de empresas B2B (setor de locação e terceirização de frotas pesadas), scoring determinístico de `0 a 10`, geração de rascunhos personalizados por IA apenas para leads quentes (`score > 7,0`) e **aprovação humana obrigatória antes de qualquer abordagem**.

## Problema que resolve

Equipes comerciais B2B perdem horas pesquisando CNPJs manualmente em múltiplas abas, qualificam leads de forma subjetiva e correm riscos ao plugar IAs generativas diretamente em ferramentas de envio de mensagens:

- **Alucinação de dados:** LLMs inventam porte, frota ou justificativas quando não há fato verificável.
- **Desperdício de custo de API:** gastar tokens de IA em empresas inativas ou fora do perfil ideal (ICP).
- **Risco jurídico (LGPD e spam):** uso de dados pessoais sem base legal ou disparos automáticos sem revisão humana.
- **Vendor lock-in:** automações presas nas credenciais do prestador, difíceis de transferir para o cliente.

## Arquitetura híbrida (zero alucinação + trava física)

1. **Entrada e sanitização:** leitura da lista de empresas (nome + CNPJ), deduplicação e bloqueio por *blocklist* (clientes atuais, concorrentes e *opt-out*).
2. **Enriquecimento público determinístico:** consulta a APIs públicas oficiais de CNPJ (**BrasilAPI** com fallback para **ReceitaWS / CNPJá Open**), trazendo porte, CNAE, situação cadastral, capital social, UF/município e **URL oficial da fonte**.
3. **Motor de scoring `0–10` auditável por regras:** sem IA para "chutar nota". **Regra rígida: sem fonte verificável = `0` pontos naquele critério**, e empresa não `ATIVA` recebe `score = 0`.
4. **Gate de custo + IA estruturada:** o LLM só é chamado para leads `ATIVA` com **`score > 7,0`**, recebendo exclusivamente os fatos verificados e devolvendo JSON estruturado com rascunho curto de abordagem.
5. **Trava física anti-envio e guardrail LGPD:** bloqueio automático de CPF, celulares e e-mails pessoais; **zero nós de envio** no fluxo (`n8n` e `Make`); saída gravada em planilha com status `AGUARDANDO_APROVACAO_HUMANA`.
6. **Entrega sem dependência de credenciais:** arquivos exportáveis (`.json` do **n8n** + blueprint do **Make**) parametrizados via variáveis de ambiente (`.env.example`).

## Documentação e artefatos

- [F1 — Arquitetura e Grafo de Dependências](docs/F1_ARQUITETURA_GRAFO.md)
- [F1 — Matriz de Scoring (0–10) e Estimativa de Custos](docs/F1_MATRIZ_SCORING_CUSTOS.md)
- [F1 — Governança, LGPD e Segurança](docs/F1_GOVERNANCA_LGPD_SEGURANCA.md)
- [F1 — Roadmap de Fases e Portões de Verificação](docs/F1_ROADMAP_FASES.md)
- [F3 — Guia de Workflows (`n8n` & `Make`)](workflows/README_WORKFLOWS.md) · [`.env.example`](.env.example)
- [Prompts versionados](prompts/rascunho_abordagem_b2b.md) · [Curadoria de sinais](prompts/enriquecimento_sinais_frota.md)
- [F4 — Recomendações Consultivas V2](docs/RECOMENDACOES_MELHORIAS_V2.md) · [Painel Executivo HTML](outputs/painel_piloto_frotas.html)

## Status das fases

| Fase | Escopo | Status |
| :--- | :--- | :--- |
| **F1** | Arquitetura em grafo, contratos de dados, scoring `0–10`, custos, LGPD e roadmap | ✅ Concluída |
| **F2** | Motor Python/Pydantic, enriquecimento de 20 empresas (snapshot demo + modo live com fallback), planilha 4 abas e `pytest` | ✅ Concluída |
| **F3** | Workflows exportáveis (`n8n` + blueprint `Make`), prompts, `.env.example` e testes de segurança | ✅ Concluída |
| **F4** | Documento consultivo de melhorias (V2) e painel HTML executivo do piloto | ✅ Concluída |
| **F5** | Guia de handover (15 min), capa `1280×769`, CI verde e auditoria independente final | ⏳ Pendente |

## Aviso de portfólio e dados

**FrotaLead Ops** é uma marca fictícia criada exclusivamente para fins de demonstração técnica e portfólio. O projeto não representa nem utiliza dados privados de nenhuma empresa real e não inclui qualquer rotina de disparo automático de mensagens.

---

**Autor:** Wendell Barbosa Costa — **Tecnólogo em Ciência de Dados e Inteligência Artificial** (`Instituto Infnet`)  
**GitHub:** [wendellbarbosacosta-cmyk](https://github.com/wendellbarbosacosta-cmyk)

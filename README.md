# FrotaLead Ops — Automação de Prospecção B2B com n8n, Make & IA

![Capa FrotaLead Ops](outputs/capa_frota_lead_ops_1280x769.png)

> **Projeto autoral de portfólio** demonstrando uma arquitetura híbrida, auditável e em conformidade com a **LGPD** para enriquecimento de empresas B2B (setor de locação e terceirização de frotas pesadas), scoring determinístico de `0 a 10`, geração de rascunhos personalizados por IA apenas para leads quentes (`score > 7,0`) e **aprovação humana obrigatória antes de qualquer abordagem**.

## Problema que resolve

Equipes comerciais B2B perdem horas pesquisando CNPJs manualmente em múltiplas abas, qualificam leads de forma subjetiva e correm riscos ao plugar IAs generativas diretamente em ferramentas de envio de mensagens:

- **Alucinação de dados:** LLMs inventam porte, frota ou justificativas quando não há fato verificável.
- **Desperdício de custo de API:** gastar tokens de IA em empresas inativas ou fora do perfil ideal (ICP).
- **Risco jurídico (LGPD e spam):** uso de dados pessoais sem base legal ou disparos automáticos sem revisão humana.
- **Vendor lock-in:** automações presas nas credenciais do prestador, difíceis de transferir para o cliente.

## Resultados do piloto (20 empresas sintéticas)

![Funil de Qualificação FrotaLead Ops](outputs/graficos/01_funil_qualificacao.png)

| Indicador | Resultado |
| :--- | :---: |
| **Empresas processadas (CNPJs Módulo 11)** | **`20`** |
| **Leads quentes (`score > 7,0`, rascunho IA)** | **`9` (`45%`)** |
| **Mornas (`5,0–7,0`, LLM ignorado)** | **`5`** |
| **Baixa aderência (`< 5,0`, LLM ignorado)** | **`3`** *(faixa realizada `1,5–4,0`)* |
| **Bloqueadas automaticamente** | **`3`** *(2 inativas + 1 blocklist)* |
| **Economia de chamadas de LLM** | **`55,0%`** *(9 em vez de 20)* |
| **Score médio das empresas ativas** | **`7,12 / 10`** |
| **Custo estimado de tokens no piloto** | **R\$ 0,045** |
| **PII pessoal vazada / disparos automáticos** | **`0` / `0`** |

## Como reproduzir localmente (3 comandos)

```bash
pip install -r requirements.txt
python -m src.pipeline --modo demo
python -m src.gerar_painel
```

*(Para testar validações, LGPD e segurança dos workflows: `pytest -v`.)*

## Arquitetura híbrida (zero alucinação + trava física)

1. **Entrada e sanitização:** leitura da lista (nome + CNPJ), validação Módulo 11, deduplicação e bloqueio por *blocklist*.
2. **Enriquecimento público determinístico:** consulta **BrasilAPI** com fallback automático para **ReceitaWS**.
3. **Motor de scoring `0–10` auditável:** sem LLM para dar nota. **Sem fonte verificável = `0` pontos**, e empresa não `ATIVA` recebe `score = 0`.
4. **Gate de custo + IA estruturada:** o LLM só é chamado para leads `ATIVA` com **`score > 7,0`**, devolvendo JSON estruturado.
5. **Trava física anti-envio e guardrail LGPD:** bloqueio automático de CPF, celulares e e-mails pessoais; **zero nós de envio** no `n8n` e `Make`; saída gravada em planilha como `AGUARDANDO_APROVACAO_HUMANA`.
6. **Entrega *zero lock-in*:** arquivos exportáveis (`.json` do **n8n** + blueprint do **Make**) parametrizados via [`.env.example`](.env.example).

## Documentação e artefatos

- **Fase 1 (`F1`):** [Arquitetura e Grafo](docs/F1_ARQUITETURA_GRAFO.md) · [Matriz de Scoring e Custos](docs/F1_MATRIZ_SCORING_CUSTOS.md) · [Governança LGPD e Segurança](docs/F1_GOVERNANCA_LGPD_SEGURANCA.md) · [Roadmap `F1`–`F5`](docs/F1_ROADMAP_FASES.md)
- **Fase 2 (`F2`):** [Planilha 4 Abas (`piloto_20_empresas.xlsx`)](outputs/piloto_20_empresas.xlsx) · [Resumo KPIs (`resumo_piloto.json`)](outputs/resumo_piloto.json)
- **Fase 3 (`F3`):** [Guia de Workflows (`n8n` & `Make`)](workflows/README_WORKFLOWS.md) · [`.env.example`](.env.example) · [Prompt de Abordagem](prompts/rascunho_abordagem_b2b.md) · [Curadoria de Sinais](prompts/enriquecimento_sinais_frota.md)
- **Fase 4 (`F4`):** [Recomendações Consultivas V2](docs/RECOMENDACOES_MELHORIAS_V2.md) · [Painel Executivo HTML](outputs/painel_piloto_frotas.html)
- **Fase 5 (`F5`):** [Guia de Handover (15 min) e Limpeza LGPD](docs/GUIA_HANDOVER_OPERACAO.md) · [CI GitHub Actions](.github/workflows/ci.yml)

## Status das fases

| Fase | Escopo | Status |
| :--- | :--- | :--- |
| **F1** | Arquitetura em grafo, contratos de dados, scoring `0–10`, custos, LGPD e roadmap | ✅ Concluída |
| **F2** | Motor Python/Pydantic, piloto 20 empresas (demo + live com fallback), planilha 4 abas e `pytest` | ✅ Concluída |
| **F3** | Workflows exportáveis (`n8n` + blueprint `Make`), prompts, `.env.example` e testes de segurança | ✅ Concluída |
| **F4** | Documento consultivo de melhorias (V2) e painel HTML executivo do piloto | ✅ Concluída |
| **F5** | Guia de handover (15 min), capa `1280×769`, CI verde e auditoria independente final | ✅ Concluída |

## Aviso de portfólio e dados

**FrotaLead Ops** é uma marca fictícia criada exclusivamente para fins de demonstração técnica e portfólio. O projeto não representa nem utiliza dados privados de nenhuma empresa real e não inclui qualquer rotina de disparo automático de mensagens.

---

**Autor:** Wendell Barbosa Costa — **Tecnólogo em Ciência de Dados e Inteligência Artificial** (`Instituto Infnet`)  
**GitHub:** [wendellbarbosacosta-cmyk](https://github.com/wendellbarbosacosta-cmyk)

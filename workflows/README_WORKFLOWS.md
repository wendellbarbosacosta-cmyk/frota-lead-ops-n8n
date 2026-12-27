# Guia de Workflows Exportáveis — `n8n` & `Make` (`FrotaLead Ops`)

> Fluxos prontos para importação na **própria conta** do contratante (**zero credenciais embutidas** e **zero nós de disparo automático de mensagens**).

## 1. Arquivos incluídos
- **Motor principal (`n8n` v1.x executável):** [prospeccao_b2b_frotas_n8n.json](n8n/prospeccao_b2b_frotas_n8n.json)
- **Blueprint equivalente (`Make`):** [prospeccao_b2b_frotas_make_blueprint.json](make/prospeccao_b2b_frotas_make_blueprint.json)
- **Variáveis de ambiente:** [`.env.example`](../.env.example)
- **Prompts versionados:** [rascunho_abordagem_b2b.md](../prompts/rascunho_abordagem_b2b.md) · [enriquecimento_sinais_frota.md](../prompts/enriquecimento_sinais_frota.md)

---

## 2. Importação rápida no `n8n` (3 passos)
1. No `n8n` (*self-hosted* ou Cloud), clique em **Workflows → Import from File** e selecione `workflows/n8n/prospeccao_b2b_frotas_n8n.json`. *(O fluxo inicia com `active: false` por segurança.)*
2. Configure as variáveis de ambiente listadas em `.env.example` e conecte **sua própria credencial** do Google Sheets nos dois nós de planilha (`Ler Lista 20 Empresas` e `Gravar Planilha Resultados`).
3. Clique em **Test workflow** com 1–2 CNPJs de teste, confira a gravação com `status_envio = AGUARDANDO_APROVACAO_HUMANA` e só depois processe o lote de 20 empresas.

## 3. Importação do blueprint no `Make` (3 passos)
1. No `Make`, crie um cenário vazio, clique no menu `...` → **Import Blueprint** e carregue `workflows/make/prospeccao_b2b_frotas_make_blueprint.json`.
2. Vincule sua própria conexão do Google Sheets e preencha os placeholders `{{SEU_...}}` (ID da planilha, URL/modelo do LLM e chave da API).
3. Rode manualmente (`Run once`) validando a rota de fallback (`BrasilAPI → ReceitaWS`) e o filtro `score > 7`.

---

## 4. Garantias de segurança validadas por CI (`pytest`)
- **Zero nós de disparo:** não existe nó de e-mail, SMTP, WhatsApp, Telegram, Twilio, Slack ou LinkedIn em nenhum dos JSONs.
- **Zero chaves embutidas:** todas as variáveis usam `$env.*` (no `n8n`) ou placeholders explícitos (no `Make`).
- **Equivalência com o motor Python (`F2`):** mesmas regras de Módulo 11, blocklist, trava `ATIVA`, scoring `0–10`, portão `score > 7,0` e sanitização LGPD (`[REMOVIDO_LGPD]`).

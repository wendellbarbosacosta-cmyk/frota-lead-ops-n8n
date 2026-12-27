# Prompt / Checklist — Curadoria de Sinais Públicos de Frota

> Usado opcionalmente para estruturar evidências públicas **antes** do cálculo determinístico de scoring (`0–10`). Regra rígida: **sem URL pública verificável, o sinal deve ser descartado (`verificado: false` → `0` pontos)**.

## Tipos aceitos (`SinalFrotaVerificavel`)
- `RNTRC_ANTT` — Registro Nacional de Transportadores Rodoviários de Cargas ativo.
- `LICITACAO_PNCP` — Edital/contrato público de transporte, obras pesadas ou coleta no Portal Nacional de Contratações Públicas.
- `VAGA_MOTORISTA_DE` — Vaga pública aberta para motorista categoria D/E ou mecânico diesel.
- `PAGINA_FROTA` — Página institucional oficial mencionando frota própria, caminhões, carretas ou máquinas pesadas.

## Formato JSON obrigatório

```json
[
  {
    "tipo": "PAGINA_FROTA",
    "resumo_factual": "Descrição objetiva de 1 frase fiel à página",
    "url_fonte": "https://exemplo-corporativo.com.br/frota",
    "verificado": true
  }
]
```

## O que descartar imediatamente
- Alegações sem link clicável ou com link quebrado;
- Redes sociais pessoais ou perfis individuais de colaboradores;
- Telefones celulares, CPFs ou e-mails pessoais encontrados na página (LGPD).

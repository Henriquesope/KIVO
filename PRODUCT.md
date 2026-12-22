# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Uso pessoal: o próprio Henrique, sem outros usuários. Abre o app de vez em quando, sem rotina fixa, para importar extratos novos, corrigir categorias e ver para onde foi o dinheiro.

## Product Purpose

Importa extratos bancários em CSV (Nubank cartão, Nubank conta, Mercado Pago, Inter conta), classifica cada gasto por categoria (regras, scikit-learn e Gemini como reforço), detecta assinaturas, contas fixas e parcelas e mostra o resumo do mês. Sucesso é entender o mês em poucos segundos e corrigir uma categoria errada sem atrito.

## Operating Context

- Roda local: API FastAPI + SQLite em `backend/`, dashboard React + Vite em `frontend/`, no Windows.
- Uso esporádico: cada visita começa sem contexto do que mudou desde a última.
- Fluxo: enviar CSVs → ver o mês → revisar transações e corrigir categoria → olhar recorrentes e parcelas.

## Capabilities and Constraints

- Uma página única (decidido em 2026-12-09): upload, resumo do mês, gráficos, recorrentes e tabela de transações na mesma rolagem. Uma barra lateral serve só de âncora para pular entre as seções.
- Seletor de mês; dados mensais vêm de `/resumo`, `/transacoes`, `/recorrentes`; correção via `PATCH /transacoes/{id}`.
- Categorias fixas: Alimentação, Mercado, Transporte, Moradia, Contas e Serviços, Assinaturas, Saúde, Educação, Lazer, Compras, Transferências, Outros.
- Transferências e pagamento de fatura ficam fora do total de gastos.
- `services/api.ts` e `types.ts` devem continuar estáveis.
- Dependência nova só com aprovação do Henrique.
- Interface em português do Brasil, valores em reais.

## Brand Commitments

- Nome: Kivo (até 2026-12, "Organizador de Gastos").
- Direção visual: glassmorfismo com animações. Em 2026-12-09 o Henrique trocou os tons de verde por uma imagem de referência (dashboard de vidro azul-marinho com luz violeta) e pediu o design "exatamente" igual a ela, com a paleta dela.
- Conteúdo da referência trocado pelo equivalente do app (aprovado): KPIs com minigráfico, gastos por mês com 3M/6M/1A, últimas transações, categorias com barra, banner de importar, seletor de mês no card da lateral.

## Evidence on Hand

- Dados reais em `backend/data/gastos.db` (nunca commitar nem mostrar fora da máquina).
- Extratos falsos em `backend/data/exemplos/`.

## Product Principles

1. O total do mês e para onde ele foi vêm primeiro.
2. Corrigir uma categoria deve ser rápido e dar retorno imediato.
3. Números são legíveis antes de bonitos: contraste e alinhamento acima de efeito.
4. Nada de dinheiro contado duas vezes: o que é transferência fica visivelmente separado.

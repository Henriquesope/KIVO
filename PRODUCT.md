# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Uso pessoal: o próprio Henrique. Desde 2026-12 aceita mais de uma conta, só no computador dele. Desde 2026-12 é também projeto de portfólio de engenharia de IA: quem avalia vê a demo com dados falsos. Abre o app de vez em quando, sem rotina fixa, para importar extratos novos, corrigir categorias e ver para onde foi o dinheiro.

## Product Purpose

Importa extratos bancários em CSV (Nubank cartão, Nubank conta, Mercado Pago, Inter conta), classifica cada gasto por categoria (regras, scikit-learn e Gemini como reforço), detecta assinaturas, contas fixas e parcelas e mostra o resumo do mês. Também aponta gastos fora do padrão, explica a variação entre meses, prevê o próximo, simula cortes, responde perguntas em um chat com ferramentas MCP e avisa por Gmail. Sucesso é entender o mês em poucos segundos e corrigir uma categoria errada sem atrito.

## Operating Context

- Roda local: API FastAPI + SQLite em `backend/`, dashboard React + Vite em `frontend/`, no Windows.
- Uso esporádico: cada visita começa sem contexto do que mudou desde a última.
- Fluxo: enviar CSVs → ver o mês → revisar transações e corrigir categoria → olhar recorrentes e parcelas.

## Capabilities and Constraints

- Três telas principais (decidido em 2026-12, no lugar da página única): Resumo, Análises e Conversar. Quem trabalha por conta própria (perfil) vê uma quarta, Trabalho, com o que tem a receber. Antes delas, entrar ou criar conta e quatro perguntas opcionais de perfil; a tela Conta edita o perfil, troca a senha e apaga a conta.
- Perfil: renda (tipo e valor), limite mensal e objetivo. O objetivo escolhe o próximo passo mostrado no Resumo.
- Seletor de mês; dados mensais vêm de `/resumo`, `/transacoes`, `/recorrentes`, `/anomalias`, `/previsao` e `/variacao`; correção via `PATCH /transacoes/{id}`.
- Categorias fixas: Alimentação, Mercado, Transporte, Moradia, Contas e Serviços, Assinaturas, Saúde, Educação, Lazer, Compras, Transferências, Outros.
- Transferências e pagamento de fatura ficam fora do total de gastos.
- `services/api.ts` e `types.ts` devem continuar estáveis.
- Dependência nova só com aprovação do Henrique.
- Interface em português do Brasil, valores em reais.

## Brand Commitments

- Nome: Kivo (até 2026-12, "Organizador de Gastos").
- Direção visual: minimalista, com a sensação de um produto da Apple, pedida pelo Henrique em 2026-12. Detalhes em `DESIGN.md`. Substitui o vidro azul de 2026-12-09.

## Evidence on Hand

- Dados reais em `backend/data/gastos.db` e `backend/data/contas/` (nunca commitar nem mostrar fora da máquina).
- Extratos falsos em `backend/data/exemplos/` e 18 meses de demo em `backend/data/demo/` (gerados).

## Product Principles

1. O total do mês e para onde ele foi vêm primeiro.
2. Corrigir uma categoria deve ser rápido e dar retorno imediato.
3. Números são legíveis antes de bonitos: contraste e alinhamento acima de efeito.
4. Nada de dinheiro contado duas vezes: o que é transferência fica visivelmente separado.

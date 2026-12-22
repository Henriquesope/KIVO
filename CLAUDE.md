# Kivo

App que importa extratos bancários em CSV, classifica cada gasto por categoria, detecta assinaturas e gastos fora do padrão, prevê o próximo mês, responde perguntas num chat com ferramentas MCP e avisa por Gmail. Tem contas com login e perfil, só para uso local. Instalação e arquitetura no `README.md`; visual no `DESIGN.md`.

Documentação completa e timeline: https://claude.ai/artifact/F3t3Zk1qXzKqkQoLkpT6FZ

## Como trabalhamos

- O Henrique define o que cada etapa faz e os critérios de pronto. O Claude escreve o código. O Henrique revisa e decide o que entra.
- **Uma etapa por vez.** Não adiante etapas futuras nem crie arquivos que a etapa atual não pediu.
- Antes de implementar, mostre um plano curto (arquivos, funções, decisões). Espere aprovação.
- Ao terminar, explique em português o que foi feito, as decisões tomadas e como testar. Aponte qualquer ponto em que você ficou em dúvida.
- Pergunte antes de adicionar uma dependência nova.
- Commits pequenos, com mensagem em português (`feat: leitor do extrato Nubank`).

## Ambiente

- Windows, PowerShell. Use comandos compatíveis (ex.: `.venv\Scripts\Activate.ps1`, `python`, não `python3`).
- Python 3.12+ com venv em `backend/.venv`.
- Node LTS para o front-end.

## Stack

- **Back-end (`backend/`):** Python, pandas, scikit-learn, FastAPI + Uvicorn, SQLite, pytest.
- **Front-end (`frontend/`):** React + Vite + TypeScript, Tailwind CSS. Gráficos em HTML e CSS, sem biblioteca.
- **IA:** Gemini (`google-genai`), opcional: reforço na classificação e motor do chat. Ferramentas por MCP (`mcp`). Sem LangChain.
- **Gmail:** `google-api-python-client` e `google-auth-oauthlib`, só com permissão de envio.

## Estrutura

```
backend/
  data/raw/            # extratos reais (NUNCA commitar)
  data/exemplos/       # extratos falsos para teste (pode commitar)
  data/contas/         # contas.db e uma pasta por conta (fora do Git)
  data/demo/           # gerado por src/gerar_demo.py (fora do Git)
  data/rotulados.csv   # categorias corrigidas, usadas no treino
  avaliacao/           # perguntas com gabarito para o chat: python -m avaliacao.rodar (usa o Gemini)
  src/dominio/         # regras, analise, anomalias, previsao, variacao, simulacao, privacidade, perfil, recebimentos: só pandas
  src/dados/           # leitor.py (CSV), banco.py (SQLite), contas.py (contas e sessões), recebimentos.py, gmail.py (envio)
  src/ia/              # modelo.py (scikit-learn), gemini.py, classificador.py (junta os três), frase.py (lê o trabalho escrito em texto)
  src/servicos/        # financas.py, avisos.py, contas.py, recebimentos.py: usados pelas rotas e pelos servidores MCP
  src/mcp_financas/    # 9 ferramentas só de leitura: python -m src.mcp_financas
  src/mcp_gmail/       # mostrar e enviar o aviso: python -m src.mcp_gmail
  src/agente/          # loop do chat com Gemini
  src/rotas/           # rotas da API por assunto
  src/esquemas.py      # formatos de resposta da API
  src/config.py        # caminhos e cliente do Gemini; config_demo() isola a demo
  src/relatorio.py     # relatório no terminal: python -m src.relatorio PASTA
  src/redefinir_senha.py  # senha esquecida: python -m src.redefinir_senha EMAIL
  src/gerar_demo.py    # dados falsos: python -m src.gerar_demo
  api.py               # cria o app
  tests/
frontend/src/
  App.tsx              # decide entre entrar, perfil e Kivo.tsx (o app com conta aberta)
  telas/               # Entrar, BoasVindas, Resumo, Analises, Trabalho, Conversar, Conta
  components/ hooks/ services/
```

Dependências entre camadas: `rotas` → `agente` → `mcp_*` → `servicos` → `dados` → `dominio`; as rotas também usam `servicos`, `ia` e `dados` direto. O `ia` também usa o leitor de `dados` para treinar. O `dominio` não importa nenhuma das outras.

**Contas:** cada conta tem o próprio banco em `data/contas/ID/`. Rota de dados recebe `ConfigApp` (`rotas/comum.py`), que exige login e já aponta para a pasta da conta; `ConfigGeral` é só das rotas de conta. Fora do navegador, `KIVO_CONTA` escolhe a conta (MCP). O front fala com a API por `/api` (proxy do Vite). Para testar sem tocar nos dados reais, rode com `KIVO_DADOS=PASTA`.

**Demo:** `python -m src.gerar_demo` e depois `uvicorn api:app --env-file demo.env`, dentro de `backend/`. Usa um banco próprio, entra sem login e não chama o Gemini para classificar; o chat funciona se houver chave no `.env`.

## Formato padrão (saída do leitor)

| coluna | tipo | observação |
| --- | --- | --- |
| data | datetime | |
| descricao | str | texto do banco; na Nubank conta e no Inter conta, rótulo curto + nome (`Pix enviado - FULANO`) |
| valor | float | sempre positivo |
| tipo | str | `saida` ou `entrada` |
| banco | str | `nubank_cartao`, `nubank_conta`, `mercadopago`, `inter_conta` |
| categoria | str | preenchida a partir da etapa 2 |
| parcela_atual | Int64 | adicionada na etapa 2; vazia se não for parcela |
| parcela_total | Int64 | adicionada na etapa 2; vazia se não for parcela |

## Formatos dos bancos (pegadinhas)

- **Nubank cartão:** `date,title,amount`, data ISO (`2026-11-05`). Compra vem **positiva**; pagamento e estorno vêm **negativos**.
- **Nubank conta:** `Data,Valor,Identificador,Descrição`, data `dd/mm/aaaa`, valor com ponto decimal. Gasto vem **negativo**. A descrição tem prefixo (`Compra no débito - `, `Pagamento de boleto efetuado - `, `Transferência enviada pelo Pix - NOME - CPF mascarado - BANCO...`): trocar o prefixo por um rótulo curto (`Pix enviado`, `Pix recebido`, `Débito`, `Boleto`) e manter só o nome do estabelecimento ou pessoa, sem CPF nem dados bancários.
- **Mercado Pago:** separador `;`, data `dd-mm-aaaa`, valor brasileiro (`1.234,56`). O arquivo começa com um bloco de saldo (`INITIAL_BALANCE;...`), uma linha vazia e só depois o cabeçalho real (`RELEASE_DATE;TRANSACTION_TYPE;REFERENCE_ID;TRANSACTION_NET_AMOUNT;PARTIAL_BALANCE`). **Formato aproximado:** confirmar com um export real antes de fechar o leitor.
- **Inter conta** (confirmado com export real): separador `;`, data `dd/mm/aaaa`, valor brasileiro (`1.234,56`), gasto vem **negativo**, lançamentos do mais novo para o mais antigo. O arquivo começa com título (` Extrato Conta Corrente `), número da conta, período, saldo e uma linha vazia; o cabeçalho real é `Data Lançamento;Histórico;Descrição;Valor;Saldo`. O tipo vem em `Histórico` (`Compra no débito`, `Pix enviado `, `Pix recebido `, com espaço sobrando) e o nome em `Descrição`, com vários espaços no meio: juntar como `Débito - NOME` / `Pix enviado - NOME` e tirar os espaços extras. Exemplo falso em `data/exemplos/inter/` (subpasta, fora do `ler_varios` dos exemplos).
- Detectar o banco pelo cabeçalho, não pelo nome do arquivo.

## Regras de negócio

- "Pagamento de fatura" (conta) e "Pagamento recebido" (cartão) são o mesmo dinheiro: categoria `Transferências` e fora do total de gastos, senão conta duas vezes.
- A receber (`recebimentos`) é dinheiro combinado, não na conta: nunca entra no total de gastos. Combinado só o mês, atrasa quando o mês acaba. Baixa por depósito só com a confirmação da pessoa.
- Parcelas (`Parcela 3/10`): extrair parcela atual e total antes de normalizar a descrição.
- Estorno reduz o gasto da categoria original.
- Categorias: Alimentação, Mercado, Transporte, Moradia, Contas e Serviços, Assinaturas, Saúde, Educação, Lazer, Compras, Transferências, Outros.

## Qualidade

- Toda função de leitura e análise tem teste em `backend/tests/` usando os extratos de `data/exemplos/`.
- Rode `pytest` antes de dizer que a etapa terminou.
- Rota nova de dados exige login: `test_contas.py` percorre todas e falha se uma esquecer.
- O chat nunca ganha ferramenta que escreve ou envia (lista `PERMITIDAS` em `src/agente/agente.py`). Nomes de pessoas passam por `Mascara` antes de ir ao Gemini.
- Mudou o agente ou uma ferramenta: rode também `python -m avaliacao.rodar`.
- Nada de chave de API no código: usar `.env` (no `.gitignore`).

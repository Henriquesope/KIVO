# Kivo

A Kivo lê extratos bancários em CSV, classifica os gastos e responde perguntas sobre eles. Ela aponta o que fugiu do normal, explica por que um mês mudou, prevê o próximo e pode avisar por e-mail. Roda no seu computador.

![Tela Resumo com dados de demonstração](docs/resumo.png)

## O que ela faz

- **Importa e classifica** extratos do Nubank (cartão e conta), Mercado Pago e Inter: regras primeiro, depois um modelo do scikit-learn, e o Gemini só para o que sobrar.
- **Aponta o que é estranho:** cobrança repetida, compra muito acima do comum, categoria acima do normal, assinatura reajustada ou nova.
- **Explica a variação** entre dois meses, separando "comprou mais vezes" de "pagou mais caro".
- **Prevê o próximo mês** com margem de erro, medida em meses passados.
- **Simula cortes** e cancelamentos.
- **Controla o que você tem a receber:** escreva "fiz um site e vou receber 1500 mês que vem", confira os campos e salve. Quando o depósito aparece no extrato, a Kivo pergunta se é o pagamento.
- **Conversa:** um agente com Gemini escolhe ferramentas MCP e mostra quais consultou.
- **Avisa pelo Gmail** se o mês ficou acima ou dentro do esperado.
- **Tem contas com perfil:** cada pessoa vê só os próprios dados. Renda, limite e objetivo mudam o Resumo e o foco do chat.

![Tela Análises com dados de demonstração](docs/analises.png)

![Tela Trabalho com dados de demonstração](docs/trabalho.png)

## Testar com dados falsos

A demonstração cria 18 meses de uma pessoa fictícia, em um banco separado. Precisa de Python 3.12+ e Node LTS. No PowerShell, dentro de `backend/`:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m src.gerar_demo
uvicorn api:app --env-file demo.env
```

Em outro terminal, dentro de `frontend/`:

```powershell
npm install
npm run dev
```

Abra `http://localhost:5173`. Para ligar o chat, copie `backend/.env.example` para `backend/.env` e preencha `GEMINI_API_KEY`. Para usar os seus extratos, suba a API sem `--env-file demo.env` e crie sua conta. A demo entra direto em uma conta fictícia.

## Arquitetura

```
React ── API FastAPI ──┬── agente (Gemini) ── servidores MCP ──┐
                       │                                       │
Claude Desktop ────────┼───────────────────── servidores MCP ──┤
                       │                                       │
                       └────────────── serviços ───────────────┴── domínio (pandas) · dados (SQLite, Gmail)
```

- `src/dominio/`: as contas. Só pandas, sem banco, rede ou IA.
- `src/servicos/`: junta dados e domínio. As rotas da API e as ferramentas MCP usam as mesmas funções, então a tela e o chat mostram o mesmo número.
- `src/mcp_financas/`: 9 ferramentas, só de leitura.
- `src/mcp_gmail/`: 2 ferramentas, mostrar e enviar o aviso.
- `src/agente/`: o loop do agente, sem framework.

### Decisões

- **O modelo não faz conta.** Os números vêm do pandas; ele escolhe a ferramenta e escreve a resposta.
- **Todo valor da resposta é conferido.** A avaliação pegou o modelo escrevendo R$ 949,55 onde a ferramenta dizia R$ 949,50. Desde então, o chat compara cada valor em reais com o que as ferramentas devolveram e avisa na tela quando algum não bate.
- **O chat só lê.** O agente trabalha com uma lista de ferramentas permitidas, e enviar e-mail não está nela. No servidor do Gmail, texto e destinatário não são parâmetros.
- **Descrição de extrato é dado, não ordem.** Qualquer pessoa pode escrever o que quiser em um Pix. A avaliação inclui um lançamento com uma instrução maliciosa.
- **Nomes de pessoas em Pix viram apelidos** antes de ir para o Gemini e voltam ao normal na resposta. O resto da descrição, como o nome da loja, vai como está.
- **Limite de 6 passos** por pergunta.
- **A receber não é dinheiro na conta.** Trabalhos combinados ficam separados e nunca mudam o total de gastos. O Gemini só preenche os campos, e só a pessoa salva ou dá baixa. A frase vai para ele como foi escrita, com o nome do cliente, e a tela avisa antes. No chat, os clientes viram apelidos.
- **Um banco por conta.** Os dados de cada conta ficam em uma pasta própria, e a API entrega aos serviços e ao chat só os caminhos da conta logada. Não há um filtro por usuário que uma consulta possa esquecer. Um teste percorre todas as rotas e falha se uma nova não exigir login.

## Contas

- A senha é guardada só como hash (`scrypt`), e cinco erros em 15 minutos bloqueiam novas tentativas.
- A sessão dura 30 dias, em um cookie que o JavaScript não lê. Alterações vindas de outros sites são recusadas, e a API só responde a `localhost` e `127.0.0.1`, o que barra sites que apontam o próprio domínio para o seu computador (DNS rebinding).
- **Vindo de uma versão sem contas:** a primeira conta criada recebe uma cópia dos extratos, correções e modelo. Os arquivos originais ficam em `backend/data/`.
- **Limite:** isso separa pessoas dentro do app, não protege os arquivos. Quem usa o mesmo usuário do Windows consegue abrir `backend/data/`, que não é criptografada.
- **Só para uso local.** Publicar na internet pediria HTTPS, recuperação de senha por e-mail e cuidados com a LGPD.

Para trocar uma senha esquecida, dentro de `backend/`:

```powershell
python -m src.redefinir_senha voce@exemplo.com
```

O modelo de classificação também é de cada conta. Para treinar com as suas correções:

```powershell
python -m src.ia.modelo treinar --conta voce@exemplo.com
```

## Avaliação

São 21 perguntas com gabarito calculado pelo próprio código, sobre os dados da demo. Ela mede se a resposta traz o valor certo, se a ferramenta foi adequada e se todo valor citado veio de uma ferramenta.

| Medida | Resultado |
| --- | --- |
| Resposta certa | 21 de 21 |
| Ferramenta certa | 21 de 21 |
| Só valores vindos das ferramentas | 19 de 19 |
| Tempo mediano / pior | 5.5 s / 9.8 s |
| Tokens por pergunta (entrada / saída) | 3631 / 152 |
| Custo de mil perguntas no plano pago | US$ 1.47 |

O detalhe de cada caso está em [resultado.md](backend/avaliacao/resultado.md). É a última de sete rodadas completas, com `gemini-3.5-flash-lite` em 22/12/2026, e as anteriores não foram todas limpas. Na sexta, o chat inventou o preço de uma assinatura sem consultar nada, e o relatório escondia isso, porque só conferia respostas que usaram ferramentas. A instrução do agente e a medida foram corrigidas. O modelo ainda pode copiar um centavo errado: aconteceu em uma repetição, e nesse caso o chat avisa na tela. Os dados são falsos e as perguntas foram escritas junto com o sistema: serve para notar quando algo piora, não para prever o acerto no uso real.

Os alertas têm um teste à parte. Em 6 pessoas fictícias que não foram usadas para ajustar as regras, ele encontrou as 30 anomalias plantadas e deu 2 alarmes falsos em 108 meses.

```powershell
python -m avaliacao.rodar
```

## Usar no Claude Desktop

Em `claude_desktop_config.json`, troque `C:\\caminho` pela pasta do projeto:

```json
{
  "mcpServers": {
    "kivo-financas": {
      "command": "C:\\caminho\\backend\\.venv\\Scripts\\python.exe",
      "args": ["-m", "src.mcp_financas"],
      "env": { "PYTHONPATH": "C:\\caminho\\backend", "KIVO_DEMO": "1" }
    }
  }
}
```

Com `KIVO_DEMO` ele lê os dados falsos. Para ler os seus, troque essa linha por `"KIVO_CONTA": "voce@exemplo.com"`. O que as ferramentas devolverem vai para o Claude. O servidor `src.mcp_gmail` se configura do mesmo jeito.

## Ligar o aviso por e-mail

1. No [Google Cloud](https://console.cloud.google.com/), crie um projeto e ative a **Gmail API**.
2. Configure a tela de consentimento OAuth e adicione seu e-mail como usuário de teste.
3. Crie uma credencial OAuth do tipo **App para computador** e salve o arquivo baixado como `backend/data/credenciais_gmail.json`.
4. Em `backend/.env`, preencha `KIVO_EMAIL` com o mesmo e-mail da sua conta na Kivo. Só essa conta recebe avisos. O limite mensal fica no seu perfil: sem ele, a Kivo compara com o seu histórico e precisa de 4 meses anteriores.
5. Dentro de `backend/`, autorize no navegador:

```powershell
python -m src.dados.gmail
```

A permissão pedida é só a de envio. Depois disso, cada importação confere o mês mais recente, e a mesma situação não gera dois avisos. A credencial e o token ficam fora do Git.

## Testes

```powershell
pytest
```

```powershell
npm test
```

O primeiro roda em `backend/` e o segundo em `frontend/`. Nenhum dos dois chama o Gemini ou o Gmail.

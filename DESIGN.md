# Design da Kivo

Aplicativo de uso (não página de venda): claro, neutro e silencioso, para o número aparecer. Referência: a sensação dos aplicativos da Apple. Substitui o vidro azul de 2026-12-09. Os valores vivem em `frontend/src/index.css`.

## Cor

- Fundo cinza muito claro (`fundo`), folha branca (`folha`), controles em `suave`. O modo escuro segue o sistema.
- Um destaque só, azul: ação, seleção e o mês em foco. Nunca decoração.
- Nos gráficos, cinza é contexto e azul é foco. Laranja (`aumento`) aparece só na variação entre meses, onde azul é queda.
- Estado (`acima`, `dentro`, `critico`) sempre com ícone e texto junto.

## Tipo

- Fonte do sistema, uma família. Tamanhos fixos; o total do mês é o maior elemento da tela.
- Algarismos de largura igual em tudo.

## Forma

- Seções separadas por espaço, não por cartões. Folha branca só para alertas, importação e a prévia do e-mail.
- Raio de 16 px nas folhas e pílula nos controles. Sem sombra e sem degradê.
- Alvos de toque principais com 44 px.

## Movimento

- De 150 a 300 ms, só para mostrar mudança de estado. Tudo desliga com movimento reduzido.

## Telas

- **Resumo:** quanto foi, se é normal, para onde foi, transações.
- **Análises:** o que fugiu, por que mudou, próximo mês, dia a dia, simulação, recorrentes, aviso.
- **Trabalho** (só para quem trabalha por conta própria): total a receber, depósito para confirmar, novo trabalho, próximo mês, em aberto, recebidos.
- **Conversar:** pergunta, ferramentas consultadas, resposta.

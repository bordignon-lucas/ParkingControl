# ParkingControl — Controle de Estacionamento

O **ParkingControl** é um sistema web desenvolvido com **Python, Flask e SQLite** para controlar veículos, vagas e permanências em um estacionamento.

## Tecnologias utilizadas

- **Python e Flask:** lógica do sistema e páginas web.
- **SQLite:** armazenamento dos dados.
- **HTML, CSS e JavaScript:** interface e validação dos formulários.
- **Bootstrap:** componentes visuais carregados por CDN.

## Funcionalidades

- Cadastrar, consultar, editar e excluir veículos e vagas quando não possuem histórico.
- Registrar a entrada de veículos em vagas disponíveis.
- Registrar a saída e calcular automaticamente a cobrança.
- Consultar vagas livres e ocupadas, veículos estacionados e histórico de permanências.
- Impedir entradas duplicadas e preservar o histórico de veículos e vagas.

A cobrança é de **R$ 5,00 por hora iniciada**, com valor mínimo de R$ 5,00.

## Requisitos

- Python 3.10 ou superior.
- Conexão com a internet para carregar o Bootstrap via CDN. A lógica do sistema funciona sem ele, mas a aparência pode mudar.

## Como instalar e executar no Windows

Abra o terminal PowerShell na pasta do projeto e execute os comandos abaixo, um por vez:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m flask --app app init-db
.\.venv\Scripts\python.exe -m flask --app app run --debug
```

Depois, abra **http://127.0.0.1:5000** ou **http://localhost:5000** no navegador.

O comando `init-db` cria as tabelas do SQLite. Para iniciar o sistema novamente, basta executar o último comando; não é necessário inicializar o banco todas as vezes.

## Como utilizar

1. Cadastre as vagas do estacionamento.
2. Cadastre um veículo.
3. Registre a entrada, selecionando o veículo e uma vaga livre.
4. Registre a saída no painel para calcular a cobrança e liberar a vaga.
5. Consulte os registros na página de histórico.

## Testes automatizados

Em outro terminal, na pasta do projeto, execute:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Os testes usam bancos de dados temporários, sem alterar os cadastros do banco local.

## Observações

O projeto é acadêmico e foi desenvolvido para **execução local**. Não possui login, processamento de pagamentos ou emissão fiscal. Para disponibilizá-lo na internet, seriam necessárias medidas adicionais de segurança, incluindo autenticação e proteção CSRF.

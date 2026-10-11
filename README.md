# ParkingControl — Controle de Estacionamento

Sistema web acadêmico em **Python + Flask + SQLite**, com cadastro de veículos e vagas, entrada e saída de veículos, cálculo de cobrança e histórico.

## Requisitos
- Python 3.10 ou superior
- Internet apenas para carregar o CSS/JS do Bootstrap via CDN (a lógica funciona sem CDN)

## Instalação no Windows (PowerShell)
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m flask --app app init-db
python -m flask --app app run --debug
```
Acesse **http://127.0.0.1:5000**.

Se o PowerShell bloquear a ativação, utilize os executáveis diretamente:
```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m flask --app app init-db
.\.venv\Scripts\python.exe -m flask --app app run --debug
```

## Primeiro uso
1. Cadastre uma ou mais vagas.
2. Cadastre um veículo.
3. Registre a entrada selecionando veículo e vaga.
4. No painel, registre a saída e verifique o valor cobrado.
5. Consulte o histórico.

## Cobrança
R$ 5,00 por **hora iniciada**, mínimo de uma hora. Valor armazenado em centavos para evitar erros de ponto flutuante.

## Testes
```powershell
python -m unittest discover -s tests -v
```

## Regras e limitações
- Uma placa por veículo; uma entrada ativa por veículo e por vaga, garantidas também por índices únicos no SQLite.
- Cadastros com histórico não são apagados, preservando a integridade das permanências.
- Sistema demonstrativo **sem login, pagamentos reais ou emissão fiscal**. Não hospede publicamente sem implementar autenticação, CSRF e outras medidas de segurança.
- Interface usa Bootstrap via CDN.

## Publicação no GitHub
```bash
git init
git add .
git commit -m "feat: primeira versao do ParkingControl"
git branch -M main
git remote add origin https://github.com/SEU-USUARIO/parking-control.git
git push -u origin main
git tag v1.0.0
git push origin v1.0.0
```

## Documentação
- `docs/DOCUMENTACAO.md`: relatório acadêmico com requisitos, descrição e referências.
- `docs/diagramas/`: diagramas Mermaid, que podem ser visualizados no GitHub ou https://mermaid.live.
- `docs/ROTEIROS_DEFESA.md`: dois roteiros de até 10 minutos.

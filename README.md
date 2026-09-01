# TCC — Sistema de Controle de Acesso com Verificação de EPIs

Projeto de TCC desenvolvido para realizar **controle de acesso de colaboradores** utilizando:

- QR Code no crachá;
- PostgreSQL para cadastro e histórico;
- câmera/webcam para leitura do QR Code;
- visão computacional com YOLO para verificação de EPIs;
- Flask para aplicação web e dashboard;
- MQTT + ESP32 para sinalização e acionamentos físicos.

> Estado atual: a base de banco de dados, cartões de acesso, geração/leitura de QR Code e registros de acesso está implementada. O frontend Flask já lista colaboradores reais e permite cadastrar Nome, Setor e Função pelo modal "+ Novo colaborador".

---

## 1. Tecnologias utilizadas

- **Python 3.10.x**
  - Recomendado para padronização: **Python 3.10.11**
- **PostgreSQL 18**
- Flask
- OpenCV
- Ultralytics YOLO
- psycopg2
- python-dotenv
- qrcode / Pillow
- paho-mqtt
- HTML
- CSS
- JavaScript
- ESP32
- MQTT

O projeto utiliza **SQL diretamente com PostgreSQL**, sem Prisma, SQLAlchemy ou outro ORM.

---

## 2. Estrutura principal do projeto

```text
TCC_Controle_EPI/
│
├── arduino/
│   └── .gitkeep
│
├── backend/
│   ├── app/
│   │   ├── banco.py
│   │   ├── cadastro_colaborador.py
│   │   ├── gerador_qrcode.py
│   │   ├── leitor_qrcode.py
│   │   └── web.py
│   │
│   ├── database/
│   │   └── controle_epi.sql
│   │
│   ├── models/
│   │   └── .gitkeep
│   │
│   └── tests/
│       ├── teste_banco.py
│       ├── teste_cadastro_com_qrcode.py
│       ├── teste_camera.py
│       ├── teste_colaborador.py
│       ├── teste_funcoes_colaborador.py
│       ├── teste_gerador_qrcode.py
│       ├── teste_leitor_qrcode.py
│       ├── teste_qrcode_banco_camera.py
│       ├── teste_qrcode_camera.py
│       ├── teste_qrcode_imagem.py
│       ├── teste_registro_acesso.py
│       ├── teste_tabelas.py
│       ├── teste_cartao_acesso.py
│       └── teste_paginas.py
│
├── frontend/
│   ├── static/
│   │   ├── css/
│   │   │   └── style.css
│   │   └── js/
│   │       └── dashboard.js
│   │
│   └── templates/
│       ├── acessos.html
│       ├── base.html
│       ├── colaboradores.html
│       └── dashboard.html
│
├── integration_tests/
│   └── teste_fluxo_completo.py
│
├── relatorios/
│   └── .gitkeep
│
├── storage/
│   └── qrcodes/
│       └── .gitkeep
│
├── .gitignore
├── .env.example
├── executar.py
├── README.md
└── requirements.txt
```

---

# 3. Pré-requisitos

Antes de executar o projeto, instale:

1. **Python 3.10.x**
2. **PostgreSQL 18**
3. VS Code ou outro editor de sua preferência
4. Uma webcam funcionando no computador

Para conferir o Python:

```powershell
py -3.10 --version
```

Exemplo esperado:

```text
Python 3.10.11
```

Para conferir o PostgreSQL pelo terminal:

```powershell
psql --version
```

---

# 4. Abrir o projeto

Abra o terminal na pasta raiz do projeto.

Exemplo:

```powershell
cd C:\TCC_Controle_EPI
```

Todos os comandos deste README devem ser executados a partir da **raiz do projeto**, salvo quando indicado o contrário.

---

# 5. Criar o ambiente virtual Python

Na raiz:

```powershell
py -3.10 -m venv venv
```

Ative o ambiente virtual:

```powershell
.\venv\Scripts\Activate.ps1
```

Quando estiver ativo, o terminal deverá mostrar algo semelhante a:

```text
(venv) PS C:\TCC_Controle_EPI>
```

Se o PowerShell bloquear a ativação, execute:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Depois:

```powershell
.\venv\Scripts\Activate.ps1
```

---

# 6. Instalar as dependências

Com o `venv` ativado:

```powershell
python -m pip install --upgrade pip
```

Depois:

```powershell
pip install -r requirements.txt
```

---

# 7. Criar o banco PostgreSQL

O banco local utilizado pelo projeto se chama:

```text
controle_epi
```

## Opção A — pgAdmin

1. Abra o **pgAdmin**.
2. Conecte no PostgreSQL local.
3. Clique com o botão direito em **Databases**.
4. Selecione **Create > Database**.
5. No campo de nome coloque:

```text
controle_epi
```

6. Salve.

Depois abra o **Query Tool** conectado ao banco `controle_epi`.

Abra o arquivo:

```text
backend/database/controle_epi.sql
```

Execute o conteúdo do arquivo para criar as tabelas e demais estruturas do projeto.

---

## Opção B — terminal com psql

Entre no PostgreSQL:

```powershell
psql -U postgres
```

Crie o banco:

```sql
CREATE DATABASE controle_epi;
```

Saia:

```sql
\q
```

Depois execute o arquivo SQL no banco:

```powershell
psql -U postgres -d controle_epi -f backend/database/controle_epi.sql
```

---

# 8. Criar o arquivo `.env`

Na raiz do projeto, copie o arquivo de exemplo:

```powershell
Copy-Item .env.example .env
```

O arquivo criado terá esta estrutura:

```text
.env
```

Estrutura:

```env
DB_MODE=local

DATABASE_URL_LOCAL=postgresql://postgres:SUA_SENHA@localhost:5432/controle_epi
DATABASE_URL_NEON=

CAMERA_INDEX=0
```

Troque:

```text
SUA_SENHA
```

pela senha definida para o usuário `postgres` durante a instalação do PostgreSQL.

Exemplo:

```env
DATABASE_URL_LOCAL=postgresql://postgres:minha_senha@localhost:5432/controle_epi
```

> O arquivo `.env` não deve ser enviado para o GitHub.

---

# 9. Como funciona o modo do banco

O projeto foi preparado para permitir desenvolvimento local e futura migração para Neon.

Para usar PostgreSQL local:

```env
DB_MODE=local
```

A aplicação utiliza:

```env
DATABASE_URL_LOCAL
```

No futuro, quando o banco estiver no Neon, será possível preencher:

```env
DATABASE_URL_NEON=
```

e alterar o modo conforme a lógica implementada em `backend/app/banco.py`.

---

# 10. Testar a conexão com o banco

Antes de iniciar o sistema completo, execute:

```powershell
python -m backend.tests.teste_banco
```

Depois:

```powershell
python -m backend.tests.teste_tabelas
```

Se ambos funcionarem, o Python está conseguindo acessar o PostgreSQL corretamente.

---

# 11. Testar os colaboradores

Execute:

```powershell
python -m backend.tests.teste_colaborador
```

Depois:

```powershell
python -m backend.tests.teste_funcoes_colaborador
```

Para testar o cadastro junto com a geração do QR Code:

```powershell
python -m backend.tests.teste_cadastro_com_qrcode
```

---

# 12. Testar geração e leitura de QR Code

Gerador:

```powershell
python -m backend.tests.teste_gerador_qrcode
```

Leitor:

```powershell
python -m backend.tests.teste_leitor_qrcode
```

Leitura a partir de uma imagem:

```powershell
python -m backend.tests.teste_qrcode_imagem
```

Os QR Codes gerados pelo sistema ficam em:

```text
storage/qrcodes/
```

---

# 13. Testar a câmera

Primeiro teste somente a abertura da webcam:

```powershell
python -m backend.tests.teste_camera
```

Se a câmera errada abrir, altere no `.env`:

```env
CAMERA_INDEX=0
```

para:

```env
CAMERA_INDEX=1
```

ou outro índice disponível.

Depois teste a leitura do QR pela câmera:

```powershell
python -m backend.tests.teste_qrcode_camera
```

---

# 14. Testar QR Code + banco + câmera

Depois que banco, QR e webcam estiverem funcionando individualmente:

```powershell
python -m backend.tests.teste_qrcode_banco_camera
```

Esse teste verifica a integração entre:

```text
QR Code
   ↓
Webcam
   ↓
Leitura do código
   ↓
PostgreSQL
   ↓
Identificação do colaborador
```

---

# 15. Testar registro de acesso

Execute:

```powershell
python -m backend.tests.teste_registro_acesso
```

Esse teste valida o armazenamento dos registros de entrada/saída ou das tentativas de acesso no banco.

---

# 16. Testar as páginas web

Execute:

```powershell
python -m backend.tests.teste_paginas
```

Esse teste valida as páginas, a listagem de colaboradores e o envio do formulário do modal sem inserir dados reais no PostgreSQL.

---

# 17. Teste de integração completo

Quando os testes individuais estiverem funcionando:

```powershell
python -m integration_tests.teste_fluxo_completo
```

Esse teste deve validar o máximo possível do fluxo integrado do projeto.

---

# 18. Executar o sistema

Na raiz do projeto:

```powershell
python executar.py
```

O `executar.py` é o ponto principal de inicialização do projeto.

Quando o servidor Flask iniciar, o terminal deverá informar o endereço local da aplicação, normalmente semelhante a:

```text
http://127.0.0.1:5000
```

Abra esse endereço no navegador.

---

# 19. Ordem recomendada para configurar em outro computador

Ao copiar ou clonar o projeto em outro PC, siga esta ordem:

```text
1. Instalar Python 3.10.x
        ↓
2. Instalar PostgreSQL 18
        ↓
3. Criar o banco controle_epi
        ↓
4. Executar backend/database/controle_epi.sql
        ↓
5. Abrir a pasta TCC_Controle_EPI
        ↓
6. Criar o venv com Python 3.10
        ↓
7. Ativar o venv
        ↓
8. pip install -r requirements.txt
        ↓
9. Criar e configurar o .env
        ↓
10. python -m backend.tests.teste_banco
        ↓
11. python -m backend.tests.teste_tabelas
        ↓
12. Testar QR Code e câmera
        ↓
13. Executar os demais testes
        ↓
14. python -m integration_tests.teste_fluxo_completo
        ↓
15. python executar.py
```

---

# 20. Comandos rápidos

## Entrar na pasta

```powershell
cd C:\TCC_Controle_EPI
```

## Ativar ambiente virtual

```powershell
.\venv\Scripts\Activate.ps1
```

## Instalar dependências

```powershell
pip install -r requirements.txt
```

## Testar banco

```powershell
python -m backend.tests.teste_banco
```

## Testar tabelas

```powershell
python -m backend.tests.teste_tabelas
```

## Testar câmera

```powershell
python -m backend.tests.teste_camera
```

## Testar fluxo completo

```powershell
python -m integration_tests.teste_fluxo_completo
```

## Rodar aplicação

```powershell
python executar.py
```

---

# 21. Problemas comuns

## Python incorreto

Confira:

```powershell
py -3.10 --version
```

O projeto deve ser executado com **Python 3.10.x**.

---

## `ModuleNotFoundError`

Verifique se o ambiente virtual está ativo:

```powershell
.\venv\Scripts\Activate.ps1
```

Depois:

```powershell
pip install -r requirements.txt
```

---

## Erro ao conectar no PostgreSQL

Confira:

1. PostgreSQL está iniciado;
2. banco `controle_epi` existe;
3. usuário está correto;
4. senha do `.env` está correta;
5. porta é `5432`;
6. `DB_MODE=local`.

Exemplo:

```env
DATABASE_URL_LOCAL=postgresql://postgres:SUA_SENHA@localhost:5432/controle_epi
```

---

## Câmera não abre

Teste:

```powershell
python -m backend.tests.teste_camera
```

Depois altere:

```env
CAMERA_INDEX=0
```

para:

```env
CAMERA_INDEX=1
```

caso exista mais de uma câmera conectada.

Também feche programas que possam estar utilizando a webcam.

---

## QR Code não encontrado

Confira se a pasta existe:

```text
storage/qrcodes/
```

E execute:

```powershell
python -m backend.tests.teste_gerador_qrcode
```

---

# 22. Git e arquivos que não devem ser enviados

Não envie para o GitHub:

```text
.env
venv/
__pycache__/
*.pyc
storage/qrcodes/*.png
```

Modelos grandes do YOLO (`*.pt`) também podem ser ignorados conforme a estratégia definida para o repositório.

---

# 23. Fluxo previsto do sistema

```text
Colaborador apresenta QR Code
              ↓
      Câmera lê o QR Code
              ↓
   Sistema consulta PostgreSQL
              ↓
      Colaborador é válido?
          ↓             ↓
        NÃO             SIM
          ↓              ↓
      Acesso negado   Verificação de EPIs
                           ↓
                       YOLO detecta
                    capacete + óculos
                       ↓           ↓
                     NÃO           SIM
                       ↓            ↓
                 Acesso negado   Acesso liberado
                                      ↓
                              Registro no banco
                                      ↓
                              MQTT / ESP32
                                      ↓
                         LEDs / servo / sinalização
```

---

# 24. Estado do desenvolvimento

Já trabalhado/validado:

- PostgreSQL local;
- conexão Python → PostgreSQL;
- tabelas do sistema;
- matrícula automática de colaboradores;
- separação entre colaborador e cartão de acesso;
- cadastro de colaboradores com cartão válido;
- cancelamento e substituição de cartão perdido;
- geração de QR Code;
- leitura de QR Code por imagem;
- leitura do QR Code utilizando webcam;
- validação de colaborador pelo QR Code;
- integração QR Code + câmera + banco;
- registro de acesso;
- frontend Flask conectado à listagem de colaboradores;
- cadastro pelo modal "+ Novo colaborador";
- organização dos testes.

Próximas etapas principais:

- visualizar o QR Code pelo frontend;
- invalidar e emitir cartões pelo frontend;
- exibir acessos e indicadores reais no dashboard;
- integração do YOLO;
- detecção de capacete e óculos;
- regra definitiva de liberação/negação;
- integração completa com dashboard;
- MQTT;
- ESP32;
- LEDs e servo;
- migração futura do PostgreSQL local para Neon.

---

## Projeto acadêmico

**TCC — Tecnologia em Automação Industrial**  
**SENAI Mariano Ferraz**

Sistema de Controle de Acesso com Verificação de EPIs por Visão Computacional e IoT.

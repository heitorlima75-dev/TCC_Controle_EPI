# Controle de Acesso com Verificação de EPIs

Sistema desenvolvido como Trabalho de Conclusão de Curso no SENAI, voltado ao controle de acesso em ambientes industriais.

O sistema identifica o colaborador por QR Code, valida seu cartão de acesso e registra se os equipamentos de proteção individual foram detectados. Os EPIs definidos inicialmente são capacete de segurança e óculos de proteção.

## Situação atual

Atualmente, o projeto possui:

* Cadastro de colaboradores.
* Matrícula gerada automaticamente pelo PostgreSQL.
* Emissão e reemissão de cartões com QR Code.
* Cancelamento automático do cartão anterior.
* Ativação e desativação de colaboradores.
* Leitura de QR Code pela webcam com OpenCV.
* Validação do QR Code por API HTTP.
* API protegida por chave Bearer.
* Registro de acessos liberados e negados.
* Dashboard conectado ao banco.
* Histórico de acessos.
* Login administrativo.
* Sessões seguras.
* Proteção CSRF nos formulários.
* Banco PostgreSQL local ou Neon.
* ORM com SQLAlchemy.
* Migrações com Alembic.
* Interface construída com Tailwind CSS.
* Testes automatizados sem alteração dos dados reais.

A detecção real dos EPIs com YOLO será implementada em uma etapa posterior. Atualmente, os resultados de capacete e óculos podem ser simulados para testar o fluxo completo.

## Arquitetura do sistema

```mermaid
flowchart TD
    A["Câmera e OpenCV"] --> B["Cliente HTTP local"]
    B --> C["API Flask protegida"]
    C --> D["SQLAlchemy ORM"]
    D --> E["PostgreSQL local ou Neon"]
    E --> F["Dashboard administrativo"]
```

Na arquitetura final:

1. A câmera lê o QR Code.
2. O cliente local envia o código para a API.
3. A API valida a `API_KEY`.
4. O backend consulta o cartão no banco.
5. O YOLO verificará capacete e óculos.
6. O backend calculará `LIBERADO` ou `NEGADO`.
7. O resultado será salvo no banco.
8. O dashboard exibirá o registro.
9. O ESP32 receberá o comando por MQTT.

## Tecnologias utilizadas

### Backend

* Python 3.10
* Flask
* Flask-WTF
* SQLAlchemy 2
* Alembic
* Psycopg2
* Python-dotenv
* Werkzeug

### Banco de dados

* PostgreSQL local
* Neon PostgreSQL

### Visão e QR Code

* OpenCV
* QRCode
* Pillow
* NumPy

### Frontend

* HTML
* Jinja2
* JavaScript
* Tailwind CSS 4

### Tecnologias planejadas

* YOLO com Ultralytics
* MQTT
* ESP32
* Servo motor
* LEDs de sinalização
* Render
* Executável local para câmera e YOLO

## Estrutura principal

```text
TCC_Controle_EPI/
├── arduino/
├── backend/
│   ├── app/
│   │   ├── autenticacao.py
│   │   ├── banco.py
│   │   ├── cadastro_colaborador.py
│   │   ├── cliente_api.py
│   │   ├── gerador_qrcode.py
│   │   ├── leitor_qrcode.py
│   │   ├── modelos.py
│   │   ├── monitoramento_camera.py
│   │   ├── orm.py
│   │   └── web.py
│   ├── migrations/
│   │   └── versions/
│   └── tests/
├── frontend/
│   ├── static/
│   │   ├── css/
│   │   │   └── tailwind.css
│   │   └── js/
│   │       └── dashboard.js
│   ├── styles/
│   │   └── input.css
│   └── templates/
│       ├── acessos.html
│       ├── base.html
│       ├── colaboradores.html
│       ├── dashboard.html
│       ├── login.html
│       └── qrcode_colaborador.html
├── storage/
│   └── qrcodes/
├── vision/
├── .env
├── .env.example
├── alembic.ini
├── executar.py
├── package.json
├── requirements.txt
├── README.md
└── wsgi.py
```

## Pré-requisitos

Para executar o projeto, instale:

* Python 3.10.x
* Versão recomendada: Python 3.10.11
* PostgreSQL
* Node.js
* npm
* Git
* Webcam para os testes visuais

O projeto foi desenvolvido e testado com Python 3.10. Não é recomendado utilizar diretamente versões como Python 3.12, 3.13 ou 3.14, pois algumas dependências de visão computacional e banco de dados podem apresentar incompatibilidades.

Caso existam diferentes versões do Python instaladas no computador, utilize o Python Launcher do Windows para selecionar explicitamente a versão 3.10.

Não é necessário instalar o Neon no computador. O Neon é acessado utilizando uma URL de conexão PostgreSQL.


## Instalação

Primeiro, confira as versões do Python instaladas no Windows:

```powershell
py -0p
```

Confirme que o Python 3.10 está disponível:

```powershell
py -3.10 --version
```

Resultado esperado:

```text
Python 3.10.x
```

Crie o ambiente virtual utilizando explicitamente o Python 3.10:

```powershell
py -3.10 -m venv venv
```

Ative o ambiente:

```powershell
venv\Scripts\activate
```

Confirme a versão dentro do ambiente virtual:

```powershell
python --version
```

O resultado precisa começar com:

```text
Python 3.10
```

Confira também qual executável está sendo utilizado:

```powershell
python -c "import sys; print(sys.executable); print(sys.version)"
```

O caminho apresentado deve apontar para:

```text
TCC_Controle_EPI\venv\Scripts\python.exe
```

Somente depois dessa confirmação instale as dependências:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Instale as dependências do Tailwind:

```powershell
npm install
```

Compile o CSS:

```powershell
npm run tailwind:build
```
## Computadores com outras versões do Python

Se o comando abaixo mostrar uma versão diferente da 3.10:

```powershell
python --version
```

não instale as dependências nesse ambiente virtual.

Um ambiente virtual criado com Python 3.12, 3.13 ou 3.14 não muda de versão quando o Python 3.10 é instalado. Nesse caso, será necessário remover ou renomear o ambiente `venv` antigo e criar outro utilizando:

```powershell
py -3.10 -m venv venv
```

Depois, ative o novo ambiente e confirme:

```powershell
venv\Scripts\activate
python --version
```

Se o comando `py -3.10` não for reconhecido, instale o Python 3.10.x antes de continuar.

Cada computador utilizado no desenvolvimento precisa criar seu próprio ambiente virtual. A pasta `venv` não deve ser enviada ao GitHub.


## Configuração do ambiente

Crie um arquivo `.env` na raiz do projeto.

Exemplo:

```env
DB_MODE=local

DATABASE_URL_LOCAL=postgresql://postgres:SENHA@localhost:5432/controle_epi
DATABASE_URL_NEON=postgresql://USUARIO:SENHA@HOST/neondb?sslmode=require

CAMERA_INDEX=0

API_BASE_URL=http://127.0.0.1:5000
API_TIMEOUT=10
API_KEY=

SECRET_KEY=
ADMIN_USERNAME=admin
ADMIN_PASSWORD_HASH=
SESSION_COOKIE_SECURE=false
```

Nunca envie o arquivo `.env` ao GitHub.

## Banco local e Neon

Para utilizar o PostgreSQL local:

```env
DB_MODE=local
```

Para utilizar o Neon:

```env
DB_MODE=neon
```

As duas conexões representam bancos separados. Um colaborador cadastrado localmente não aparecerá automaticamente no Neon e vice-versa.

Saltos na matrícula, como passar de `COL-000003` para `COL-000006`, são normais. As sequências do PostgreSQL não reutilizam necessariamente os números consumidos por testes ou transações removidas.

## Geração das chaves

### API Key

A `API_KEY` protege a comunicação entre a câmera e a API.

Gere uma chave:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Copie o resultado para:

```env
API_KEY=CHAVE_GERADA
```

A mesma chave deverá estar configurada no servidor e no computador responsável pela câmera.

### Chave da sessão

Gere uma chave diferente para as sessões administrativas:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Adicione:

```env
SECRET_KEY=CHAVE_GERADA
```

### Senha administrativa

Gere o hash da senha:

```powershell
python -c "from getpass import getpass; from werkzeug.security import generate_password_hash; senha = getpass('Nova senha: '); confirmacao = getpass('Confirme a senha: '); assert senha == confirmacao, 'As senhas são diferentes'; assert len(senha) >= 12, 'Use pelo menos 12 caracteres'; print(generate_password_hash(senha))"
```

Adicione o hash completo:

```env
ADMIN_USERNAME=admin
ADMIN_PASSWORD_HASH="scrypt:HASH_GERADO"
```

A senha utilizada no login é a senha original digitada no terminal, e não o texto do hash.

## Migrações do banco

Para criar ou atualizar as tabelas:

```powershell
python -m alembic upgrade head
```

Para conferir a versão:

```powershell
python -m alembic current
```

Para verificar se existem alterações pendentes:

```powershell
python -m alembic check
```

Resultado esperado:

```text
0001 (head)
No new upgrade operations detected.
```

O comando `alembic stamp` não cria tabelas. Ele deve ser utilizado somente quando um banco já possui exatamente a estrutura esperada e precisa apenas ser marcado com uma revisão.

## Executando o sistema

Compile o Tailwind quando houver alterações nos templates ou estilos:

```powershell
npm run tailwind:build
```

Atualize o banco:

```powershell
python -m alembic upgrade head
```

Inicie o Flask:

```powershell
python executar.py
```

Acesse:

```text
http://127.0.0.1:5000/
```

Caso não exista uma sessão, o sistema redirecionará para:

```text
http://127.0.0.1:5000/login
```

Entre utilizando:

* Usuário definido em `ADMIN_USERNAME`.
* Senha utilizada para gerar `ADMIN_PASSWORD_HASH`.

## Monitoramento da câmera

Com a API aberta, execute em outro terminal:

```powershell
python -m backend.app.monitoramento_camera
```

O monitoramento atual:

* Abre a webcam.
* Detecta o QR Code.
* Envia o código para a API.
* Envia a `API_KEY` no cabeçalho Bearer.
* Consulta o cartão no banco configurado.
* Exibe o colaborador identificado.
* Recusa cartões cancelados, desconhecidos ou inativos.

Pressione `Q` para encerrar.

## Rotas principais

### Páginas administrativas

| Método   | Rota                                  | Função                      |
| -------- | ------------------------------------- | --------------------------- |
| GET/POST | `/login`                              | Autenticação administrativa |
| POST     | `/logout`                             | Encerramento da sessão      |
| GET      | `/`                                   | Dashboard                   |
| GET/POST | `/colaboradores`                      | Listagem e cadastro         |
| POST     | `/colaboradores/<id>/status`          | Ativação ou desativação     |
| POST     | `/colaboradores/<id>/reemitir-cartao` | Reemissão do cartão         |
| GET      | `/colaboradores/<id>/qrcode`          | Visualização do QR Code     |
| GET      | `/acessos`                            | Histórico de acessos        |

As páginas administrativas exigem login e os formulários são protegidos contra CSRF.

### API

| Método | Rota                    | Proteção         |
| ------ | ----------------------- | ---------------- |
| GET    | `/api/status`           | Pública          |
| POST   | `/api/validar-qrcode`   | Bearer `API_KEY` |
| POST   | `/api/registrar-acesso` | Bearer `API_KEY` |

A rota `/api/status` permanece pública para permitir verificações de disponibilidade na hospedagem.

## Validação de QR Code

Exemplo de requisição:

```http
POST /api/validar-qrcode
Authorization: Bearer API_KEY
Content-Type: application/json
```

```json
{
    "codigo_qr": "EPI-CODIGO_DO_CARTAO"
}
```

Possíveis resultados:

* `IDENTIFICADO`
* `NAO_CADASTRADO`
* `CARTAO_CANCELADO`
* `COLABORADOR_INATIVO`
* `NAO_AUTORIZADO`
* `REQUISICAO_INVALIDA`

## Registro de acesso

Exemplo:

```json
{
    "codigo_qr": "EPI-CODIGO_DO_CARTAO",
    "capacete_detectado": true,
    "oculos_detectado": true,
    "confianca_capacete": 0.95,
    "confianca_oculos": 0.92
}
```

A câmera não envia diretamente o resultado `LIBERADO` ou `NEGADO`. Essa decisão é calculada no backend:

* Capacete e óculos detectados: `LIBERADO`.
* Capacete ou óculos ausentes: `NEGADO`.
* QR desconhecido: `NEGADO`.
* Cartão cancelado: `NEGADO`.
* Colaborador inativo: `NEGADO`.

## Tabelas

### `colaboradores`

Armazena:

* Nome
* Matrícula
* Setor
* Função
* Situação do colaborador
* Data de criação

### `cartoes_acesso`

Armazena:

* Colaborador vinculado
* Código do QR
* Status do cartão
* Data de criação
* Data e motivo da invalidação

Somente um cartão pode permanecer válido por colaborador.

### `registros_acesso`

Armazena:

* Colaborador
* Cartão
* QR lido
* Validade do QR
* Detecção dos EPIs
* Confianças
* Resultado
* Motivo
* Data e hora

## Testes principais

### Banco e ORM

```powershell
python -m backend.tests.teste_conexao_orm
python -m backend.tests.teste_compatibilidade_orm
python -m backend.tests.teste_modelo_colaborador
python -m backend.tests.teste_modelo_cartao
python -m backend.tests.teste_modelo_registro_acesso
```

### QR Code e cartões

```powershell
python -m backend.tests.teste_gerador_qrcode
python -m backend.tests.teste_cadastro_com_qrcode
python -m backend.tests.teste_reemissao_cartao
```

### Frontend e autenticação

```powershell
python -m backend.tests.teste_paginas
python -m backend.tests.teste_login
```

### APIs

```powershell
python -m backend.tests.teste_api_qrcode
python -m backend.tests.teste_cliente_api
python -m backend.tests.teste_api_registro_acesso
python -m backend.tests.teste_cliente_api_registro
```

### Câmera

Com a API aberta:

```powershell
python -m backend.app.monitoramento_camera
```

Alguns testes utilizam simulações e não alteram o banco. Testes de integração real podem criar registros no banco configurado.

## Segurança implementada

* Senha administrativa armazenada como hash.
* Sessões Flask.
* Cookies `HttpOnly`.
* Política `SameSite=Lax`.
* Cookies seguros configuráveis para produção.
* Proteção CSRF.
* Comparação segura da `API_KEY`.
* Autenticação Bearer.
* Rotas administrativas protegidas.
* QR Codes gerados com valores aleatórios.
* Cartões antigos cancelados após reemissão.
* Credenciais armazenadas fora do código.
* HTTPS planejado por meio do Render.

Para desenvolvimento local:

```env
SESSION_COOKIE_SECURE=false
```

Para produção com HTTPS:

```env
SESSION_COOKIE_SECURE=true
```

## Tailwind CSS

O arquivo de entrada está em:

```text
frontend/styles/input.css
```

O arquivo compilado está em:

```text
frontend/static/css/tailwind.css
```

Depois de alterar classes ou estilos, execute:

```powershell
npm run tailwind:build
```

O arquivo compilado deve ser incluído no commit para facilitar a execução do projeto.

## Hospedagem planejada

O dashboard e a API serão hospedados no Render.

O banco continuará no Neon.

A câmera, o OpenCV, o futuro YOLO e o cliente HTTP continuarão executando no computador conectado à webcam.

Depois da hospedagem, o computador da câmera utilizará:

```env
API_BASE_URL=https://ENDERECO_DO_PROJETO.onrender.com
```

A API hospedada continuará protegida pela mesma `API_KEY`.

## Próximas etapas

1. Preparar o Flask para produção com Gunicorn.
2. Configurar o projeto no Render.
3. Cadastrar as variáveis de ambiente no Render.
4. Executar as migrações no banco Neon.
5. Testar câmera local com API hospedada.
6. Integrar MQTT e ESP32.
7. Simular liberação e negação no hardware.
8. Implementar o YOLO para capacete e óculos.
9. Enviar as detecções reais para a API.
10. Criar um executável para o processo local da câmera.

## Integrantes

* Heitor Lima Quaia
* Gustavo Luiz de Souza
* Emanuel Feitosa de Paula
* Gustavo Ferreira de Souza

## Finalidade

Projeto acadêmico desenvolvido para demonstrar a integração entre automação industrial, desenvolvimento de sistemas, banco de dados, segurança, visão computacional e Internet das Coisas.

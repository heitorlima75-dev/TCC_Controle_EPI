# Controle de Acesso com Verificação de EPIs

Sistema desenvolvido como Trabalho de Conclusão de Curso no SENAI para controle de acesso em ambientes industriais.

O sistema identifica o colaborador por QR Code, valida o cartão de acesso e registra se os equipamentos de proteção individual foram detectados. Os EPIs definidos inicialmente são capacete de segurança e óculos de proteção.

## Sistema online

O dashboard e as APIs estão hospedados no Render:

<https://tcc-controle-epi.onrender.com>

O banco de produção utiliza PostgreSQL no Neon. A câmera, o OpenCV e o futuro modelo YOLO continuam executando localmente no computador conectado à webcam.

> O serviço utiliza o plano gratuito do Render. Após um período sem acessos, o primeiro carregamento pode demorar enquanto o servidor é reativado.

## Situação atual

Funcionalidades implementadas e testadas:

- cadastro de colaboradores;
- matrícula gerada automaticamente pelo PostgreSQL;
- emissão e reemissão de cartões com QR Code;
- cancelamento automático do cartão anterior;
- ativação e desativação de colaboradores;
- leitura de QR Code pela webcam com OpenCV;
- validação do QR Code por API HTTP;
- APIs protegidas por chave Bearer;
- registro de acessos liberados e negados;
- dashboard conectado ao banco;
- histórico de acessos;
- login administrativo;
- sessões seguras;
- proteção CSRF nos formulários;
- PostgreSQL local ou Neon;
- conexão pooled do Neon em produção;
- ORM com SQLAlchemy;
- migrações com Alembic;
- interface construída com Tailwind CSS;
- hospedagem do Flask no Render com Gunicorn;
- deploy automático pelo GitHub;
- testes automatizados sem alteração dos dados reais;
- testes reais da câmera local com a API hospedada.

A detecção real dos EPIs com YOLO será implementada posteriormente. Atualmente, os resultados de capacete e óculos podem ser simulados para testar o registro de acessos.

## Arquitetura

```mermaid
flowchart TD
    A["Câmera e OpenCV no computador"] --> B["Cliente HTTP local"]
    B --> C["API Flask no Render"]
    C --> D["PostgreSQL no Neon"]
    D --> E["Dashboard administrativo"]
    C -. "etapa futura" .-> F["MQTT e ESP32"]
```

Fluxo atual:

1. A câmera lê o QR Code.
2. O cliente local envia o código para a API hospedada.
3. A API valida a `API_KEY`.
4. O backend consulta o cartão no Neon.
5. A API identifica ou recusa o colaborador.
6. Quando recebe os resultados dos EPIs, o backend determina `LIBERADO` ou `NEGADO`.
7. O acesso é salvo no Neon.
8. O dashboard exibe o registro.

Fluxo final planejado:

1. O QR Code identifica o colaborador.
2. O YOLO verifica capacete e óculos.
3. A API registra o resultado.
4. O backend publica a decisão por MQTT.
5. O ESP32 controla LEDs e servo para simular a liberação ou o bloqueio.

## Tecnologias

### Backend e segurança

- Python 3.10.11
- Flask
- Flask-WTF
- Werkzeug
- SQLAlchemy 2
- Alembic
- Psycopg2
- Python-dotenv
- Gunicorn em produção

### Banco de dados

- PostgreSQL local
- Neon PostgreSQL
- PgBouncer por meio da conexão pooled do Neon

### Visão e QR Code

- OpenCV
- QRCode
- Pillow
- NumPy

### Frontend

- HTML
- Jinja2
- JavaScript
- Tailwind CSS 4

### Hospedagem

- Render Web Service
- GitHub para versionamento e deploy automático
- Neon para o banco PostgreSQL de produção

### Tecnologias planejadas

- YOLO com Ultralytics
- MQTT
- ESP32
- servo motor
- LEDs de sinalização
- executável local para câmera e YOLO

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
├── integration_tests/
├── relatorios/
├── storage/
│   └── qrcodes/
├── .env.example
├── .python-version
├── alembic.ini
├── executar.py
├── package.json
├── requirements-render.txt
├── requirements.txt
├── README.md
└── wsgi.py
```

## Pré-requisitos

Para o desenvolvimento completo, instale:

- Python 3.10.x;
- versão recomendada: Python 3.10.11;
- PostgreSQL, caso utilize o banco local;
- Node.js 24 LTS e npm;
- Git;
- webcam para os testes visuais.

Não é necessário instalar o Neon. Ele é acessado por uma URL de conexão PostgreSQL.

O projeto foi desenvolvido e testado com Python 3.10. Não é recomendado criar o ambiente virtual com Python 3.12, 3.13 ou 3.14 sem antes validar todas as dependências de visão computacional e banco de dados.

## Instalação local

Confira as versões disponíveis no Windows:

```powershell
py -0p
py -3.10 --version
```

O resultado esperado deve começar com:

```text
Python 3.10
```

Crie e ative o ambiente virtual:

```powershell
py -3.10 -m venv venv
venv\Scripts\activate
```

Confirme o interpretador:

```powershell
python --version
python -c "import sys; print(sys.executable); print(sys.version)"
```

O executável deve apontar para:

```text
TCC_Controle_EPI\venv\Scripts\python.exe
```

Instale as dependências Python:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Instale as dependências do Tailwind e compile o CSS:

```powershell
npm install
npm run tailwind:build
```

Cada computador deve criar seu próprio ambiente virtual. As pastas `venv` e `node_modules` não devem ser enviadas ao GitHub.

## Configuração do `.env`

Crie um arquivo `.env` na raiz do projeto. Nunca envie esse arquivo ao GitHub.

Exemplo seguro:

```env
DB_MODE=local

DATABASE_URL_LOCAL=postgresql://postgres:SUA_SENHA@localhost:5432/controle_epi
DATABASE_URL_NEON=postgresql://USUARIO:SENHA@HOST_POOLER/neondb?sslmode=require&channel_binding=require

CAMERA_INDEX=0
API_BASE_URL=http://127.0.0.1:5000
API_TIMEOUT=10

API_KEY=CHAVE_GERADA
SECRET_KEY=OUTRA_CHAVE_GERADA
ADMIN_USERNAME=admin
ADMIN_PASSWORD_HASH=HASH_GERADO
SESSION_COOKIE_SECURE=false
```

### Seleção do banco

Para o PostgreSQL local:

```env
DB_MODE=local
```

Para o Neon:

```env
DB_MODE=neon
```

Os bancos local e Neon são independentes. Um colaborador cadastrado localmente não aparece automaticamente no Neon e vice-versa.

Saltos na matrícula, como passar de `COL-000003` para `COL-000006`, são normais. Sequências PostgreSQL não reutilizam necessariamente números consumidos por testes ou transações removidas.

### Conexão pooled do Neon

Em produção, utilize a string gerada pelo Neon com **Connection pooling** ativado. O host deve conter `-pooler`, por exemplo:

```text
ep-exemplo-pooler.sa-east-1.aws.neon.tech
```

Copie a URL completa fornecida pelo Neon. Não acrescente `-pooler` manualmente.

## Geração das chaves

### API Key

A `API_KEY` protege a comunicação entre a câmera e a API.

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

A mesma `API_KEY` deve estar configurada no Render e no computador responsável pela câmera.

### Chave de sessão

Gere uma chave diferente para as sessões administrativas:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Salve o resultado em `SECRET_KEY`.

### Senha administrativa

Gere o hash da senha administrativa:

```powershell
python -c "from getpass import getpass; from werkzeug.security import generate_password_hash; senha = getpass('Nova senha: '); confirmacao = getpass('Confirme a senha: '); assert senha == confirmacao, 'As senhas são diferentes'; assert len(senha) >= 12, 'Use pelo menos 12 caracteres'; print(generate_password_hash(senha))"
```

Salve o hash completo em `ADMIN_PASSWORD_HASH`. A senha utilizada no login é a senha original digitada no terminal, não o texto do hash.

## Migrações do banco

Crie ou atualize as tabelas:

```powershell
python -m alembic upgrade head
```

Confira a revisão atual:

```powershell
python -m alembic current
```

Verifique alterações pendentes:

```powershell
python -m alembic check
```

Resultado esperado:

```text
0001 (head)
No new upgrade operations detected.
```

O comando `alembic stamp` não cria tabelas. Utilize-o somente quando o banco já possuir exatamente a estrutura esperada e precisar apenas ser marcado com uma revisão.

## Execução totalmente local

No `.env`, utilize:

```env
DB_MODE=local
API_BASE_URL=http://127.0.0.1:5000
SESSION_COOKIE_SECURE=false
```

Atualize o banco e inicie o Flask:

```powershell
python -m alembic upgrade head
python executar.py
```

Acesse:

```text
http://127.0.0.1:5000
```

Caso não exista uma sessão, o sistema redirecionará para `/login`.

## Execução com a API hospedada

Para utilizar o Render e o Neon, configure localmente:

```env
DB_MODE=neon
API_BASE_URL=https://tcc-controle-epi.onrender.com
SESSION_COOKIE_SECURE=false
```

Mantenha no computador a mesma `API_KEY` configurada no Render.

Nesse modo, não é necessário executar `python executar.py` para a câmera consultar a API. Execute somente:

```powershell
python -m backend.app.monitoramento_camera
```

O monitoramento atual:

- abre a webcam;
- detecta o QR Code;
- envia o código para a API hospedada;
- envia a `API_KEY` no cabeçalho Bearer;
- consulta o cartão armazenado no Neon;
- exibe o colaborador identificado;
- recusa cartões cancelados, desconhecidos ou pertencentes a colaboradores inativos.

Pressione `Q` para encerrar.

## Hospedagem no Render

### Arquivos de produção

- `wsgi.py`: expõe a aplicação Flask como `app`;
- `requirements-render.txt`: dependências instaladas no servidor;
- `.python-version`: fixa o Python em `3.10.11`;
- `frontend/static/css/tailwind.css`: CSS já compilado e versionado.

O OpenCV não está no `requirements-render.txt` porque a câmera não roda no servidor web.

### Configuração do Web Service

| Campo | Valor |
| --- | --- |
| Runtime | `Python 3` |
| Branch | `master` |
| Root Directory | vazio |
| Build Command | `pip install -r requirements-render.txt` |
| Start Command | `python -m alembic upgrade head && gunicorn wsgi:app` |
| Health Check Path | `/api/status` |
| Auto-Deploy | `On Commit` |

### Variáveis do Render

Cadastre individualmente:

```text
DB_MODE=neon
DATABASE_URL_NEON=URL_POOLED_DO_NEON
API_KEY=CHAVE_COMPARTILHADA_COM_A_CAMERA
SECRET_KEY=CHAVE_DAS_SESSOES
ADMIN_USERNAME=USUARIO_ADMINISTRATIVO
ADMIN_PASSWORD_HASH=HASH_DA_SENHA
SESSION_COOKIE_SECURE=true
```

Não envie o `.env` ao Render por meio do GitHub e não inclua credenciais no README.

### Atualização automática

Alterar arquivos no VS Code não modifica imediatamente o site hospedado. O fluxo é:

```text
Alterar → testar → commit → push → deploy automático no Render
```

No GitHub Desktop:

1. confira os arquivos alterados;
2. faça o commit na branch `master`;
3. clique em **Push origin**;
4. acompanhe o novo deploy no painel do Render;
5. aguarde o status `Deploy succeeded | Live`.

O commit sozinho permanece local. O Render recebe a alteração somente após o push para o GitHub.

## Tailwind CSS

Arquivo de entrada:

```text
frontend/styles/input.css
```

Arquivo compilado:

```text
frontend/static/css/tailwind.css
```

Depois de alterar templates, classes ou estilos, execute:

```powershell
npm run tailwind:build
python -m backend.tests.teste_paginas
```

O Render não executa o Node neste projeto. Portanto, inclua o `tailwind.css` compilado no commit.

## Rotas

### Páginas administrativas

| Método | Rota | Função |
| --- | --- | --- |
| GET/POST | `/login` | Autenticação administrativa |
| POST | `/logout` | Encerramento da sessão |
| GET | `/` | Dashboard |
| GET/POST | `/colaboradores` | Listagem e cadastro |
| POST | `/colaboradores/<id>/status` | Ativação ou desativação |
| POST | `/colaboradores/<id>/reemitir-cartao` | Reemissão do cartão |
| GET | `/colaboradores/<id>/qrcode` | Visualização do QR Code |
| GET | `/acessos` | Histórico de acessos |

As páginas administrativas exigem login e os formulários são protegidos contra CSRF.

### API

| Método | Rota | Proteção |
| --- | --- | --- |
| GET | `/api/status` | Pública para health check |
| POST | `/api/validar-qrcode` | Bearer `API_KEY` |
| POST | `/api/registrar-acesso` | Bearer `API_KEY` |

### Validação do QR Code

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

- `IDENTIFICADO`;
- `NAO_CADASTRADO`;
- `CARTAO_CANCELADO`;
- `COLABORADOR_INATIVO`;
- `NAO_AUTORIZADO`;
- `REQUISICAO_INVALIDA`.

### Registro de acesso

```http
POST /api/registrar-acesso
Authorization: Bearer API_KEY
Content-Type: application/json
```

```json
{
  "codigo_qr": "EPI-CODIGO_DO_CARTAO",
  "capacete_detectado": true,
  "oculos_detectado": true,
  "confianca_capacete": 0.95,
  "confianca_oculos": 0.92
}
```

A câmera não envia diretamente o resultado `LIBERADO` ou `NEGADO`. A decisão é calculada pelo backend:

- capacete e óculos detectados: `LIBERADO`;
- capacete ou óculos ausentes: `NEGADO`;
- QR desconhecido: `NEGADO`;
- cartão cancelado: `NEGADO`;
- colaborador inativo: `NEGADO`.

## Tabelas

### `colaboradores`

Armazena nome, matrícula, setor, função, situação e data de criação.

### `cartoes_acesso`

Armazena colaborador, código QR, status, data de criação, data de invalidação e motivo. Somente um cartão pode permanecer válido por colaborador.

### `registros_acesso`

Armazena colaborador, cartão, QR lido, validade do QR, detecção dos EPIs, valores de confiança, resultado, motivo e data/hora.

## Testes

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

### Alembic

```powershell
python -m alembic current
python -m alembic check
```

### Câmera

```powershell
python -m backend.app.monitoramento_camera
```

Alguns testes utilizam simulações e não alteram dados reais. Testes de integração podem criar registros no banco configurado.

## Testes realizados no ambiente hospedado

O fluxo Render + Neon foi validado em setembro de 2026:

- acesso ao login pela URL pública;
- health check `/api/status` retornando HTTP 200;
- câmera local validando QR pela API hospedada;
- QR válido com capacete e óculos retornando HTTP 201 e `LIBERADO`;
- QR válido com capacete ausente retornando HTTP 201 e `NEGADO`;
- QR desconhecido retornando HTTP 404 na validação;
- tentativa com QR desconhecido registrada como `NEGADO`;
- registros exibidos no dashboard e no histórico online.

## Segurança implementada

- senha administrativa armazenada como hash `scrypt`;
- sessões Flask;
- cookies `HttpOnly`;
- política `SameSite=Lax`;
- cookies `Secure` em produção;
- proteção CSRF;
- comparação segura da `API_KEY`;
- autenticação Bearer nas APIs privadas;
- rotas administrativas protegidas;
- QR Codes aleatórios e difíceis de prever;
- cartões antigos cancelados após reemissão;
- credenciais armazenadas fora do código;
- `.env` ignorado pelo Git;
- HTTPS fornecido pelo Render;
- banco acessado com SSL.

Configuração local:

```env
SESSION_COOKIE_SECURE=false
```

Configuração no Render:

```text
SESSION_COOKIE_SECURE=true
```

Nunca publique:

- senha do banco;
- URL de conexão completa;
- `API_KEY`;
- `SECRET_KEY`;
- hash administrativo;
- conteúdo do `.env`.

Se uma credencial for exposta, substitua-a no Neon, no Render e nos computadores autorizados.

## Desempenho no plano gratuito

O Render pode suspender a instância após um período sem requisições. O Neon gratuito também pode suspender o processamento após inatividade.

Consequências esperadas:

- o primeiro acesso pode demorar enquanto os serviços são reativados;
- a navegação pela nuvem possui mais latência que a execução local;
- a conexão pooled reduz o custo de abertura de conexões PostgreSQL.

Para uma apresentação:

1. abra o dashboard alguns minutos antes;
2. visite Dashboard, Colaboradores e Acessos;
3. teste a câmera e o QR Code;
4. mantenha a execução local preparada como alternativa.

## Fluxo de desenvolvimento

Para alterações no frontend:

```powershell
npm run tailwind:build
python -m backend.tests.teste_paginas
git status
```

Para alterações no backend, execute os testes relacionados à funcionalidade modificada.

Depois, pelo GitHub Desktop:

1. revise os arquivos;
2. faça o commit;
3. clique em **Push origin**;
4. acompanhe o deploy automático no Render.

Não inclua `.env`, `venv`, `node_modules` ou QR Codes gerados no commit.

## Próximas etapas

1. integrar MQTT;
2. programar o ESP32;
3. testar LEDs e servo com decisões simuladas;
4. implementar o YOLO para capacete e óculos;
5. enviar as detecções reais para a API;
6. integrar o fluxo completo de acesso;
7. otimizar desempenho e experiência de apresentação;
8. criar o executável do processo local da câmera;
9. concluir os testes, relatórios e documentação final.

## Estratégia para apresentação

### Principal

- dashboard e API no Render;
- banco PostgreSQL no Neon;
- câmera, OpenCV, YOLO e cliente HTTP no computador da demonstração.

### Alternativa local

- Flask iniciado por `python executar.py`;
- PostgreSQL local;
- `API_BASE_URL=http://127.0.0.1:5000`;
- `DB_MODE=local`.

Essa alternativa permite continuar a demonstração se houver indisponibilidade da internet.

## Integrantes

- Heitor Lima Quaia
- Gustavo Luiz de Souza
- Emanuel Feitosa de Paula
- Gustavo Ferreira de Souza

## Finalidade

Projeto acadêmico desenvolvido para demonstrar a integração entre automação industrial, desenvolvimento de sistemas, banco de dados, segurança, visão computacional, computação em nuvem e Internet das Coisas.

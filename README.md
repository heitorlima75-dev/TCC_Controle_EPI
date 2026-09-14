# Sistema de Controle de Acesso com Verificação de EPIs

Projeto de Trabalho de Conclusão de Curso desenvolvido no curso de Tecnologia em Automação Industrial do SENAI Mariano Ferraz.

O sistema realiza a identificação de colaboradores por QR Code e, futuramente, verificará automaticamente o uso de capacete de segurança e óculos de proteção por meio de visão computacional com YOLO.

## Integrantes

- Heitor Lima Quaia
- Gustavo Luiz de Souza
- Emanuel Feitosa de Paula
- Gustavo Ferreira de Souza

## Professor

Rogério Souza de Lacerda

## Objetivo do projeto

Desenvolver um sistema de controle de acesso para ambientes industriais capaz de:

1. Identificar o colaborador por QR Code.
2. Verificar se o cartão está válido.
3. Verificar se o colaborador está ativo.
4. Detectar capacete e óculos de proteção.
5. Liberar ou negar o acesso.
6. Registrar a tentativa no banco de dados.
7. Enviar o resultado ao ESP32 utilizando MQTT.
8. Acionar LEDs e servo motor.
9. Exibir colaboradores e acessos em um dashboard web.

## Fluxo planejado

```mermaid
flowchart TD
    A[QR Code do colaborador] --> B[Câmera e OpenCV]
    B --> C[Cliente HTTP local]
    C --> D[API Flask]
    D --> E[PostgreSQL local ou Neon]
    D --> F[Verificação de EPIs com YOLO]
    F --> G[Registro de acesso]
    G --> H[MQTT e ESP32]
    H --> I[LEDs e servo motor]
```

## Estado atual

Atualmente, o projeto possui:

- Banco PostgreSQL local e Neon.
- Seleção do banco pelo arquivo `.env`.
- ORM com SQLAlchemy.
- Migrações com Alembic.
- Cadastro de colaboradores.
- Matrícula automática.
- Geração de QR Code exclusivo.
- Emissão e reemissão de cartões.
- Cancelamento do cartão anterior.
- Ativação e desativação de colaboradores.
- Leitura de QR Code com OpenCV.
- Leitura de QR Code pela webcam.
- Dashboard desenvolvido com Flask e Tailwind CSS.
- Listagem de colaboradores e cartões.
- Página de visualização do QR Code.
- Histórico de acessos preparado.
- API de status do sistema.
- API de validação do QR Code.
- Cliente HTTP para comunicação da câmera.
- Monitoramento da câmera utilizando a API.
- Tratamento de falhas temporárias de comunicação.
- Testes automatizados e visuais.

A integração com YOLO, MQTT e ESP32 ainda será implementada.

## Tecnologias utilizadas

### Backend

- Python 3.10
- Flask
- SQLAlchemy
- Alembic
- psycopg2
- python-dotenv
- Requests

### Banco de dados

- PostgreSQL local
- Neon PostgreSQL

### Visão computacional

- OpenCV
- NumPy
- QRCode
- Pillow
- YOLO — próxima etapa

### Frontend

- HTML
- Jinja2
- JavaScript
- Tailwind CSS 4

### IoT — próxima etapa

- MQTT
- ESP32
- LEDs
- Servo motor

## Estrutura principal

```text
TCC_Controle_EPI/
│
├── backend/
│   ├── app/
│   │   ├── banco.py
│   │   ├── cadastro_colaborador.py
│   │   ├── cliente_api.py
│   │   ├── gerador_qrcode.py
│   │   ├── leitor_qrcode.py
│   │   ├── modelos.py
│   │   ├── monitoramento_camera.py
│   │   ├── orm.py
│   │   └── web.py
│   │
│   ├── migrations/
│   │   └── versions/
│   │       └── 0001_estrutura_inicial.py
│   │
│   └── tests/
│
├── frontend/
│   ├── static/
│   │   ├── css/
│   │   │   └── tailwind.css
│   │   └── js/
│   │       └── dashboard.js
│   │
│   ├── styles/
│   │   └── input.css
│   │
│   └── templates/
│       ├── base.html
│       ├── dashboard.html
│       ├── colaboradores.html
│       ├── acessos.html
│       └── qrcode_colaborador.html
│
├── storage/
│   └── qrcodes/
│
├── arduino/
├── relatorios/
├── alembic.ini
├── executar.py
├── wsgi.py
├── requirements.txt
├── requirements-render.txt
├── package.json
├── package-lock.json
├── .env.example
├── .gitignore
└── README.md
```

## Pré-requisitos

Antes de executar o projeto, é necessário possuir:

- Python 3.10
- PostgreSQL, caso utilize banco local
- Node.js
- npm
- Webcam
- Acesso ao projeto Neon, caso utilize o banco online

## Instalação das dependências Python

Com o ambiente virtual já ativado, execute:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

A instalação pelo `requirements.txt` adiciona somente as bibliotecas que estiverem faltando.

## Instalação das dependências do Tailwind

Execute:

```powershell
npm install
```

Depois compile o Tailwind:

```powershell
npm run tailwind:build
```

Durante alterações visuais, utilize:

```powershell
npm run tailwind:watch
```

## Configuração do ambiente

Crie um arquivo `.env` na raiz do projeto.

Não envie o `.env` para o GitHub.

Exemplo:

```env
DB_MODE=neon

DATABASE_URL_LOCAL=postgresql://postgres:SENHA_LOCAL@localhost:5432/controle_epi
DATABASE_URL_NEON=postgresql://USUARIO:SENHA@HOST/neondb?sslmode=require

CAMERA_INDEX=0

API_BASE_URL=http://127.0.0.1:5000
API_TIMEOUT=10
```

Substitua os valores de exemplo pelas credenciais corretas.

## Seleção do banco de dados

Para utilizar o Neon:

```env
DB_MODE=neon
```

Para utilizar o PostgreSQL local:

```env
DB_MODE=local
```

O sistema seleciona automaticamente a URL correspondente.

Não é necessário alterar os arquivos Python.

## Diferença entre DB_MODE e API_BASE_URL

As duas configurações possuem funções diferentes.

### DB_MODE

Define qual banco será usado pelo Flask:

```env
DB_MODE=neon
```

ou:

```env
DB_MODE=local
```

### API_BASE_URL

Define para qual servidor o programa da câmera enviará o QR Code.

Durante o desenvolvimento local:

```env
API_BASE_URL=http://127.0.0.1:5000
```

Depois da hospedagem no Render:

```env
API_BASE_URL=https://nome-do-projeto.onrender.com
```

É possível executar o Flask localmente utilizando o banco Neon. Nesse caso:

```env
DB_MODE=neon
API_BASE_URL=http://127.0.0.1:5000
```

## Configuração do Alembic

Para criar ou atualizar as tabelas no banco configurado:

```powershell
python -m alembic upgrade head
```

Para verificar a migration atual:

```powershell
python -m alembic current
```

Resultado esperado:

```text
0001 (head)
```

Para verificar se existem mudanças não registradas:

```powershell
python -m alembic check
```

Resultado esperado:

```text
No new upgrade operations detected.
```

Nunca utilize `alembic stamp` em um banco vazio. O comando `stamp` apenas marca uma versão e não cria as tabelas.

## Executando o dashboard

No primeiro terminal:

```powershell
python executar.py
```

Acesse:

```text
http://127.0.0.1:5000
```

Páginas disponíveis:

```text
/
├── /colaboradores
├── /acessos
└── /colaboradores/<id>/qrcode
```

## Executando o monitoramento da câmera

O Flask precisa estar funcionando antes da câmera, porque o monitoramento consulta a API.

No primeiro terminal:

```powershell
python executar.py
```

No segundo terminal:

```powershell
python -m backend.app.monitoramento_camera
```

Pressione `Q` para encerrar a câmera.

## Funcionamento da câmera com a API

O fluxo atual é:

```text
Webcam
  → OpenCV lê o QR Code
  → cliente_api.py envia o código
  → Flask recebe a requisição
  → PostgreSQL local ou Neon é consultado
  → API devolve o resultado
  → monitoramento exibe a situação
```

A câmera não acessa mais o banco diretamente.

Se a API ficar temporariamente indisponível, a câmera permanece aberta e tenta se comunicar novamente.

## Rotas da API

### Verificar o sistema

```http
GET /api/status
```

Resposta esperada:

```json
{
    "status": "online",
    "aplicacao": "controle_epi",
    "banco": "conectado"
}
```

### Validar um QR Code

```http
POST /api/validar-qrcode
Content-Type: application/json
```

Corpo:

```json
{
    "codigo_qr": "EPI-CODIGO-DO-CARTAO"
}
```

Possíveis respostas:

| Situação | HTTP | Status |
|---|---:|---|
| QR válido | 200 | `IDENTIFICADO` |
| Requisição inválida | 400 | `REQUISICAO_INVALIDA` |
| Código vazio | 400 | `CODIGO_QR_OBRIGATORIO` |
| Cartão cancelado | 403 | `CARTAO_CANCELADO` |
| Colaborador inativo | 403 | `COLABORADOR_INATIVO` |
| QR desconhecido | 404 | `NAO_CADASTRADO` |
| Erro no servidor ou banco | 503 | `ERRO_INTERNO` |

A identificação do QR Code ainda não significa liberação do acesso. A decisão final dependerá da futura verificação dos EPIs pelo YOLO.

## Testes principais

### Banco e ORM

```powershell
python -m backend.tests.teste_conexao_orm
python -m backend.tests.teste_compatibilidade_orm
python -m backend.tests.teste_modelo_colaborador
python -m backend.tests.teste_modelo_cartao
python -m backend.tests.teste_modelo_registro_acesso
```

### Colaboradores e cartões

```powershell
python -m backend.tests.teste_colaborador
python -m backend.tests.teste_gerador_qrcode
python -m backend.tests.teste_cadastro_com_qrcode
python -m backend.tests.teste_reemissao_cartao
```

### Frontend Flask

```powershell
python -m backend.tests.teste_paginas
```

### API

```powershell
python -m backend.tests.teste_api_qrcode
python -m backend.tests.teste_cliente_api
```

### Câmera

```powershell
python -m backend.app.monitoramento_camera
```

Os testes que criam colaboradores temporários removem os dados ao final.

A sequência de matrículas do PostgreSQL não volta automaticamente após a remoção. Por isso, podem existir números sem colaborador correspondente. Esse comportamento é normal.

## Tailwind CSS

O arquivo editável é:

```text
frontend/styles/input.css
```

O arquivo compilado é:

```text
frontend/static/css/tailwind.css
```

Depois de alterar estilos, execute:

```powershell
npm run tailwind:build
```

Durante o desenvolvimento:

```powershell
npm run tailwind:watch
```

Não edite manualmente o `tailwind.css`, pois ele é gerado automaticamente.

## Preparação para hospedagem

O projeto possui:

```text
wsgi.py
requirements-render.txt
```

O Render executará o Flask utilizando Gunicorn.

Comando planejado para inicialização:

```text
gunicorn wsgi:app
```

O Render utilizará o banco Neon. A câmera e o futuro YOLO continuarão sendo executados no computador local.

Arquitetura planejada:

```text
Computador local
├── Webcam
├── OpenCV
├── YOLO
└── Cliente HTTP
        ↓ HTTPS
Render
├── Flask
├── Dashboard
└── API
        ↓
Neon PostgreSQL
```

## Segurança

- O `.env` não deve ser enviado ao GitHub.
- Credenciais do banco não devem aparecer no código.
- O QR Code utiliza um token aleatório.
- Nome e matrícula não são armazenados diretamente na imagem.
- Consultas ao banco utilizam parâmetros.
- Cartões cancelados não identificam o colaborador.
- Colaboradores inativos não são autorizados.
- A API ainda receberá autenticação antes da publicação definitiva.
- O servidor Flask em modo debug deve ser utilizado somente durante o desenvolvimento.

## Próximas etapas

1. Desativar a reinicialização automática do Flask durante o monitoramento.
2. Adicionar autenticação às rotas da API.
3. Hospedar o Flask e o dashboard no Render.
4. Conectar o Render ao banco Neon.
5. Instalar e testar o YOLO.
6. Detectar capacete e óculos.
7. Registrar automaticamente cada tentativa de acesso.
8. Integrar MQTT.
9. Integrar o ESP32, LEDs e servo motor.
10. Criar o executável local para câmera e YOLO.
11. Executar o teste completo do sistema.
12. Finalizar a documentação e o roteiro de apresentação.

## Resultado atual

O sistema já consegue:

1. Cadastrar um colaborador.
2. Gerar uma matrícula automática.
3. Criar um cartão com QR Code.
4. Ler o cartão pela câmera.
5. Consultar o código pela API.
6. Identificar um colaborador ativo.
7. Recusar QR desconhecido.
8. Recusar cartão cancelado.
9. Recusar colaborador inativo.
10. Reemitir um novo cartão.
11. Exibir os dados no dashboard.
12. Alternar entre PostgreSQL local e Neon.
13. Recuperar-se de falhas temporárias da API.

A próxima grande etapa será a detecção dos EPIs utilizando YOLO.
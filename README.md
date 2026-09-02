# TCC — Controle de Acesso com Verificação de EPIs

Projeto acadêmico do SENAI para identificar colaboradores por QR Code e verificar
o uso de capacete e óculos de proteção antes de autorizar o acesso.

Fluxo previsto: crachá → identificação → verificação dos EPIs → decisão →
registro no banco → sinalização pelo ESP32.

## Estado atual

Implementado:

- Cadastro de colaboradores pelo formulário web, com matrícula automática.
- Cadastro e consulta de cartões, com QR Code exclusivo.
- Funções de cancelamento e reemissão de cartões no backend.
- Visualização do QR Code do cartão válido pela página de colaboradores.
- Geração e leitura de QR Codes com testes em imagens e webcam.
- Funções e testes para registros de acesso.
- Conexão SQLAlchemy e modelos Colaborador, CartaoAcesso e RegistroAcesso.
- Alembic configurado e migração inicial 0001 escrita, com geração de SQL
  validada em modo offline.

**A adoção da ORM ainda está em andamento.** O site e os serviços existentes
continuam usando as funções de SQL direto de `backend/app/banco.py`.
Os modelos já foram testados em consultas, mas ainda não substituem essas funções.

Neste ponto do desenvolvimento, o registro da versão 0001 no banco existente
ainda está pendente. Cada computador precisa conferir sua própria situação.

Ainda pendente:

- Migrar as operações do backend para SQLAlchemy.
- Completar o gerenciamento de colaboradores e cartões pela interface.
- Conectar os indicadores do dashboard e a página de acessos aos dados reais.
- Implementar e validar a detecção dos EPIs com YOLO.
- Integrar identificação, detecção, decisão e registro em um fluxo único.
- Integrar MQTT e ESP32.
- Migrar o banco para Neon quando houver conectividade autorizada.

Os indicadores do dashboard, a indicação de sistema online e a mensagem de
histórico vazio ainda são estáticos. Não são uma verificação da situação do banco
ou dos dispositivos.

## Tecnologias

- Python 3.10.x — versão de referência: 3.10.11.
- PostgreSQL 18.
- Flask, HTML, CSS e JavaScript, sem React.
- SQLAlchemy 2.0.52 e Alembic 1.19.1.
- psycopg2-binary, python-dotenv, OpenCV, qrcode e Pillow.

YOLO, MQTT, ESP32 e Neon fazem parte das próximas etapas; não são necessários
para executar o cadastro e a visualização do QR Code atuais.

## Organização

| Caminho | Função |
| --- | --- |
| `executar.py` | Inicia a aplicação Flask |
| `backend/app/web.py` | Rotas e integração com as páginas |
| `backend/app/banco.py` | Operações atuais com SQL direto |
| `backend/app/orm.py` | Conexão, base dos modelos e sessões SQLAlchemy |
| `backend/app/modelos.py` | Modelos das três tabelas |
| `backend/app/cadastro_colaborador.py` | Cadastro e emissão inicial do cartão |
| `backend/app/gerador_qrcode.py` e `leitor_qrcode.py` | Geração e leitura dos códigos |
| `backend/migrations/` | Configuração e versões das migrações |
| `backend/database/controle_epi.sql` | Script original da estrutura; não é backup dos dados |
| `backend/models/` | Pasta reservada aos pesos de visão computacional |
| `backend/tests/` | Testes dos componentes e da ORM |
| `frontend/templates/` e `frontend/static/` | Páginas, estilos e JavaScript |
| `integration_tests/` | Testes de integração |
| `storage/qrcodes/` | Imagens geradas dos QR Codes |
| `arduino/` e `relatorios/` | Código dos dispositivos e documentação |
| `alembic.ini` | Configuração do Alembic, sem credenciais |

## Preparação do ambiente

Instale Python 3.10 e PostgreSQL 18. O pgAdmin pode ser usado para administrar
o banco. A webcam é necessária apenas nos testes de câmera.

Abra o terminal na raiz do projeto, onde está `executar.py`.

Na primeira instalação, crie e ative o ambiente virtual:

```powershell
py -3.10 -m venv venv
.\venv\Scripts\Activate.ps1
```

Se o ambiente já estiver ativado, não precisa repetir esses comandos.
Se a ativação for bloqueada em um computador institucional, siga as orientações
da equipe de TI.

Confira se `requirements.txt` inclui estas dependências, além das anteriores:

```text
SQLAlchemy==2.0.52
alembic==1.19.1
```

Instale as dependências:

```powershell
python -m pip install -r requirements.txt
```

## Configuração da conexão

Se ainda não existir, crie o arquivo `.env` na raiz:

```dotenv
DB_MODE=local
DATABASE_URL_LOCAL=postgresql://postgres:SUA_SENHA@localhost:5432/controle_epi
DATABASE_URL_NEON=
CAMERA_INDEX=0
```

Substitua usuário, senha, porta e nome do banco conforme sua instalação.
Caracteres especiais no usuário ou na senha precisam de codificação adequada
para uma URL. Não publique o arquivo `.env`.

O Alembic utiliza essa mesma configuração. Não coloque a senha em `alembic.ini`.

## Preparar o banco: escolha apenas o caso correspondente

### Banco novo e vazio

No pgAdmin, crie o banco `controle_epi`, sem executar o script SQL antigo.
Com o `.env` configurado, execute:

```powershell
python -m alembic upgrade head
python -m alembic current
```

A migração cria a sequência, as tabelas, os índices e o controle de versão.
Na etapa atual, a versão esperada é `0001 (head)`.

Não execute também `backend/database/controle_epi.sql`: utilize apenas um
caminho para criar a estrutura.

### Banco existente, com tabelas e cadastros

Não execute a migração inicial de criação sobre essas tabelas.

1. Faça backup completo pelo pgAdmin, incluindo estrutura e dados.
2. Confira a conexão, os modelos e a compatibilidade:

```powershell
python -m backend.tests.teste_conexao_orm
python -m backend.tests.teste_modelo_colaborador
python -m backend.tests.teste_modelo_cartao
python -m backend.tests.teste_modelo_registro_acesso
python -m backend.tests.teste_compatibilidade_orm
python -m alembic current
```

3. Revise as diferenças, os DEFAULTs, os CHECKs e a sequência apresentados
   pelo teste. Se houver divergência, pare e investigue.
4. **Somente se o banco corresponder à migração 0001 e ainda não tiver uma
   versão registrada**, execute:

```powershell
python -m alembic stamp 0001
python -m alembic current
python -m alembic check
```

O `stamp` registra a versão em `alembic_version`; não executa a criação das
tabelas e não corrige diferenças de estrutura.

Se `current` já mostrar uma versão, não repita o `stamp` automaticamente.
Confira o histórico correspondente, especialmente após restaurar um backup.

### Consultar o SQL sem aplicá-lo

```powershell
python -m alembic upgrade head --sql
```

Com `--sql`, o comando apenas gera o texto SQL. Não copie esse SQL de criação
para executar sobre um banco já preenchido.

O downgrade da migração inicial remove as tabelas e seus dados. Não o utilize
para resolver problemas de configuração.

## Executar o sistema

Com o ambiente ativado e o banco preparado:

```powershell
python executar.py
```

Acesse [http://127.0.0.1:5000](http://127.0.0.1:5000).

Em **Colaboradores**, utilize **Novo colaborador** para cadastrar e
**Visualizar QR Code** para abrir o cartão válido.

A visualização reproduz o código salvo no banco sem emitir outro cartão e sem
depender de um PNG já existente no computador. O QR impresso no crachá deve
corresponder ao cartão válido. Identificar o colaborador não substitui a
verificação dos EPIs.

## Testes

Execute sempre pela raiz, utilizando `python -m`.

### Sem banco ou webcam

```powershell
python -m backend.tests.teste_paginas
python -m backend.tests.teste_gerador_qrcode
python -m backend.tests.teste_qrcode_imagem
```

O teste das páginas utiliza serviços simulados; não comprova a conexão real
do formulário com o PostgreSQL.

### ORM e estrutura — somente leitura

```powershell
python -m backend.tests.teste_conexao_orm
python -m backend.tests.teste_modelo_colaborador
python -m backend.tests.teste_modelo_cartao
python -m backend.tests.teste_modelo_registro_acesso
python -m backend.tests.teste_compatibilidade_orm
```

Uma tabela de acessos vazia não é erro. Nesse caso, o teste confirma a consulta,
mas não valida os relacionamentos com registros reais.

A comparação do Alembic não cobre tudo. DEFAULTs, CHECKs e sequências exigem
revisão adicional; `compare_server_default` permanece desativado.

### Backend com PostgreSQL

```powershell
python -m backend.tests.teste_banco
python -m backend.tests.teste_tabelas
python -m backend.tests.teste_colaborador
python -m backend.tests.teste_funcoes_colaborador
python -m backend.tests.teste_cadastro_com_qrcode
python -m backend.tests.teste_cartao_acesso
python -m backend.tests.teste_leitor_qrcode
python -m backend.tests.teste_registro_acesso
python -m integration_tests.teste_fluxo_completo
```

Os testes que criam dados temporários fazem sua limpeza ao final. Execute-os
apenas em um banco de desenvolvimento. O teste de fluxo utiliza resultados de
EPIs simulados: não comprova funcionamento do YOLO nem do ESP32.

### Webcam

```powershell
python -m backend.tests.teste_camera
python -m backend.tests.teste_qrcode_camera
python -m backend.tests.teste_qrcode_banco_camera
```

Nos testes de leitura, apresente o QR indicado pelo teste. O teste que integra
webcam e banco também exige PostgreSQL disponível. Ajuste `CAMERA_INDEX` se
necessário e feche outros programas que estejam usando a câmera.

## Trabalhar em outro computador

Git e cópias da pasta transportam o código, não os dados do PostgreSQL local.
Cada computador tem seu próprio banco.

Para levar os cadastros existentes, faça backup no computador de origem e
restaure no destino. Não recrie tabelas sobre uma restauração já concluída;
consulte primeiro a versão com `python -m alembic current`.

O arquivo `backend/database/controle_epi.sql` descreve a estrutura, mas não
contém os colaboradores, cartões e acessos cadastrados.

## Neon — etapa futura

Quando houver acesso autorizado ao serviço, será possível configurar
`DB_MODE=neon` e preencher `DATABASE_URL_NEON` com a URL fornecida pelo Neon,
mantendo seus parâmetros de SSL.

Trocar a URL não transfere os dados locais automaticamente. A migração dos dados
e a compatibilidade da estrutura precisam ser planejadas e verificadas.

## Segurança e versionamento

O projeto é um protótipo local, sem autenticação de administradores.
`executar.py` inicia o Flask em modo de desenvolvimento; não exponha esse
servidor nem as páginas dos cartões à internet.

Versione o código, `requirements.txt`, `alembic.ini`, os modelos, os testes e
todos os arquivos de `backend/migrations/`.

Não versione credenciais, ambiente virtual, caches, backups do banco,
QR Codes pessoais ou pesos dos modelos de visão. Mantenha exemplos de
configuração sem senhas reais.

Antes de qualquer mudança estrutural, faça backup e revise a migração.
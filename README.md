# Controle de Acesso com Verificação de EPIs

Projeto de Trabalho de Conclusão de Curso de **Tecnologia em Automação Industrial — SENAI Mariano Ferraz**.

O sistema combina identificação por **QR Code**, detecção de **capacete e óculos de proteção por visão computacional**, registro de acessos e comunicação com um protótipo físico baseado em **ESP32**.

> **Status:** integração de software validada. O fluxo QR Code + YOLO + API Flask + Render + Neon foi executado com sucesso. Os quatro cenários de uso dos EPIs foram registrados corretamente no histórico. A integração física final com MQTT, ESP32 e servo permanece em desenvolvimento.

**Ambiente prioritário: execução local no PC do SENAI.** O uso da nuvem fica como alternativa, sem ser requisito para os testes locais planejados.

**Dashboard local, após iniciar o Flask:** [http://127.0.0.1:5000](http://127.0.0.1:5000)

**Atualização:** 9 de novembro de 2026.

## Escolha do modo de uso

O projeto será utilizado tanto em casa quanto nos computadores do SENAI. Como o acesso às rotas da nuvem não está funcionando na rede utilizada no SENAI, este documento separa a operação em dois modos. A causa dessa indisponibilidade ainda não foi diagnosticada.

| O que abrir ou executar | Modo nuvem | Modo local — SENAI |
| --- | --- | --- |
| Dashboard no navegador | `https://tcc-controle-epi.onrender.com` | `http://127.0.0.1:5000` |
| Servidor Flask no PC | Não é necessário para usar o serviço já publicado | Manter rodando em um terminal |
| Banco utilizado pela API | Neon, configurado no servidor | PostgreSQL instalado no PC |
| Destino do cliente de câmera | API do Render | API local em `http://127.0.0.1:5000` |
| Webcam e YOLO | Executados no PC | Executados no PC |
| Google Colab | Não precisa ficar aberto | Não precisa ficar aberto |
| ESP32 | Somente nos testes físicos | Somente nos testes físicos |
| HiveMQ Cloud | Depende de conexão à internet | Também depende de conexão à internet |

**Importante:** mudar `DB_MODE` não muda o destino das requisições HTTP da câmera. É preciso configurar separadamente o banco usado pelo Flask e a URL usada pelo cliente da API.

O fluxo completo foi validado no modo nuvem usando webcam e inferência local, API publicada no Render e banco PostgreSQL no Neon. No PC do SENAI também foram confirmados o ambiente Python 3.10, o carregamento do modelo, a câmera integrada e a identificação de colaborador no modo local. O acionamento físico final ainda não faz parte desta validação.

## Comece aqui — PC do SENAI

Se for a primeira utilização nesse computador, siga a seção **Guia principal — preparação e execução no SENAI**, abaixo. Se o ambiente já estiver preparado, use a seção **Rotina de cada aula**.

### O que precisa ficar aberto

| Item | Para testar o software local |
| --- | --- |
| PostgreSQL | Serviço em execução; pgAdmin pode ser fechado depois da configuração |
| VS Code — terminal 1 | Servidor Flask em execução |
| Navegador | Dashboard local em `http://127.0.0.1:5000` |
| VS Code — terminal 2 | Monitoramento da câmera, quando chegar à etapa de visão |
| Colab, Roboflow e painel do Render | Não precisam ficar abertos |
| Arduino IDE e ESP32 | Não são necessários para testar somente câmera, QR, API e banco |

### Escopo confirmado deste guia

O cliente da câmera utiliza `API_BASE_URL` para escolher entre a API local e o Render. O banco é selecionado separadamente por `DB_MODE`. No ambiente local do SENAI, as migrações foram aplicadas até o estado mais recente e os testes da aplicação foram aprovados. Dependências, pesos do YOLO, `.env` e credenciais continuam específicos de cada computador e devem ser preparados conforme as seções abaixo.

## Objetivo

Verificar se um colaborador possui uma credencial cadastrada e está utilizando os EPIs exigidos antes de registrar uma decisão de acesso. A proposta integra software, visão computacional, banco de dados e automação de um mecanismo de passagem.

O QR Code identifica a credencial vinculada ao cadastro; **não comprova que quem apresenta o cartão é seu titular**. O projeto não realiza reconhecimento facial.

## Funcionalidades e estágio atual

| Componente | Situação |
| --- | --- |
| Login administrativo, sessão e logout | Implementados e testados anteriormente |
| Proteção CSRF, limitação de tentativas e cabeçalhos de segurança | Implementados, com testes aprovados anteriormente |
| Cadastro e consulta de colaboradores | Implementados |
| Geração de QR Code e impressão do crachá | Implementadas e verificadas visualmente |
| Pesquisa e filtros de colaboradores | Testados |
| Histórico de acessos com filtros e paginação | Testado |
| API de validação de QR e registro de acesso | Testada com solicitações controladas |
| Aplicação web no Render e banco Neon | Em uso |
| Modelo YOLO para capacete e óculos | Treinado e validado na webcam com quatro cenários |
| Cliente integrado de câmera, QR e API | Fluxo completo validado em ambiente local e com a API em nuvem |
| Comunicação MQTT com ESP32 e LEDs | Testada separadamente com mensagens LIBERADO e NEGADO |
| Servo e montagem física | Ensaios realizados; integração final pendente |
| Recuperação de senha por e-mail e executável local | Planejados |
| Conversão de data e hora | UTC armazenado no banco e exibido no fuso de São Paulo |

Os testes anteriores de cada componente não substituem os testes de integração nem garantem o funcionamento da versão mais recente de todo o sistema.

## Arquitetura

O processamento de vídeo ocorre no **computador conectado à webcam**, não no servidor Render.

1. **Cliente local Python:** captura vídeo, lê o QR Code, consulta a API e executa a detecção dos EPIs com YOLO.
2. **API Flask:** valida a credencial e o cadastro, aplica a regra de acesso e registra o resultado no PostgreSQL.
3. **Dashboard web:** permite administrar colaboradores, exibir crachás e consultar registros.
4. **Comunicação MQTT:** transporta comandos para o ESP32 pelo broker HiveMQ Cloud. Sua ligação com o novo fluxo de visão ainda precisa ser validada.
5. **Protótipo físico:** usa o ESP32, LEDs e servo para representar a sinalização e o mecanismo de passagem.

### Regra de acesso

Para registrar **LIBERADO**, a API exige QR/cartão válido, colaborador ativo e confirmação dos dois EPIs. As demais combinações devem resultar em **NEGADO**.

A decisão visual não deve acionar diretamente o mecanismo físico. É necessário confirmar a resposta da API e validar a comunicação com o dispositivo. Falhas de comunicação, leitura ou inferência não devem produzir uma liberação.

## Tecnologias

| Área | Tecnologias utilizadas |
| --- | --- |
| Aplicação e API | Python, Flask, Flask-WTF, Werkzeug |
| Interface web | Jinja, HTML, CSS, JavaScript e Tailwind CSS |
| Banco de dados | PostgreSQL, psycopg2, SQLAlchemy e Alembic |
| Visão computacional | OpenCV, Ultralytics YOLO26n e PyTorch |
| Preparação e treinamento | Roboflow, Google Colab e Google Drive |
| Hospedagem | Render e Neon |
| IoT | MQTT, HiveMQ Cloud, ESP32 e Arduino IDE |
| Controle de versão | Git e GitHub Desktop |

O frontend utiliza templates Flask/Jinja; não depende de React. Node.js/npm são utilizados na compilação dos estilos Tailwind.

## Organização dos componentes

Os caminhos abaixo representam os principais componentes documentados, não uma listagem completa do repositório.

| Caminho | Finalidade |
| --- | --- |
| `backend/app/web.py` | Aplicação Flask, páginas e endpoints |
| `backend/app/banco.py` | Operações de acesso aos dados |
| `backend/app/cliente_api.py` | Comunicação do cliente local com a API |
| `backend/app/leitor_qrcode.py` | Detecção e leitura do QR Code |
| `backend/app/monitoramento_camera.py` | Cliente integrado de câmera, YOLO e API |
| `backend/tests/` | Testes automatizados dos componentes |
| `frontend/templates/` | Templates HTML/Jinja |
| `frontend/static/` | CSS, JavaScript e demais arquivos estáticos |
| `frontend/styles/input.css` | Entrada da compilação Tailwind |
| `vision/teste_modelo_epi_camera.py` | Teste visual isolado do modelo treinado |
| `vision/modelos/` | Pesos utilizados localmente na inferência |
| `storage/qrcodes/` | Arquivos de QR Code gerados localmente |
| `arduino/controle_epi_esp32/` | Firmware e configuração local do ESP32 |

## Ambiente e configuração

### Requisitos do cliente local

- Windows com Python 3.10 e ambiente virtual do projeto.
- Webcam disponível e não ocupada por outro programa.
- Dependências Python do projeto, incluindo OpenCV, PyTorch e Ultralytics.
- Peso treinado disponível no caminho indicado abaixo.
- Acesso à API configurada para os testes integrados.

Nos ensaios documentados, a inferência local foi executada em CPU. O treinamento ocorreu no Colab com GPU Tesla T4. Não é necessário manter o Colab conectado para utilizar localmente o peso já baixado.

As dependências da aplicação web e do cliente de visão têm necessidades diferentes: não incluir automaticamente OpenCV, PyTorch ou Ultralytics na instalação do Render. Utilizar os arquivos de dependências mantidos para cada ambiente.

### Ambiente virtual

Execute os comandos na raiz do projeto. Se o ambiente virtual já existir, apenas ative-o:

```powershell
.\venv\Scripts\Activate.ps1
```

Em uma instalação nova, crie o ambiente antes de ativá-lo:

```powershell
py -3.10 -m venv venv
.\venv\Scripts\Activate.ps1
```

Instale as dependências usando os manifestos presentes na versão do repositório que será executada. O ambiente de treinamento documentado utilizou `ultralytics==8.4.183`; preserve a compatibilidade com os pesos e registre alterações de versão.

### Configuração privada

As configurações locais são carregadas de um arquivo `.env` na raiz do projeto. Entre as variáveis utilizadas nos componentes documentados estão:

| Variável | Uso |
| --- | --- |
| `DB_MODE` | Seleção entre `local` e `neon` |
| `DATABASE_URL_LOCAL` | Conexão PostgreSQL local |
| `DATABASE_URL_NEON` | Conexão PostgreSQL no Neon |
| `SECRET_KEY` | Chave da sessão Flask |
| `ADMIN_USERNAME` | Identificação do administrador |
| `ADMIN_PASSWORD_HASH` | Hash da senha administrativa |
| `SESSION_COOKIE_SECURE` | Uso de cookie seguro no ambiente HTTPS |
| `API_KEY` | Autenticação das solicitações protegidas à API |
| `API_BASE_URL` | Endereço da API usada pelo cliente da câmera |
| `CAMERA_INDEX` | Índice da webcam, normalmente `0` |

Para o modo local, use `API_BASE_URL=http://127.0.0.1:5000`. Para o modo nuvem, use `API_BASE_URL=https://tcc-controle-epi.onrender.com`. Os parâmetros MQTT devem seguir os nomes efetivamente lidos pelo firmware e pelos módulos atuais.

Não publicar `.env`, `secrets.h`, senhas, chaves de API ou URLs de banco com credenciais. Exemplos de configuração devem conter somente valores fictícios. Credenciais expostas devem ser substituídas.

### Peso do modelo

O cliente integrado documentado procura o seguinte arquivo:

```text
vision/modelos/controle_epi_yolo26n_webcam_v3_best.pt
```

O arquivo deve conter o modelo treinado para as cinco classes do projeto, não somente o modelo genérico de origem. Se o peso não estiver no repositório, obtê-lo com a equipe responsável e colocá-lo nesse caminho.

## Guia principal — preparação e execução no SENAI

Neste modo, Flask, PostgreSQL e cliente de câmera ficam no mesmo computador. O dashboard e as solicitações da câmera não devem depender do Render nem do Neon.

### Etapa inicial — obter o projeto e conferir o computador

No GitHub Desktop, selecione o repositório. Se ainda não estiver no PC, use **File → Clone repository** e escolha uma pasta permitida no laboratório. Se já estiver clonado, confira as alterações locais antes de atualizar; use **Fetch origin** e, quando houver commits remotos disponíveis, **Pull origin**. Fetch sozinho não aplica as alterações à cópia de trabalho.

Abra o projeto no VS Code pelo menu **Repository → Open in Visual Studio Code**, quando disponível, ou por **Arquivo → Abrir Pasta** no VS Code. Abra a pasta que contém `backend`, `frontend` e `vision`, não somente uma delas.

Em **Terminal → Novo Terminal**, confira o Python:

```powershell
py -3.10 --version
```

Se não estiver disponível, peça a instalação autorizada ao responsável pelo laboratório. Os comandos seguintes devem ser executados na raiz do projeto, independentemente de a pasta estar em `C:\TCC_Controle_EPI` ou em outro caminho.

### Arquivos e dados que não vêm necessariamente pelo GitHub

| Item | Providência |
| --- | --- |
| `.env` | Criar configuração local; não enviar segredos ao Git |
| `venv/` | Criar nesse computador e instalar as dependências |
| Peso v3 `.pt` | Se não estiver versionado, transferir a cópia treinada de uma origem confiável |
| Banco PostgreSQL | Preparar banco e tabelas; dados não são sincronizados pelo Git |
| QR de teste | Gerar pelo cadastro local, após preparar o banco |
| `secrets.h` do ESP32 | Necessário somente ao preparar o firmware; não é requisito para o teste de câmera |
| Dataset e imagens de treino | Não são necessários para inferência com o peso pronto |

A lista exata de arquivos ignorados depende do `.gitignore` atual. O peso esperado é `vision/modelos/controle_epi_yolo26n_webcam_v3_best.pt`. Para conferir sua presença:

```powershell
Test-Path .\vision\modelos\controle_epi_yolo26n_webcam_v3_best.pt
```

O resultado precisa ser `True` antes de abrir o cliente integrado. Não substitua o peso treinado pelo `yolo26n.pt` genérico.

### Ambiente virtual e dependências

Se `venv` ainda não existir:

```powershell
py -3.10 -m venv venv
```

Ative-o em cada terminal utilizado:

```powershell
.\venv\Scripts\Activate.ps1
```

Se a política do computador impedir a ativação, não altere as regras do laboratório por conta própria. É possível chamar diretamente o Python do ambiente, por exemplo:

```powershell
.\venv\Scripts\python.exe --version
```

Nos demais comandos, esse caminho pode substituir `python`, sem necessidade de ativação.

**Instalação de dependências — conferir o arquivo real:** localize o manifesto da aplicação local e, se houver, o manifesto separado da visão. O manifesto usado apenas no Render pode não incluir YOLO/OpenCV/PyTorch. Se o repositório possuir `requirements.txt` na raiz e ele for o manifesto correto para o ambiente local, utilize:

```powershell
python -m pip install -r requirements.txt
```

Não execute esse comando supondo que o arquivo existe ou contém todas as dependências. Instale os complementos de visão conforme o manifesto da versão atual. Antes de prosseguir, confira:

```powershell
python -c "import flask, cv2, torch, ultralytics, psycopg2, dotenv; print('Importacoes principais: OK')"
python -m pip check
```

Essas verificações conferem imports e dependências instaladas, não validam toda a aplicação. Se ocorrer `ModuleNotFoundError`, registre o erro e confira o manifesto antes de instalar versões aleatórias.

### Preparação do PostgreSQL e arquivos estáticos

Antes da primeira execução:

- Obtenha a versão atual do projeto pelo GitHub Desktop ou por uma cópia autorizada.
- Instale Python 3.10, PostgreSQL e as dependências do projeto, com autorização para o computador do laboratório.
- Crie o ambiente virtual nesse PC; não copie a pasta `venv` de outro computador.
- Disponibilize o peso v3 no caminho esperado.
- Prepare o banco local `controle_epi`, com o esquema correspondente à versão do projeto. Utilize as migrações ou o procedimento de banco mantido no repositório; criar somente o banco vazio não cria as tabelas.
- Configure credenciais administrativas e uma chave de API específicas para o ambiente de testes.
- Tenha o CSS compilado disponível. Node.js é necessário se for recompilar o Tailwind, não apenas para visualizar o CSS já gerado.

O esquema e os comandos exatos de inicialização/migração devem ser conferidos nos arquivos atuais do repositório antes de preparar um banco novo. Este documento não presume um script de inicialização que não foi verificado.

### 1. Configurar o banco e a sessão locais

No `.env` local, use a conexão do PostgreSQL desse computador. Exemplo ilustrativo, com valores que precisam ser substituídos:

```dotenv
# Banco deste computador: substituir usuario e senha
DB_MODE=local
DATABASE_URL_LOCAL="postgresql://USUARIO_LOCAL:SENHA_LOCAL@127.0.0.1:5432/controle_epi"

# Credenciais administrativas locais
SECRET_KEY="SUBSTITUA_POR_CHAVE_ALEATORIA"
ADMIN_USERNAME="admin"
ADMIN_PASSWORD_HASH="SUBSTITUA_PELO_HASH_GERADO"

# API de teste local: cliente e servidor precisam usar a mesma chave
API_KEY="SUBSTITUA_POR_OUTRA_CHAVE_ALEATORIA"

# HTTP local e webcam
SESSION_COOKIE_SECURE=false
CAMERA_INDEX=0
API_BASE_URL="http://127.0.0.1:5000"
```

Esse é um exemplo-base, não uma configuração pronta. Substitua credenciais, chaves e conexão do banco pelos valores exclusivos do computador.

Execute o comando abaixo duas vezes, separadamente, para gerar valores distintos para `SECRET_KEY` e `API_KEY`. Guarde os resultados somente na configuração privada:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Para gerar o hash da senha administrativa, com Werkzeug instalado:

```powershell
python -c "from getpass import getpass; from werkzeug.security import generate_password_hash; print(generate_password_hash(getpass('Senha administrativa: ')))"
```

Cole o hash em `ADMIN_PASSWORD_HASH`, entre aspas. Para entrar no dashboard, digite a senha escolhida, não o hash. Use credenciais de teste no computador compartilhado. Um hash existente pode ser reutilizado, mas isso também reutiliza a mesma senha.

A senha de `DATABASE_URL_LOCAL` é do usuário PostgreSQL e não precisa ser igual à senha administrativa. Caracteres especiais na senha da URL precisam de codificação adequada.

Antes de fazer commit, confira:

```powershell
git ls-files -- .env
git check-ignore -v .env
```

O primeiro comando não deve listar `.env`; o segundo deve indicar uma regra que o ignora. Se o arquivo já estiver versionado ou não estiver ignorado, interrompa o commit e corrija a proteção. Não publique seu conteúdo para pedir ajuda. Um `.env` ignorado e não versionado permanece específico de cada computador e não é sincronizado por commit/push/pull.

`SESSION_COOKIE_SECURE=false` é destinado ao desenvolvimento local por HTTP. No ambiente publicado por HTTPS, mantenha a configuração de cookie seguro. Não desative login, CSRF ou autenticação de API para fazer o modo local funcionar.

### 2. Apontar o cliente de câmera para o Flask local

O endereço-base deve ser:

```text
http://127.0.0.1:5000
```

O módulo `backend/app/cliente_api.py` lê a variável `API_BASE_URL`. Para o modo local, configure:

```dotenv
API_BASE_URL="http://127.0.0.1:5000"
```

Para utilizar a API publicada:

```dotenv
API_BASE_URL="https://tcc-controle-epi.onrender.com"
```

A `API_KEY` utilizada pelo cliente deve corresponder à esperada pela API escolhida. Reinicie o processo da câmera após alterar a configuração.

### 3. Abrir o servidor — terminal 1

Com o serviço PostgreSQL iniciado, abra um terminal na raiz do projeto:

```powershell
.\venv\Scripts\Activate.ps1
python -m flask --app backend.app.web:criar_app run --host 127.0.0.1 --port 5000
```

O comando utiliza a fábrica `criar_app` documentada em `web.py`. Mantenha o terminal aberto. Não inicie ao mesmo tempo outro servidor na mesma porta.

Este é um servidor de desenvolvimento restrito ao próprio computador, não uma configuração de produção ou de exposição à rede do laboratório.

### 4. Abrir o dashboard local

No navegador desse mesmo PC, abra:

- Dashboard: [http://127.0.0.1:5000](http://127.0.0.1:5000)
- Verificação de disponibilidade: [http://127.0.0.1:5000/healthz](http://127.0.0.1:5000/healthz)

Faça login com as credenciais locais. A resposta de `/healthz` confirma a disponibilidade dessa rota, mas não comprova que o banco ou o fluxo de acesso funcionam.

**Os bancos são independentes.** Colaboradores e QR Codes cadastrados no Neon não aparecem automaticamente no PostgreSQL local. Para o teste, cadastre um colaborador local e utilize o QR gerado nesse ambiente. Os registros locais também não são sincronizados automaticamente para a nuvem.

### 5. Abrir a câmera — terminal 2

No VS Code, abra **Terminal → Novo Terminal**, deixando o terminal do Flask em execução. Na raiz do projeto:

```powershell
.\venv\Scripts\Activate.ps1
python -m backend.app.monitoramento_camera
```

Primeiro confirme a abertura da câmera sem apresentar QR. Depois, nos ensaios orientados, apresente a credencial local de teste e confira os resultados no dashboard local.

Não execute simultaneamente o teste isolado de visão e o monitoramento integrado, pois ambos tentariam utilizar a webcam.

### Encerrar a execução local

- Na janela da câmera, pressione **Q** ou **Esc**.
- No terminal do Flask, pressione **Ctrl+C**.
- Fechar apenas a aba do navegador não encerra o servidor nem o cliente de câmera.

### O que continua dependendo de internet?

Com dependências, pesos, arquivos estáticos e banco já preparados, o modo local tem como objetivo permitir os testes de câmera, QR, API e dashboard sem acessar os serviços de nuvem. Essa independência ainda precisa ser confirmada na instalação do SENAI, inclusive verificando referências externas nos templates e eventuais integrações acionadas pelas rotas.

**HiveMQ Cloud não se torna local ao mudar `DB_MODE`.** Se a rede não permitir a conexão MQTT, mantenha o teste restrito ao software, sem acionamento físico. Um broker local seria uma configuração adicional, ainda não implementada e não necessária para iniciar os testes do YOLO com a API local. Não contorne restrições da rede do SENAI; solicite apoio à equipe responsável quando necessário.

Se a API atual publicar MQTT durante o registro, a forma de desabilitar ou isolar essa integração precisa ser conferida no módulo real antes de afirmar que o fluxo funciona sem internet.

### Ao trocar de computador ou voltar à nuvem

- Atualize o código, mas mantenha segredos fora do Git.
- Confira a existência do peso, das dependências e o índice da webcam.
- Confira a URL do cliente e a chave da API do ambiente escolhido.
- No Flask local, confira `DB_MODE` e a conexão PostgreSQL local.
- Use o QR cadastrado no banco atendido pela API selecionada.
- Não deixe senhas de produção em PCs compartilhados; siga as regras do laboratório para remover configurações privadas e encerrar sessões.

## Rotina de cada aula — ambiente já preparado

Use este resumo somente depois de concluir as configurações anteriores.

1. Atualize o código sem descartar alterações locais. Confira se o `.env` continua apontando para o banco e a API locais.
2. Confirme que o serviço PostgreSQL está iniciado.
3. Abra o terminal 1, ative o ambiente e inicie o Flask:

```powershell
.\venv\Scripts\Activate.ps1
python -m flask --app backend.app.web:criar_app run --host 127.0.0.1 --port 5000
```

4. Acesse `http://127.0.0.1:5000` e faça login.
5. Abra o terminal 2, ative o ambiente e inicie a câmera:

```powershell
.\venv\Scripts\Activate.ps1
python -m backend.app.monitoramento_camera
```

6. Faça somente o cenário de teste combinado para aquela etapa. Nos primeiros ensaios, mantenha o acionamento físico desabilitado.
7. Ao terminar, encerre a câmera com **Q**, o Flask com **Ctrl+C** e faça commit apenas dos arquivos adequados, nunca de segredos.

### Checklist para o primeiro teste integrado local

- [ ] Ambiente virtual e imports principais funcionando.
- [ ] Peso v3 presente no caminho esperado.
- [ ] PostgreSQL local com o esquema correto.
- [ ] `.env` configurado e protegido contra versionamento.
- [ ] URL efetivamente utilizada pelo cliente aponta para `127.0.0.1:5000`.
- [ ] API local e cliente utilizam a mesma chave.
- [ ] Login e página de colaboradores funcionam localmente.
- [ ] Colaborador e QR de teste criados no banco local.
- [ ] Câmera abre e encerra sem apresentar QR.
- [ ] Dependências de MQTT verificadas antes de registrar uma tentativa.

**Estado confirmado até esta atualização:** ambiente Python 3.10, modelo v3, câmera, banco local, migrações, login, páginas e identificação de colaborador foram verificados no PC do SENAI. Os quatro cenários completos de EPI foram validados usando a API em nuvem e o colaborador de teste Ricardo.

## Alternativa — utilização com a nuvem

Quando houver acesso permitido e funcional aos serviços externos:

- Para consultar o site, abra [o dashboard no Render](https://tcc-controle-epi.onrender.com). Não é necessário iniciar o Flask local.
- Para usar a câmera com a nuvem, aponte a URL do cliente para `https://tcc-controle-epi.onrender.com`, configure sua chave autorizada e execute `python -m backend.app.monitoramento_camera` no ambiente virtual local.
- O servidor publicado utiliza sua própria configuração de banco Neon. Alterar o `.env` do PC não modifica as variáveis do Render.
- A inferência continua no computador. Colab não precisa ficar conectado.
- Utilize a credencial cadastrada no banco atendido pela API escolhida; bancos local e Neon não sincronizam automaticamente.

## Testes de verificação

### Verificação de sintaxe

```powershell
python -m py_compile backend/app/monitoramento_camera.py
```

**Resultado confirmado:** comando encerrado sem erros. Essa verificação não carrega a câmera nem comprova a comunicação com a API.

### Cliente integrado

```powershell
python -m backend.app.monitoramento_camera
```

**Resultado confirmado:** o modelo v3 foi carregado, a câmera abriu corretamente, o QR Code identificou o colaborador e a API registrou as decisões no histórico. Pressione **Q** ou **Esc**, com a janela da câmera ativa, para encerrar.

O monitoramento aplica correção automática de iluminação em ambientes escuros antes da leitura do QR e da inferência. A iluminação frontal continua recomendada, pois correção digital excessiva pode aumentar ruído e prejudicar a detecção de óculos transparentes.

### Validação integrada realizada em 9 de novembro de 2026

O colaborador de teste Ricardo (`COL-000006`) foi identificado por QR Code e submetido aos quatro cenários:

| Cenário | Capacete | Óculos | Resultado |
| --- | --- | --- | --- |
| Sem EPIs | Não detectado | Não detectado | NEGADO |
| Somente capacete | Detectado | Não detectado | NEGADO |
| Somente óculos de proteção | Não detectado | Detectado | NEGADO |
| Capacete e óculos de proteção | Detectado | Detectado | LIBERADO |

Também foram realizados três testes consecutivos com os dois EPIs para observar a velocidade. Todos foram liberados e registrados corretamente. A resposta visual ocorreu rapidamente após a confirmação temporal dos quadros.

O histórico do Render/Neon exibiu QR válido, estado de cada EPI, resultado, motivo e data/hora. As datas permanecem armazenadas com fuso no PostgreSQL e são convertidas para `America/Sao_Paulo` na interface.

### Teste visual isolado

```powershell
python -m vision.teste_modelo_epi_camera
```

Esse teste mostra as detecções e suas confianças. Ele não substitui a regra de acesso e não comprova uma liberação física.

### Testes da aplicação web

Exemplos já utilizados no desenvolvimento:

```powershell
python -m backend.tests.teste_login
python -m backend.tests.teste_paginas
python -m backend.tests.teste_filtros_acessos
python -m backend.tests.teste_filtros_colaboradores
python -m backend.tests.teste_limite_login
python -m backend.tests.teste_paginas_erro
python -m backend.tests.teste_cabecalhos_seguranca
```

Após a integração e o ajuste de fuso horário, os testes `teste_login`, `teste_paginas` e `teste_filtros_acessos` foram executados novamente e aprovados. Antes de executá-los em outra versão, confira seus requisitos e o isolamento do banco de testes.

### Compilação dos estilos

Após alterações que exijam a atualização do CSS gerado:

```powershell
npm run tailwind:build
```

## API

| Endpoint | Método | Finalidade |
| --- | --- | --- |
| `/healthz` | GET | Verificação leve de disponibilidade da aplicação |
| `/api/status` | GET | Consulta de status da API |
| `/api/validar-qrcode` | POST | Validação da credencial apresentada |
| `/api/registrar-acesso` | POST | Registro da tentativa e retorno da decisão |

Os endpoints de validação e registro utilizam autenticação por `Authorization: Bearer <API_KEY>`. O acesso administrativo usa sessão própria; não confundir essas duas formas de autenticação.

Os exemplos e formatos de chamada devem acompanhar `backend/app/cliente_api.py` e `backend/app/web.py`. Um HTTP **201** confirma a criação do registro, não que o acesso foi liberado: é necessário conferir `registro.resultado`.

## Modelo YOLO e dataset

### Classes

| Classe | Significado |
| --- | --- |
| `pessoa` | Pessoa detectada no enquadramento |
| `capacete` | Capacete de proteção detectado |
| `sem_capacete` | Região anotada como ausência de capacete |
| `oculos_protecao` | Óculos de proteção detectados |
| `sem_oculos` | Região anotada como ausência de óculos |

### Preparação e treinamento

O modelo inicial foi refinado após apresentar instabilidade na detecção de óculos. Foram coletadas 400 imagens da webcam em quatro situações: sem EPIs, somente capacete, somente óculos e capacete com óculos.

| Dataset | Treino | Validação | Teste | Total |
| --- | ---: | ---: | ---: | ---: |
| Webcam v2 | 280 | 80 | 40 | 400 |
| Webcam v3 | 322 | 80 | 40 | 442 |

Na v3, foram adicionadas 42 imagens ao treino, sendo 21 com óculos e 21 sem óculos. As imagens de teste permaneceram as mesmas da v2.

O treinamento v2 partiu de `yolo26n.pt`, com configuração de até 60 épocas, imagens de 640 pixels e GPU Tesla T4. O refinamento v3 partiu dos pesos da v2, com treinamento adicional de 30 épocas.

Duas anotações poligonais incompatíveis com o formato de caixas foram corrigidas no download local do dataset. Isso não confirma que a origem no Roboflow foi corrigida; novos exports precisam ser validados antes de treinar.

### Resultados no conjunto de teste

Avaliações realizadas sobre **40 imagens e 119 instâncias anotadas**:

| Métrica | Modelo v2 | Modelo v3 |
| --- | ---: | ---: |
| Precisão média | 0,9636 | 0,9624 |
| Recall médio | 0,9900 | 0,9900 |
| mAP50 | 0,9823 | 0,9739 |
| mAP50–95 | 0,6489 | 0,6577 |

A v3 melhorou o mAP50–95 geral, mas não todas as métricas. O mAP50 da classe `sem_oculos` passou de aproximadamente 0,934 para 0,903.

**Esses resultados não significam 97,4% de acerto na operação real.** O conjunto é pequeno e foi produzido no contexto da webcam do protótipo. Permanecem pendentes ensaios independentes com outras pessoas e condições. Imagens muito semelhantes da mesma sequência devem ser consideradas na análise de possível vazamento entre treino, validação e teste.

## Verificação temporal dos EPIs

O código integrado preparado utiliza inicialmente:

- Confiança mínima de pessoa: `0.50`.
- Confiança mínima de EPI: `0.60`.
- Rejeição de classe de ausência concorrente a partir de `0.25`.
- Cinco quadros consecutivos com os dois EPIs confirmados.
- Prazo de verificação de dez segundos.
- Verificação de uma única pessoa e associação espacial aproximada dos EPIs à sua região superior.
- Controle básico para evitar registros repetidos durante uma mesma tentativa.

Esses parâmetros são experimentais, não limites certificados de segurança. A associação espacial é uma heurística: não equivale a rastreamento confiável da identidade nem garante que um objeto detectado esteja corretamente vestido.

## MQTT e protótipo físico

A comunicação documentada utiliza HiveMQ Cloud com TLS, porta `8883`, e o tópico:

```text
tcc/controle_epi/acesso/comando
```

Exemplo de mensagem de teste utilizada no desenvolvimento:

```json
{
  "resultado": "LIBERADO",
  "registro_id": 1,
  "origem": "TESTE_HIVEMQ"
}
```

O ESP32 recebeu mensagens de liberação e negação, e os LEDs foram testados separadamente. O firmware utiliza configuração privada em `secrets.h`; manter somente um exemplo sem credenciais no controle de versão.

Antes de ligar o fluxo YOLO ao servo, validar a autorização de publicação, mensagens duplicadas ou antigas, perda de rede, reconexão e comportamento seguro do mecanismo. Não publicar comandos de teste em um atuador em operação sem controle da equipe.

## Limitações e próximas validações

- Verificar detecções contraditórias, oscilação, múltiplas pessoas e tempo limite.
- Confirmar que falhas de API ou inferência não gerem liberação.
- Ampliar os ensaios com outras pessoas, distâncias, iluminações e webcams.
- Refinar a distinção entre óculos de proteção e óculos de grau.
- Definir e verificar o registro de tentativas com QR inválido no histórico.
- Validar a integração completa com MQTT, ESP32 e servo.
- Ampliar a avaliação independente do modelo quando houver condições.
- Preparar posteriormente o executável local, a recuperação de senha por e-mail e melhorias adicionais de interface.

Nos ensaios visuais já ocorreram falsos positivos e alternâncias na detecção de óculos, especialmente com pouca iluminação e rotação do rosto. A melhora observada com iluminação frontal não elimina a necessidade de testes.

Este projeto é um **protótipo acadêmico**. Não deve ser usado como único mecanismo de proteção de pessoas, certificação de uso de EPI ou controle de acesso industrial real sem avaliação técnica e medidas adicionais apropriadas.

## Equipe

- Heitor Lima Quaia
- Gustavo Luiz de Souza
- Emanuel Feitosa de Paula
- Gustavo Ferreira de Souza

**Instituição:** SENAI Mariano Ferraz  
**Curso:** Tecnologia em Automação Industrial

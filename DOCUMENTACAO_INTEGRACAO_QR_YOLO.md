# Documentação da Integração QR Code e YOLO

## Controle de Acesso com Verificação de EPIs

**Instituição:** SENAI Mariano Ferraz  
**Curso:** Tecnologia em Automação Industrial  
**Data da validação:** 9 de novembro de 2026

## 1. Objetivo

Esta etapa teve como objetivo integrar a identificação do colaborador por QR Code com a verificação automática de capacete e óculos de proteção. A decisão é enviada à API Flask, registrada no PostgreSQL e apresentada no histórico administrativo.

## 2. Componentes envolvidos

- Webcam conectada ao computador;
- Python 3.10 e ambiente virtual;
- OpenCV para captura e leitura da câmera;
- Modelo Ultralytics YOLO26n treinado para o projeto;
- Peso `vision/modelos/controle_epi_yolo26n_webcam_v3_best.pt`;
- API Flask publicada no Render;
- PostgreSQL hospedado no Neon;
- Dashboard administrativo;
- QR Code vinculado ao cadastro do colaborador.

O treinamento do modelo foi realizado previamente no Google Colab. O Colab não precisa permanecer aberto durante a utilização, pois a inferência ocorre localmente com o peso treinado.

## 3. Classes do modelo

O modelo trabalha com cinco classes:

1. `pessoa`;
2. `capacete`;
3. `oculos_protecao`;
4. `sem_capacete`;
5. `sem_oculos`.

## 4. Fluxo validado

1. A webcam captura os quadros.
2. O programa aguarda a apresentação de um QR Code.
3. A API valida a credencial e retorna os dados do colaborador.
4. O terminal apresenta ID, nome, matrícula, setor e função.
5. O YOLO verifica a presença de uma pessoa, capacete e óculos.
6. O resultado precisa permanecer consistente durante quadros consecutivos.
7. A API registra a tentativa como `LIBERADO` ou `NEGADO`.
8. O histórico exibe o estado do QR Code, dos EPIs, o resultado, o motivo e a data/hora.

## 5. Colaborador utilizado

| Campo | Valor de teste |
| --- | --- |
| Nome | Ricardo |
| Matrícula | COL-000006 |
| Setor | Automação |
| Função | Analista |

Nenhuma credencial, chave de API ou endereço privado de banco deve ser incluído na documentação ou no repositório.

## 6. Cenários executados

| Cenário | Detecção esperada | Resultado obtido |
| --- | --- | --- |
| Sem capacete e sem óculos | Ausência dos dois EPIs | NEGADO |
| Somente capacete | Óculos ausentes | NEGADO |
| Somente óculos de proteção | Capacete ausente | NEGADO |
| Capacete e óculos de proteção | Ambos presentes | LIBERADO |

Os quatro resultados foram registrados corretamente. Também foram realizados três ensaios consecutivos com todos os EPIs para avaliar o tempo de resposta; todos foram liberados rapidamente.

## 7. Resultados observados na câmera

Durante os ensaios registrados, foram observadas detecções com confiança suficiente para a regra configurada:

| Cenário | Exemplos de confiança observada |
| --- | --- |
| Sem EPIs | pessoa 0,90; sem capacete 0,92; sem óculos 0,71 |
| Somente capacete | pessoa 0,91; capacete 0,78; sem óculos 0,63 |
| Somente óculos | pessoa 0,92; sem capacete 0,87; óculos 0,76 |
| Todos os EPIs | pessoa 0,95; capacete 0,87; óculos 0,71 |

Esses valores documentam os ensaios realizados e não representam garantias universais de desempenho.

## 8. Melhoria de iluminação

A imagem obtida originalmente pelo OpenCV estava mais escura que a imagem exibida por aplicativos de videoconferência. Foi incorporada uma correção automática de iluminação baseada no brilho da região central do quadro.

A correção é aplicada antes da leitura do QR Code e da inferência do YOLO. O resultado melhorou a visibilidade do rosto e dos EPIs, mas não substitui iluminação frontal adequada. Ganho excessivo pode aumentar ruído e prejudicar a identificação de objetos transparentes.

## 9. Correção de data e hora

O Render e o Neon utilizam UTC. Por isso, uma tentativa realizada em São Paulo às 22:41 do dia 9 aparecia inicialmente como 01:41 do dia 10.

A aplicação foi ajustada para:

- manter datas com fuso no PostgreSQL;
- converter a apresentação para `America/Sao_Paulo`;
- usar UTC−3 como alternativa em sistemas Windows sem base de fusos disponível;
- aplicar a mesma formatação no dashboard e no histórico.

Após o deploy, os registros antigos e novos passaram a ser exibidos com a data e o horário corretos de São Paulo.

## 10. Testes de regressão

Após as alterações, foram executados e aprovados:

```powershell
python -m py_compile backend/app/web.py
python -m backend.tests.teste_paginas
python -m backend.tests.teste_login
python -m backend.tests.teste_filtros_acessos
```

A conversão de horário também foi verificada com uma data UTC controlada:

```text
UTC: 2026-11-10 01:41:54+00:00
São Paulo: 09/11/2026 22:41:54
```

## 11. Resultado da etapa

A integração de software foi aprovada:

- QR Code validado;
- colaborador identificado;
- modelo YOLO carregado;
- câmera funcionando;
- quatro combinações de EPIs reconhecidas;
- decisões registradas pela API;
- dados persistidos no Neon;
- histórico consultado no Render;
- horário local corrigido;
- testes de regressão aprovados.

## 12. Pendências

- Integrar a decisão final ao MQTT;
- validar a entrega do comando no HiveMQ;
- integrar ESP32, LEDs e servo ao fluxo completo;
- definir comportamento seguro para falha de internet ou MQTT;
- realizar testes com outras pessoas e condições de iluminação;
- melhorar a distinção entre óculos de grau e óculos de proteção;
- implementar recuperação de senha;
- avaliar geração do executável local.

## 13. Observação de segurança

O projeto é um protótipo acadêmico. A detecção por visão computacional não deve ser usada como única medida de segurança ocupacional ou como substituta da inspeção e dos procedimentos exigidos no ambiente industrial.

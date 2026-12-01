# GrowTube

O **GrowTube** é uma aplicação web de apoio à criação de conteúdo para YouTube. A plataforma pesquisa vídeos por tema ou canal, reúne métricas e transcrições, analisa thumbnails e textos com modelos de inteligência artificial e transforma os resultados em recomendações práticas por meio de um chat.

O projeto foi desenvolvido com finalidade acadêmica e demonstra a integração entre desenvolvimento web, banco de dados, APIs externas e modelos de IA executados localmente.

## Objetivo do projeto

Criadores de conteúdo precisam consultar diversas fontes para entender como outros vídeos abordam um tema. O GrowTube centraliza essa pesquisa em um único fluxo:

1. pesquisa até dez vídeos no YouTube;
2. coleta metadados como título, descrição, canal, duração, visualizações, curtidas e número de inscritos;
3. tenta recuperar e armazenar em cache as transcrições disponíveis;
4. identifica elementos visuais presentes nas thumbnails;
5. analisa títulos, descrições e transcrições;
6. persiste buscas, vídeos, análises e conversas;
7. permite conversar com a **GrowTube AI** para comparar os resultados e obter sugestões de conteúdo.

O sistema não promete prever o sucesso de um vídeo. Seu propósito é organizar evidências e apoiar decisões sobre temas, formatos, títulos, thumbnails, público-alvo, diferenciação e chamadas para ação.

## Principais funcionalidades

- cadastro, login e logout de usuários;
- sessões autenticadas com validade de 30 dias;
- pesquisa por palavra-chave, nome do canal ou ID do canal;
- ordenação por relevância ou número de visualizações;
- consulta de até dez vídeos por pesquisa usando a YouTube Data API v3;
- exibição de métricas e informações dos vídeos;
- obtenção de transcrições em português ou inglês, quando disponíveis;
- cache local de transcrições e proteção contra bloqueios temporários por IP;
- análise local de thumbnails com o modelo `qwen2.5vl:3b`;
- análise local de títulos, descrições e transcrições com o modelo `qwen3:4b`;
- chat contextual com a API Gemini;
- histórico das dez pesquisas mais recentes de cada usuário;
- recuperação dos resultados e das conversas de uma pesquisa anterior;
- interface responsiva para computadores e dispositivos móveis.

## Como o GrowTube funciona

```mermaid
flowchart LR
    U[Usuário] --> F[React + Vite]
    F --> A[FastAPI]
    A --> Y[YouTube Data API]
    A --> T[Serviço de transcrições]
    A --> O[Ollama]
    O --> QV[Qwen 2.5 VL]
    O --> QT[Qwen 3]
    A --> G[Gemini API]
    A --> D[(MySQL)]
```

Ao realizar uma pesquisa, o backend consulta o YouTube e processa os vídeos sequencialmente. As transcrições são obtidas primeiro; depois, o Qwen analisa as thumbnails, os títulos, as descrições e as transcrições. Os dados consolidados são salvos no MySQL.

A mensagem inicial exibida ao concluir a pesquisa não chama o Gemini. A API do Gemini só é utilizada quando o usuário envia uma pergunta no chat, momento em que recebe o contexto da pesquisa, as análises realizadas e as mensagens anteriores.

## Tecnologias utilizadas

### Frontend

| Tecnologia | Uso no projeto |
|---|---|
| React | Construção da interface em componentes |
| TypeScript | Tipagem estática do código da interface |
| Vite | Servidor de desenvolvimento e geração do build |
| React Markdown | Renderização das respostas formatadas do chat |
| Lucide React | Ícones da interface |
| CSS | Layout responsivo e identidade visual |

### Backend e dados

| Tecnologia | Uso no projeto |
|---|---|
| Python | Linguagem utilizada no backend |
| FastAPI | API REST, autenticação e orquestração das análises |
| Uvicorn | Servidor ASGI da aplicação Python |
| Pydantic | Validação das requisições da API |
| HTTPX | Requisições assíncronas às APIs e ao Ollama |
| PyMySQL | Comunicação com o banco de dados |
| MySQL 8.4 | Persistência de usuários, sessões, pesquisas, vídeos e chats |
| Docker Compose | Inicialização e configuração do banco MySQL |
| youtube-transcript-api | Recuperação de transcrições públicas |

### APIs e inteligência artificial

| Serviço ou modelo | Responsabilidade |
|---|---|
| YouTube Data API v3 | Pesquisa de vídeos, canais, metadados e estatísticas |
| Ollama | Execução local dos modelos Qwen |
| Qwen 2.5 VL 3B | Identificação de pessoas, objetos, textos, cores e composição das thumbnails |
| Qwen 3 4B | Análise estruturada de títulos, descrições e transcrições |
| Gemini API | Geração das respostas estratégicas no chat Grow AI |

## Estrutura do projeto

```text
GrowTube/
├── backend/
│   ├── services/              # Integrações com YouTube, transcrições, Qwen e Gemini
│   ├── app.py                 # Rotas e fluxo principal da API
│   ├── config.py              # Leitura das variáveis de ambiente
│   ├── database.py            # Acesso ao MySQL, autenticação e persistência
│   ├── models.py              # Modelos de validação do Pydantic
│   ├── requirements.txt       # Dependências Python
│   └── schema.sql             # Estrutura inicial do banco de dados
├── public/                    # Arquivos públicos da interface
├── src/
│   ├── App.tsx                # Interface e comunicação com a API
│   ├── index.css              # Estilos da aplicação
│   └── main.tsx               # Ponto de entrada do React
├── .env.example               # Modelo das variáveis de ambiente
├── docker-compose.yml         # Serviço MySQL e volume persistente
├── iniciar-growtube.bat       # Inicialização assistida no Windows
├── package.json               # Dependências e scripts do frontend
└── vite.config.ts             # Configuração do Vite e proxy da API
```

Os arquivos JSON existentes na raiz são saídas locais das análises e cache de apoio ao pipeline. Eles não substituem o MySQL, que mantém o histórico individual de cada usuário.

## Pré-requisitos

Antes de iniciar, instale:

- [Node.js](https://nodejs.org/) em uma versão LTS recente, com `npm`;
- [Python](https://www.python.org/) 3.10 ou superior;
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) com Docker Compose;
- [Ollama](https://ollama.com/);
- uma chave da **YouTube Data API v3**;
- uma chave da **Gemini API** para utilizar o chat.

Também é recomendável ter memória e espaço em disco suficientes para executar os dois modelos do Ollama. O tempo de uma pesquisa varia conforme o hardware, a disponibilidade das transcrições e a velocidade das APIs externas.

## Configuração das APIs

### 1. YouTube Data API

Crie ou selecione um projeto no Google Cloud, habilite a **YouTube Data API v3** e gere uma chave de API. Essa chave é obrigatória para realizar pesquisas.

### 2. Gemini API

Gere uma chave compatível com a Gemini API. Sem ela, a busca e as análises locais continuam funcionando, mas o chat informa que o recurso ainda não foi configurado.

### 3. Modelos locais do Ollama

Com o Ollama instalado e em execução, baixe os modelos usados pelo projeto:

```powershell
ollama pull qwen2.5vl:3b
ollama pull qwen3:4b
```

## Variáveis de ambiente

Copie o arquivo de exemplo para `.env`:

```powershell
Copy-Item .env.example .env
```

No Linux ou macOS, o comando equivalente é:

```bash
cp .env.example .env
```

Depois, edite o arquivo `.env` e informe pelo menos as chaves abaixo:

```dotenv
YOUTUBE_API_KEY=sua_chave_do_youtube
GEMINI_API_KEY=sua_chave_do_gemini
```

As demais opções já possuem valores adequados ao ambiente local:

| Variável | Valor padrão | Descrição |
|---|---|---|
| `DB_HOST` | `127.0.0.1` | Endereço do MySQL |
| `DB_PORT` | `3307` | Porta local publicada pelo Docker |
| `DB_NAME` | `growtube` | Nome do banco |
| `DB_USER` | `growtube` | Usuário do banco |
| `DB_PASSWORD` | `growtube_local_password` | Senha do usuário local |
| `DB_ROOT_PASSWORD` | `growtube_root_local_password` | Senha do administrador local |
| `GEMINI_MODEL` | definido em `.env.example` | Modelo usado pelo chat |
| `OLLAMA_BASE_URL` | `http://127.0.0.1:11434` | Endereço da API local do Ollama |
| `QWEN_MODEL` | `qwen2.5vl:3b` | Modelo de visão |
| `QWEN_TEXT_MODEL` | `qwen3:4b` | Modelo de texto |
| `TRANSCRIPT_LANGUAGES` | `pt,pt-BR,en` | Ordem de preferência das transcrições |
| `TRANSCRIPT_INTERVAL_MIN` | `8` | Espera mínima entre requisições, em segundos |
| `TRANSCRIPT_INTERVAL_MAX` | `15` | Espera máxima entre requisições, em segundos |
| `TRANSCRIPT_IP_COOLDOWN_SECONDS` | `21600` | Pausa após detecção de bloqueio por IP |
| `YOUTUBE_TRANSCRIPT_PROXY` | vazio | Proxy HTTP/HTTPS opcional |

> Nunca compartilhe o arquivo `.env`.

## Como executar no Windows

### Opção rápida

1. Inicie o Docker Desktop e o Ollama.
2. Confirme que os dois modelos Qwen foram baixados.
3. Execute `iniciar-growtube.bat`.
4. Na primeira execução, preencha as chaves no `.env` criado pelo script.
5. Se o `.env` foi criado ou alterado, feche os terminais abertos pelo script e execute-o novamente.
6. Acesse [http://localhost:5173](http://localhost:5173).

O script cria o ambiente virtual Python, instala as dependências, inicia o MySQL, abre a API na porta `8000` e inicia a interface na porta `5173`.

## Como executar manualmente

Execute os comandos a partir da pasta `GrowTube`.

### 1. Inicie o banco de dados

```powershell
docker compose up -d --wait database
```

O container `growtube-mysql` publica o MySQL na porta `3307`. O esquema de `backend/schema.sql` é aplicado na primeira criação do volume.

### 2. Prepare o backend

No Windows PowerShell:

```powershell
py -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
python -m uvicorn backend.app:app --reload --port 8000
```

No Linux ou macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
python -m uvicorn backend.app:app --reload --port 8000
```

### 3. Inicie o frontend

Em outro terminal:

```bash
npm install
npm run dev
```

### 4. Abra a aplicação

Acesse [http://localhost:5173](http://localhost:5173). Não abra o `index.html` diretamente, pois os módulos do Vite precisam ser servidos por HTTP.

## Endereços locais

| Serviço | Endereço |
|---|---|
| Interface web | `http://localhost:5173` |
| API FastAPI | `http://localhost:8000` |
| Documentação interativa da API | `http://localhost:8000/docs` |
| Verificação de saúde | `http://localhost:8000/api/health` |
| Ollama | `http://localhost:11434` |
| MySQL | `127.0.0.1:3307` |

## Scripts disponíveis

```bash
npm run dev       # inicia o frontend em modo de desenvolvimento
npm run build     # valida o TypeScript e gera o build de produção
npm run preview   # serve localmente o build gerado
```

Comandos úteis para o banco:

```bash
docker compose ps
docker compose logs database
docker compose stop database
docker compose down
```

O volume `growtube_mysql_data` mantém os registros quando o container é parado ou recriado. O comando `docker compose down -v` também remove esse volume e, portanto, apaga os dados locais do banco.

## Segurança e privacidade

- as senhas são armazenadas como hash `PBKDF2-SHA256`, com salt aleatório e 600.000 iterações;
- os tokens de sessão são armazenados no banco apenas como hash SHA-256;
- cada pesquisa e conversa é associada ao usuário autenticado;
- o backend verifica a propriedade da pesquisa antes de retornar resultados ou salvar mensagens;
- o `.env`, o ambiente virtual e o cache de transcrições são ignorados pelo Git;
- thumbnails e textos são processados localmente pelo Ollama;
- dados da pesquisa são enviados ao Gemini somente quando o usuário utiliza o chat.

Para uma publicação em produção, troque todas as senhas padrão, restrinja as chaves de API, configure HTTPS, ajuste o CORS, use um gerenciador de segredos e adote uma estratégia própria de backup e retenção de dados.

## Banco de dados

O schema utiliza as seguintes entidades principais:

- `usuario`: dados da conta;
- `sessao`: sessões autenticadas;
- `buscador`: filtros e resultados de cada pesquisa;
- `video`: metadados dos vídeos encontrados;
- `buscador_video`: relação entre pesquisas e vídeos;
- `elemento_thumbnail`: resultado da análise visual;
- `descricao_titulo`: análise de título e descrição;
- `analise_transcricao`: análise estruturada da transcrição;
- `mensagem_chat`: histórico da conversa com a Grow AI.

## Limitações conhecidas

- a YouTube Data API possui cotas e pode recusar novas consultas quando o limite do projeto for atingido;
- alguns vídeos não possuem transcrição, têm legendas desativadas ou não estão disponíveis na região;
- o YouTube pode limitar temporariamente requisições de transcrição feitas pelo mesmo IP;
- algumas thumbnails não oferecem a variante `maxresdefault.jpg`, necessária para o pipeline visual atual;
- o processamento dos modelos locais é sequencial e pode demorar em computadores sem GPU compatível;
- a qualidade das respostas depende dos dados retornados e dos modelos configurados;
- a configuração atual foi preparada para desenvolvimento local, não para exposição direta na internet.

## Solução de problemas

### A interface abre, mas a pesquisa falha

Verifique se a API está em `http://localhost:8000/api/health`, se o MySQL está saudável e se `YOUTUBE_API_KEY` foi preenchida corretamente.

### O chat não responde

Confirme `GEMINI_API_KEY`, o nome configurado em `GEMINI_MODEL` e a disponibilidade desse modelo para a chave utilizada. Reinicie a API depois de alterar o `.env`.

### As análises locais ficam indisponíveis

Confira se o Ollama está aberto e se os modelos estão instalados:

```bash
ollama list
```

### O Docker apresenta `HCS_E_HYPERV_NOT_INSTALLED`

No Windows, habilite a virtualização no BIOS/UEFI e o recurso **Plataforma de Máquina Virtual**, reinicie o computador e confirme que o Docker Desktop está usando WSL 2.

### O PowerShell bloqueia a ativação do ambiente virtual

Libere scripts somente para o terminal atual:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

## Contexto acadêmico

Este repositório reúne o protótipo funcional do GrowTube e sua implementação técnica. Ele pode ser utilizado para apresentação, avaliação e estudo de uma aplicação full stack que combina recuperação de dados, processamento local com IA, IA generativa em nuvem, autenticação e persistência relacional.

---

Desenvolvido como projeto acadêmico para a **Fatec** pelo discente Eduardo Rosales Capatti.

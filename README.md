# ChatBot Suporte

Sistema de atendimento automatizado via chatbot para suporte ao cliente, com painel administrativo para gestão de usuários, clientes, pedidos e FAQs.

---

## Sobre o Projeto

O ChatBot Suporte é uma API REST desenvolvida em Python com FastAPI. O sistema permite que clientes consultem o status de pedidos, tirem dúvidas frequentes e solicitem atendimento humano, tudo de forma automatizada. Administradores e atendentes têm acesso a um painel gerencial com controle completo sobre clientes, pedidos, tickets e relatórios semanais.

---

## Tecnologias Utilizadas

- **Python 3.12+**
- **FastAPI** — framework web para construção da API REST
- **SQLAlchemy** — ORM para mapeamento objeto-relacional
- **Alembic** — migrations do banco de dados
- **PostgreSQL** — banco de dados relacional
- **bcrypt** — hash seguro de senhas
- **python-jose** — geração e validação de tokens JWT
- **Pytest** — testes automatizados

---

## Estrutura do Projeto

```
PROJETO CHATBOT/
├── .github/
│   └── workflows/               # Pipelines de CI/CD
├── alembic/                     # Migrations do banco de dados
│   ├── versions/                # Histórico de versões de migração
│   └── env.py                   # Script de configuração do ambiente de migração
├── app/
│   ├── api/
│   │   ├── v1/
│   │   │   ├── endpoints/
│   │   │   │   ├── init.py
│   │   │   │   ├── auth.py      # Autenticação e login
│   │   │   │   ├── chat.py      # Fluxo do chatbot
│   │   │   │   ├── clients.py   # CRUD de clientes
│   │   │   │   ├── orders.py    # CRUD de pedidos
│   │   │   │   ├── tickets_faqs.py # Tickets e FAQs
│   │   │   │   └── users.py     # CRUD de usuários
│   │   │   ├── init.py
│   │   │   ├── deps.py          # Dependências (autenticação, permissões)
│   │   │   └── router.py        # Roteador principal
│   │   └── init.py
│   ├── core/
│   │   ├── init.py
│   │   ├── config.py            # Configurações do sistema
│   │   ├── exceptions.py        # Exceções personalizadas
│   │   └── security.py          # Hash de senha e JWT
│   ├── db/
│   │   ├── init.py
│   │   ├── seed.py              # Dados iniciais do banco
│   │   └── session.py           # Configuração da sessão
│   ├── models/
│   │   ├── init.py
│   │   └── models.py            # Modelos ORM (tabelas)
│   ├── repositories/
│   │   ├── init.py
│   │   └── repositories.py      # Camada de acesso a dados (Consultas SQL)
│   ├── schemas/
│   │   ├── init.py
│   │   └── schemas.py           # Validação de schemas com Pydantic
│   ├── services/
│   │   ├── init.py
│   │   └── services.py          # Regras e lógica de negócio
│   ├── utils/                   # Utilitários gerais
│   ├── init.py
│   └── main.py                  # Ponto de entrada da aplicação FastAPI
├── tests/
│   ├── init.py
│   ├── conftest.py              # Fixtures e configurações dos testes
│   └── test_api.py              # Casos de teste automatizados
├── .env                         # Variáveis de ambiente (não versionar)
├── .env.example                 # Exemplo de variáveis de ambiente
├── .gitignore                   # Arquivos ignorados pelo Git
├── alembic.ini                  # Arquivo de configuração do Alembic
├── docker-compose.yml           # Configuração do container do banco de dados
├── Dockerfile                   # Imagem Docker da aplicação
├── pytest.ini                   # Configuração do framework Pytest
├── README.md
└── requirements.txt             # Dependências do projeto
```

---

## Pré-requisitos

- Python 3.12 ou superior
- PostgreSQL 17
- Git

---

## Como Executar

### 1. Clone o repositório

```bash
git clone https://github.com/seu-usuario/projeto-chatbot.git
cd projeto-chatbot
```

### 2. Crie e ative o ambiente virtual

```bash
python -m venv .venv

# Windows
.venv\Scripts\Activate.ps1

# Linux/Mac
source .venv/bin/activate
```

### 3. Instale as dependências

```bash
pip install -r requirements.txt
```

### 4. Configure as variáveis de ambiente

```bash
# Windows
copy .env.example .env

# Linux/Mac
cp .env.example .env
```

Edite o arquivo `.env` com suas configurações:

```dotenv
POSTGRES_PASSWORD=sua_senha
SECRET_KEY=sua_chave_secreta
```

### 5. Crie o banco de dados

```bash
psql -U postgres -c "CREATE DATABASE chatbot_db;"
```

### 6. Execute as migrations

```bash
alembic upgrade head
```

### 7. Suba o servidor

```bash
uvicorn app.main:app --reload
```

Acesse a documentação interativa em: **http://localhost:8000/docs**

---

## Rodando os Testes

```bash
python -m pytest tests/test_api.py -v
```

Os testes utilizam SQLite em memória e não precisam do PostgreSQL.

---

## Endpoints Principais

| Método | Rota | Descrição |
|--------|------|-----------|
| POST | `/api/v1/auth/login` | Login e geração de token JWT |
| GET | `/api/v1/users/me` | Dados do usuário autenticado |
| POST | `/api/v1/clients/` | Cadastrar cliente |
| GET | `/api/v1/clients/` | Listar clientes |
| POST | `/api/v1/orders/` | Criar pedido |
| GET | `/api/v1/orders/client/{id}` | Pedidos por cliente |
| POST | `/api/v1/chat/start` | Iniciar sessão de chat |
| POST | `/api/v1/chat/identify` | Identificar cliente por CPF |
| POST | `/api/v1/chat/message` | Enviar mensagem no chat |
| POST | `/api/v1/chat/rate` | Avaliar atendimento |
| GET | `/api/v1/faqs/` | Listar FAQs |


## Autores

- Iago Santos Carmo

**Instituição:** Centro Universitário de Brasília — UniCEUB
**Disciplina:** Desenvolvimento de Sistemas
**Ano:** 2026
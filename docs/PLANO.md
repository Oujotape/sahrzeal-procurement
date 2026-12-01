# Sahrzeal: Planejamento Técnico (Etapa 1)

> Status: planejamento. Nenhum código foi implementado. Aguardando confirmação para iniciar a Etapa 2.

## 1. Avaliação de viabilidade

**Veredito: viável, com escopo disciplinado.** O projeto é grande, mas cada parte é conhecida e a stack combina com o que você já domina (Python, FastAPI, PostgreSQL, React).

| Ponto | Avaliação |
|---|---|
| Stack | Toda gratuita e open source. Nenhuma dependência paga obrigatória. |
| Agentes com ferramentas | Viável. Um loop de tool calling é simples de escrever, e vale escrevê-lo você mesmo em vez de usar um framework (veja decisão D3). |
| RAG | Viável. Com pgvector e embeddings locais não há custo. |
| Avaliação (30+ cenários) | Viável, mas é a parte mais trabalhosa. Exige um provedor "mock" determinístico para rodar sem chave de API. |
| Tempo | Escopo completo: aproximadamente 8 a 12 semanas em ritmo de estudante. O MVP demonstrável (Etapas 2, 3, 4 e parte da 7) fica em 4 a 5 semanas. |
| Principal risco | Escopo. Mitigação: entregas verticais pequenas e cortes explícitos (seção 9). |

**Ponto crítico:** o projeto precisa rodar sem chave de API. Isso exige o provedor `MockProvider`, que devolve respostas roteirizadas e determinísticas. Ele também é a base dos testes e da avaliação reproduzível. Quando houver chave da Anthropic, o `ClaudeProvider` roda os mesmos cenários.

## 2. Arquitetura recomendada

**Monólito modular** (um backend FastAPI com módulos bem separados), mais um frontend SPA e um PostgreSQL.

**Decisões técnicas e alternativas:**

- **D1. Monólito modular em vez de microsserviços.** Um único deploy e debug simples. Microsserviços dariam complexidade sem benefício aqui.
- **D2. Orquestrador único + ferramentas, em vez de 5 agentes.** Os "agentes" do seu documento viram **ferramentas e serviços especializados** chamados por um orquestrador. Só vale separar em subagentes se um deles precisar de contexto ou prompt isolado. Candidato real: o Compliance (RAG com prompt próprio). No resto, a lógica é determinística e não precisa de LLM.
- **D3. Loop de agente próprio (~150 linhas) em vez de LangChain/LangGraph.** Você aprende tool calling de verdade, consegue defender cada linha em entrevista e evita dependência pesada. Alternativa: LangGraph, se algum dia houver fluxos com estados complexos.
- **D4. Abstração de provedor.** Interface `LLMProvider` com `ClaudeProvider` e `MockProvider`. O mock é obrigatório; outros provedores ficam para depois.
- **D5. Cálculo determinístico em Python** para pontuação, custo total e comparação. O LLM só interpreta o pedido, escolhe ferramentas e redige a justificativa.
- **D6. RAG no próprio PostgreSQL (pgvector + full-text search).** Um banco só, em vez de um vetorial separado. Busca híbrida (vetor + FTS) com reordenação simples.
- **D7. Embeddings locais** (`fastembed`, modelo multilíngue pequeno) em vez de API paga. Fallback: só FTS, que já funciona bem para documentos de política.
- **D8. Autenticação JWT** (access token curto) com `argon2` ou `bcrypt`. Sessão por cookie seria alternativa, mas JWT é mais simples com SPA + API.
- **D9. Observabilidade própria** (tabelas `agent_runs` e `agent_tool_calls`, exibidas na UI) em vez de Langfuse. Zero infraestrutura extra e você mostra o rastreio dentro do produto. Langfuse pode entrar depois como opcional.
- **D10. TypeScript no frontend.** Custo de aprendizado pequeno para quem sabe JavaScript, e o tipo valoriza o portfólio. Se preferir velocidade, JS puro também funciona.

**Princípios de segurança do agente:**
1. O agente só tem acesso a ferramentas, nunca ao banco diretamente.
2. Toda ferramenta recebe um `ToolContext` (usuário, empresa, papel) vindo do token, **nunca dos argumentos do LLM**. Isso impede acesso a dados de outra empresa.
3. Ferramentas de escrita sensível (`generate_purchase_order`, `request_human_approval`) só criam rascunho e pedido de aprovação. Efetivar exige um endpoint humano, que o agente não consegue chamar.
4. Documentos do RAG entram no prompt dentro de delimitadores, marcados como dados não confiáveis. As ferramentas não aceitam ordens vindas deles.
5. Limites: máximo de iterações do loop, de chamadas por ferramenta e timeout por execução.

## 3. Diagrama da arquitetura

```mermaid
flowchart TB
    subgraph FE[Frontend React + Vite + TS]
        UI[Páginas: Dashboard, Solicitações, Central de IA,<br/>Fornecedores, Cotações, Aprovações, Base, Auditoria]
    end

    subgraph BE[Backend FastAPI]
        API[Routers / API REST]
        AUTH[Auth + RBAC + Escopo por empresa]
        SVC[Serviços de negócio<br/>Scoring, Custos, Status, Aprovação]
        REPO[Repositórios SQLAlchemy]
        subgraph AI[Módulo de IA]
            ORQ[Orquestrador<br/>loop com limites]
            TOOLS[Registro de Ferramentas<br/>validação + permissões]
            GUARD[Guardrails<br/>prompt injection, limites]
            PROV[LLMProvider]
            CLAUDE[ClaudeProvider]
            MOCK[MockProvider]
        end
        subgraph RAG[Módulo RAG]
            ING[Ingestão: PDF, chunking]
            RET[Recuperação híbrida<br/>FTS + vetor]
            EMB[Embeddings locais]
        end
        OBS[Tracing + Audit logs]
    end

    DB[(PostgreSQL + pgvector)]

    UI -->|HTTPS/JSON + SSE| API
    API --> AUTH --> SVC --> REPO --> DB
    API --> ORQ
    ORQ --> GUARD
    ORQ --> PROV
    PROV --> CLAUDE
    PROV --> MOCK
    ORQ --> TOOLS
    TOOLS --> SVC
    TOOLS --> RET
    ING --> EMB --> DB
    RET --> DB
    ORQ --> OBS --> DB
```

**Fluxo de uma solicitação (resumo):**

```mermaid
sequenceDiagram
    actor U as Usuário
    participant O as Orquestrador
    participant T as Ferramentas
    participant S as Serviços (determinísticos)
    participant R as RAG
    actor A as Aprovador

    U->>O: "20 notebooks, 16GB, R$4.000..."
    O->>O: Extrai requisitos (JSON validado)
    alt faltam dados essenciais
        O-->>U: Pergunta de esclarecimento
    end
    O->>T: search_suppliers / search_products
    T-->>O: dados reais do banco
    O->>T: compare_supplier_quotes
    T->>S: scoring determinístico
    S-->>O: ranking + pontuação
    O->>T: check_procurement_policy
    T->>R: busca nas políticas
    R-->>O: trechos + citações
    O->>T: generate_purchase_order (rascunho)
    O->>T: request_human_approval
    O-->>U: Recomendação + fontes + alertas
    A->>S: Aprova ou rejeita (endpoint humano)
```

## 4. Estrutura inicial de pastas

```
sahrzeal/
├── README.md
├── docs/
│   ├── ARCHITECTURE.md          # diagramas Mermaid
│   ├── DECISIONS.md             # registro das decisões (ADRs curtos)
│   └── EVALUATION_REPORT.md     # gerado pelos testes reais
├── docker-compose.yml
├── .env.example
├── .github/workflows/ci.yml
├── backend/
│   ├── pyproject.toml
│   ├── alembic.ini
│   ├── alembic/versions/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/                # config, security, logging
│   │   ├── db/                  # session, base
│   │   ├── models/              # SQLAlchemy
│   │   ├── schemas/             # Pydantic
│   │   ├── repositories/        # acesso a dados
│   │   ├── services/            # regras de negócio
│   │   ├── api/                 # routers v1
│   │   ├── auth/                # JWT, RBAC, dependências
│   │   ├── agents/
│   │   │   ├── orchestrator.py
│   │   │   ├── providers/       # base, claude, mock
│   │   │   ├── prompts/
│   │   │   ├── guardrails.py
│   │   │   └── tracing.py
│   │   ├── tools/               # uma ferramenta por arquivo + registry
│   │   └── rag/                 # ingestion, chunking, embeddings, retrieval
│   ├── evals/
│   │   ├── scenarios/           # 30+ cenários (YAML/JSON)
│   │   ├── runner.py
│   │   └── metrics.py
│   ├── seeds/                   # dados fictícios
│   └── tests/
│       ├── unit/ integration/ e2e/
├── frontend/
│   ├── package.json
│   └── src/
│       ├── api/ components/ pages/ hooks/ lib/
└── scripts/                     # make test, seed, demo
```

## 5. Modelo de dados proposto

Todas as tabelas têm `id`, `created_at`, `updated_at`. Tabelas de negócio têm `company_id` (isolamento por empresa).

```mermaid
erDiagram
    companies ||--o{ users : tem
    companies ||--o{ suppliers : cadastra
    companies ||--o{ purchase_requisitions : possui
    companies ||--o{ procurement_policies : define
    companies ||--o{ knowledge_documents : possui
    users ||--o{ purchase_requisitions : cria
    purchase_requisitions ||--|{ requisition_items : contem
    purchase_requisitions ||--o{ supplier_quotes : recebe
    suppliers ||--o{ supplier_quotes : emite
    supplier_quotes ||--|{ quote_items : contem
    products ||--o{ supplier_products : oferecido_em
    suppliers ||--o{ supplier_products : oferece
    purchase_requisitions ||--o| purchase_orders : gera
    purchase_orders ||--|{ purchase_order_items : contem
    purchase_orders ||--o{ approvals : exige
    users ||--o{ approvals : decide
    knowledge_documents ||--o{ document_chunks : dividido_em
    purchase_requisitions ||--o{ agent_runs : analisada_em
    agent_runs ||--o{ agent_tool_calls : registra
    users ||--o{ audit_logs : gera
```

**Tabelas e pontos importantes:**

| Tabela | Campos-chave e restrições |
|---|---|
| `companies` | nome, cnpj fictício (único) |
| `users` | email (único), password_hash, role (`requester`, `buyer`, `approver`, `admin`), company_id |
| `suppliers` | nome, categoria, rating (0 a 5, CHECK), prazo médio, `is_fictional` (sempre true na seed) |
| `products` | nome, categoria, specs (JSONB) |
| `supplier_products` | supplier_id, product_id, preço, estoque, prazo; UNIQUE(supplier_id, product_id) |
| `purchase_requisitions` | solicitante, texto original, requisitos (JSONB validado), orçamento máx., prazo, `status` |
| `requisition_items` | requisição, produto/descrição, quantidade (CHECK > 0), specs mínimas |
| `supplier_quotes` / `quote_items` | preço unitário, prazo, condições de pagamento, validade; UNIQUE por (requisição, fornecedor) evita cotações duplicadas |
| `purchase_orders` / `purchase_order_items` | status, total calculado, `created_by` (agente ou usuário) |
| `approvals` | ordem, aprovador, decisão, justificativa obrigatória, data |
| `procurement_policies` | regras estruturadas (limite por papel, nº mínimo de cotações) |
| `knowledge_documents` | arquivo, hash (evita duplicata), status de processamento |
| `document_chunks` | documento, página, texto, `tsvector`, `embedding vector(384)` |
| `agent_runs` | requisição, provedor/modelo, entrada, saída, status, duração, tokens |
| `agent_tool_calls` | run, ferramenta, argumentos (sanitizados), resultado, erro, duração |
| `audit_logs` | usuário, ação, entidade, valores antes/depois, IP |

**Transições válidas de status da requisição** (aplicadas num serviço, com teste):

```mermaid
stateDiagram-v2
    [*] --> DRAFT
    DRAFT --> SUBMITTED
    SUBMITTED --> ANALYZING
    ANALYZING --> NEEDS_INFO
    NEEDS_INFO --> SUBMITTED
    ANALYZING --> PENDING_APPROVAL
    PENDING_APPROVAL --> APPROVED
    PENDING_APPROVAL --> REJECTED
    APPROVED --> ORDERED
    ORDERED --> COMPLETED
    DRAFT --> CANCELED
    SUBMITTED --> CANCELED
    REJECTED --> [*]
    COMPLETED --> [*]
    CANCELED --> [*]
```

## 6. Dependências e justificativas

**Backend**

| Pacote | Por quê |
|---|---|
| fastapi, uvicorn | API REST e docs OpenAPI automáticas |
| pydantic v2, pydantic-settings | Validação e configuração por ambiente |
| sqlalchemy 2, psycopg | ORM e driver PostgreSQL |
| alembic | Migrations |
| pgvector (lib Python) | Tipo vetor no SQLAlchemy |
| pyjwt, argon2-cffi | JWT e hash de senha |
| anthropic | SDK oficial do Claude (só usado com chave) |
| pypdf | Extração de texto de PDF |
| fastembed | Embeddings locais, sem GPU |
| structlog | Logs estruturados |
| pytest, pytest-asyncio, httpx | Testes e cliente de teste da API |
| ruff | Lint e formatação em uma ferramenta |

**Frontend**

| Pacote | Por quê |
|---|---|
| react, vite, typescript | Base da SPA |
| tailwindcss | Estilo consistente e rápido |
| shadcn/ui (componentes copiados, sem lib pesada) | Componentes acessíveis e visual profissional |
| react-router | Navegação |
| @tanstack/react-query | Cache e estado de dados do servidor |
| recharts | Gráficos do dashboard |
| vitest + testing-library; playwright (E2E) | Testes de frontend e ponta a ponta |

**Infra:** Docker, Docker Compose, imagem `pgvector/pgvector`, GitHub Actions.

**Não vou adicionar:** LangChain, Redis, Celery, Kubernetes. Para processamento de PDFs, uma tarefa em background do FastAPI basta; fila só se virar gargalo real.

## 7. Dificuldade e esforço por etapa

| Etapa | Dificuldade | Esforço estimado | Observação |
|---|---|---|---|
| 1. Planejamento | Baixa | Este documento | |
| 2. Fundação | Média | 4 a 6 dias | Docker, Alembic e auth pegam mais tempo do que parecem |
| 3. Funcionalidades empresariais | Média | 7 a 10 dias | CRUDs, scoring determinístico, máquina de estados |
| 4. IA e orquestrador | **Alta** | 7 a 10 dias | Loop, tool calling, provedor mock |
| 5. RAG | Média-alta | 5 a 7 dias | Chunking e busca híbrida |
| 6. Avaliação e segurança | **Alta** | 7 a 10 dias | 30 cenários + guardrails |
| 7. Interface | Média | 8 a 12 dias | Maior volume de código |
| 8. Finalização | Média | 4 a 6 dias | CI, docs, demo, deploy |

Dica: a UI pode andar em paralelo, em fatias, a partir da Etapa 3.

## 8. Riscos técnicos

| # | Risco | Impacto | Mitigação |
|---|---|---|---|
| R1 | Escopo grande demais | Alto | Fatias verticais; lista de cortes (seção 9) |
| R2 | LLM inventa dados | Alto | Ferramentas devolvem dados estruturados; o prompt exige citar a origem; avaliação mede fidelidade |
| R3 | Prompt injection via documentos | Alto | Delimitação de dados não confiáveis, ferramentas sem poder de escrita sensível, testes dedicados |
| R4 | Vazamento entre empresas | Alto | `company_id` vem do token; filtro obrigatório nos repositórios; teste de isolamento |
| R5 | Loop infinito ou custo descontrolado | Médio | Limite de iterações, de chamadas e timeout |
| R6 | Avaliação não reproduzível | Médio | MockProvider + seeds fixas; cenários com LLM real separados e marcados |
| R7 | pgvector indisponível em algum ambiente | Baixo | Imagem Docker com pgvector; fallback só FTS |
| R8 | Chave de API ausente | Médio | Modo demo local completo |
| R9 | Métricas "bonitas" sem lastro | Médio | Relatório gerado pelo runner, nunca escrito à mão |
| R10 | Deploy gratuito limitado (RAM do embedding) | Baixo | Embeddings opcionais; demo principal é local via Docker Compose |

## 9. O que funciona gratuitamente

| Item | Gratuito? | Como |
|---|---|---|
| Backend, banco, frontend, Docker | Sim | Tudo open source |
| Embeddings | Sim | `fastembed` local |
| LLM | Parcial | **MockProvider** (grátis) cobre testes, demo e eval. Claude real exige chave paga |
| CI | Sim | GitHub Actions (plano gratuito para repositórios públicos) |
| Observabilidade | Sim | Tabelas próprias; Langfuse self-hosted é opcional |
| Deploy | Parcial | Camadas gratuitas existem, mas são limitadas; a demo local com Docker Compose é o plano principal |

**Cortes possíveis se faltar tempo (em ordem):** Playwright E2E, gráficos extras do dashboard, Langfuse, deploy público, edição avançada de fornecedores.

## 10. Plano de implementação priorizado

**Prioridade 0 (sem isso não há projeto):**
1. Monorepo, Docker Compose, FastAPI + Postgres, Alembic, CI com testes.
2. Auth JWT, papéis e escopo por empresa.
3. Modelos e seeds fictícias (15 fornecedores, 30 produtos, cotações, políticas), marcadas como fictícias.
4. Serviços determinísticos: custo total, scoring, máquina de estados.

**Prioridade 1 (o diferencial):**
5. `LLMProvider` + `MockProvider` + `ClaudeProvider`.
6. Registro de ferramentas com validação e permissões.
7. Orquestrador com limites e tracing.
8. Fluxo completo até a aprovação humana (cenário demo de ponta a ponta).

**Prioridade 2 (profundidade):**
9. RAG com citações e proteção contra injection.
10. Runner de avaliação + 30 cenários + relatório gerado.

**Prioridade 3 (apresentação):**
11. Frontend: Dashboard → Solicitações → Central de IA → Comparação → Aprovações → Base → Auditoria.
12. README, ARCHITECTURE.md, roteiro de demonstração para entrevista.

**Ordem recomendada da Etapa 2 (primeira entrega verificável):**
`docker compose up` sobe API + banco → `GET /health` responde → migration inicial aplicada → login retorna JWT → teste de isolamento por empresa passa no CI.

## Perguntas objetivas antes de começar

1. **Nome e dono do repositório no GitHub** (ex.: `seu-usuario/sahrzeal`). Preciso dele para conectar o projeto ao repositório.
2. **TypeScript ou JavaScript** no frontend? (Minha recomendação: TypeScript.)
3. Você terá **chave da API da Anthropic**? Se não, tudo continua funcionando no modo demo.
4. Pode **confirmar o plano** para eu iniciar a Etapa 2 (Fundação)?

# Arquitetura do Sahrzeal

> Documento de projeto (Etapa 1). Atualizar conforme a implementação evoluir.

## Visão geral

```mermaid
flowchart TB
    subgraph FE[Frontend React + Vite + TS]
        UI[Dashboard, Solicitações, Central de IA,<br/>Fornecedores, Cotações, Aprovações, Base, Auditoria]
    end

    subgraph BE[Backend FastAPI]
        API[Routers / API REST]
        AUTH[Auth + RBAC + escopo por empresa]
        SVC[Serviços de negócio<br/>scoring, custos, status, aprovação]
        REPO[Repositórios SQLAlchemy]
        subgraph AI[Módulo de IA]
            ORQ[Orquestrador com limites]
            TOOLS[Registro de ferramentas<br/>validação + permissões]
            GUARD[Guardrails]
            PROV[LLMProvider]
            CLAUDE[ClaudeProvider]
            MOCK[MockProvider]
        end
        subgraph RAG[Módulo RAG]
            ING[Ingestão: PDF e chunking]
            RET[Recuperação híbrida FTS + vetor]
            EMB[Embeddings locais]
        end
        OBS[Tracing + auditoria]
    end

    DB[(PostgreSQL + pgvector)]

    UI --> API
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

## Fluxo de uma solicitação

```mermaid
sequenceDiagram
    actor U as Usuário
    participant O as Orquestrador
    participant T as Ferramentas
    participant S as Serviços determinísticos
    participant R as RAG
    actor A as Aprovador

    U->>O: pedido em linguagem natural
    O->>O: extrai requisitos (JSON validado)
    alt faltam dados essenciais
        O-->>U: pergunta de esclarecimento
    end
    O->>T: search_suppliers / search_products
    T-->>O: dados reais do banco
    O->>T: compare_supplier_quotes
    T->>S: scoring determinístico
    S-->>O: ranking e pontuação
    O->>T: check_procurement_policy
    T->>R: busca nas políticas
    R-->>O: trechos e citações
    O->>T: generate_purchase_order (rascunho)
    O->>T: request_human_approval
    O-->>U: recomendação, fontes e alertas
    A->>S: aprova ou rejeita (endpoint humano)
```

## Status da requisição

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
```

## Modelo de dados

```mermaid
erDiagram
    companies ||--o{ users : tem
    companies ||--o{ suppliers : cadastra
    companies ||--o{ purchase_requisitions : possui
    users ||--o{ purchase_requisitions : cria
    purchase_requisitions ||--|{ requisition_items : contem
    purchase_requisitions ||--o{ supplier_quotes : recebe
    suppliers ||--o{ supplier_quotes : emite
    supplier_quotes ||--|{ quote_items : contem
    products ||--o{ supplier_products : oferecido_em
    suppliers ||--o{ supplier_products : oferece
    purchase_requisitions ||--o| purchase_orders : gera
    purchase_orders ||--o{ approvals : exige
    knowledge_documents ||--o{ document_chunks : dividido_em
    purchase_requisitions ||--o{ agent_runs : analisada_em
    agent_runs ||--o{ agent_tool_calls : registra
```

Detalhes de cada tabela e restrições: [`PLANO.md`](PLANO.md#5-modelo-de-dados-proposto).

## Princípios de segurança do agente

1. O agente só acessa dados por ferramentas, nunca direto no banco.
2. Usuário, empresa e papel vêm do token (`ToolContext`), nunca dos argumentos do modelo.
3. Ferramentas sensíveis só criam rascunhos e pedidos de aprovação. Efetivar exige endpoint humano.
4. Texto de documentos é dado não confiável, isolado por delimitadores.
5. Limites de iterações, chamadas por ferramenta e tempo por execução.

## Decisões

| # | Decisão | Alternativa descartada |
|---|---|---|
| D1 | Monólito modular | Microsserviços |
| D2 | Orquestrador único com ferramentas | Cinco agentes independentes |
| D3 | Loop de agente próprio | LangChain / LangGraph |
| D4 | `LLMProvider` com `MockProvider` | Dependência direta de uma API paga |
| D5 | Cálculos em Python | Cálculos feitos pelo LLM |
| D6 | RAG no PostgreSQL | Banco vetorial separado |
| D7 | Embeddings locais | API de embeddings paga |
| D8 | JWT + hash `scrypt` (biblioteca padrão) | Sessão por cookie; `argon2` (dependência extra) |
| D9 | Observabilidade em tabelas próprias | Langfuse (opcional depois) |
| D10 | TypeScript no frontend | JavaScript |

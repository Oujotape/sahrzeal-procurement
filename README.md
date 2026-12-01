# Sahrzeal

Plataforma B2B de compras corporativas com um agente de IA que interpreta solicitações, consulta fornecedores e políticas internas, compara cotações com cálculos determinísticos e prepara ordens de compra, **sempre com aprovação humana antes de qualquer operação sensível**.

> **Status do projeto: Etapa 1 concluída (planejamento e arquitetura). O código ainda não foi implementado.**
> Este README descreve o que o sistema **será**. Cada funcionalidade só será marcada como pronta depois de testada. Veja o [roadmap](#roadmap).

> Todos os fornecedores, produtos e preços usados nas demonstrações serão **fictícios** e identificados como tais.

## Problema

Em muitas empresas, comprar algo envolve ler pedidos em texto livre, procurar fornecedores, comparar cotações em planilhas, conferir políticas internas e pedir aprovações. O processo é lento, manual e difícil de auditar.

## Solução

Um sistema em que o usuário escreve o pedido em linguagem natural, por exemplo:

> "Precisamos comprar 20 notebooks com pelo menos 16 GB de RAM, SSD de 512 GB, orçamento máximo de R$ 4.000 por unidade e prazo de até 15 dias."

e o sistema:

1. extrai os requisitos em JSON validado (pergunta quando faltar algo essencial);
2. consulta fornecedores, produtos e cotações **reais do banco** (nunca inventa);
3. compara preço, prazo e requisitos com **cálculo determinístico em Python**;
4. consulta as políticas internas via **RAG**, com citação da fonte;
5. aponta riscos e inconsistências;
6. prepara uma ordem de compra como rascunho;
7. solicita **aprovação humana**. O agente nunca aprova a própria recomendação.

## Funcionalidades planejadas

| Área | O que terá |
|---|---|
| Solicitações | Criar, editar, acompanhar status e histórico |
| Agente de IA | Orquestrador com tool calling, etapas visíveis, justificativa e alertas |
| Fornecedores e produtos | CRUD, avaliações, histórico e cotações |
| Comparação | Lado a lado, pontuação calculada, justificativa |
| Aprovações | Fila, recomendação, aprovar ou rejeitar com justificativa |
| Base de conhecimento | Upload de PDF, chunking, busca híbrida, citações |
| Auditoria | Quem fez o quê, ferramentas executadas, mudanças de status |
| Avaliação | 30+ cenários reproduzíveis com relatório gerado pelos testes |
| Segurança | JWT, papéis, isolamento por empresa, limites de execução, defesa contra prompt injection |

## Arquitetura (resumo)

Monólito modular: backend FastAPI, frontend React, PostgreSQL com pgvector. O agente só acessa dados por meio de **ferramentas validadas**, que recebem usuário e empresa a partir do token, nunca dos argumentos do modelo.

```mermaid
flowchart LR
    UI[Frontend React] --> API[FastAPI]
    API --> SVC[Serviços determinísticos]
    API --> ORQ[Orquestrador de IA]
    ORQ --> TOOLS[Ferramentas validadas]
    ORQ --> PROV[LLMProvider<br/>Claude ou Mock]
    TOOLS --> SVC
    TOOLS --> RAG[RAG: FTS + vetor]
    SVC --> DB[(PostgreSQL + pgvector)]
    RAG --> DB
    ORQ --> OBS[Tracing + auditoria]
    OBS --> DB
```

Diagramas completos e decisões técnicas: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) e [`docs/PLANO.md`](docs/PLANO.md).

## Tecnologias

- **Backend:** Python, FastAPI, Pydantic, SQLAlchemy, Alembic, PostgreSQL + pgvector, Pytest
- **Frontend:** React, Vite, TypeScript, Tailwind CSS, Recharts
- **IA:** Claude (opcional, com chave de API), `MockProvider` local para demo e testes, embeddings locais
- **Infra:** Docker, Docker Compose, GitHub Actions

Cada dependência tem justificativa registrada em [`docs/PLANO.md`](docs/PLANO.md#6-dependências-e-justificativas).

## Funciona sem custo

O projeto roda **sem chave de API**. O `MockProvider` devolve respostas determinísticas e alimenta a demo, os testes e a avaliação. Com uma chave da Anthropic, o `ClaudeProvider` executa os mesmos cenários.

## Como rodar

Ainda não disponível. Será documentado na Etapa 2 (Fundação). Meta da primeira entrega:

```bash
docker compose up      # API + banco
curl localhost:8000/health
```

## Roadmap

- [x] **Etapa 1:** Planejamento, arquitetura e modelo de dados
- [ ] **Etapa 2:** Fundação (Docker, FastAPI, banco, migrations, autenticação)
- [ ] **Etapa 3:** Fornecedores, produtos, solicitações, cotações, comparação e aprovações
- [ ] **Etapa 4:** Agente de IA, provedores e ferramentas
- [ ] **Etapa 5:** RAG com citações
- [ ] **Etapa 6:** Avaliação, guardrails, auditoria e observabilidade
- [ ] **Etapa 7:** Interface
- [ ] **Etapa 8:** Testes completos, documentação, demo e deploy

## Estrutura planejada

```
sahrzeal/
├── backend/    # API, serviços, agentes, ferramentas, RAG, evals, testes
├── frontend/   # SPA React
├── docs/       # arquitetura, plano, decisões, relatório de avaliação
└── scripts/    # testes, seed, demo
```

## Limitações conhecidas

- Projeto em fase de planejamento; nenhuma funcionalidade implementada ainda.
- Dados de demonstração serão fictícios.
- Resultados de avaliação só serão publicados quando gerados por execuções reais.

## Autor

Estudante de Engenharia de Software. Projeto de portfólio com foco em Engenharia de Software e Engenharia de IA.

## Licença

A definir (sugestão: MIT).

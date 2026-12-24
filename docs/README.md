# Documentation Index

This folder holds the reference documentation for **django-vue-marketplace**. Each subfolder covers one topic. Start with **Concept** if you are new to the project, then move to **Architecture** and **Infrastructure**.

| Topic | Document | What it covers |
| :--- | :--- | :--- |
| Concept | [concept/domain-overview.md](concept/domain-overview.md) | Business domain, actors and roles, bounded contexts, main user journeys |
| Concept | [concept/state-machines.md](concept/state-machines.md) | Order, shipment, payment, dispute, payout, and flash-sale lifecycles |
| Architecture | [architecture/clean-architecture.md](architecture/clean-architecture.md) | Layering rules, the dependency rule, and how it is enforced automatically |
| Architecture | [architecture/backend-structure.md](architecture/backend-structure.md) | Django module layout, file-by-file responsibilities, request flow |
| Architecture | [architecture/frontend-structure.md](architecture/frontend-structure.md) | Vue 3 feature-first layout, DI container, router guards, design system |
| Architecture | [architecture/cross-module-communication.md](architecture/cross-module-communication.md) | Ports and adapters between modules, DI containers, transactional outbox |
| Infrastructure | [infrastructure/infra-overview.md](infrastructure/infra-overview.md) | Why a modular monolith, runtime topology, ports and processes |
| Infrastructure | [infrastructure/postgresql.md](infrastructure/postgresql.md) | PostgreSQL 18 features used, table map, locking and indexing strategy |
| Infrastructure | [infrastructure/redis-and-celery.md](infrastructure/redis-and-celery.md) | Redis cache keys, flash-sale quota gate, Celery tasks and Beat schedule |
| Infrastructure | [infrastructure/local-environment.md](infrastructure/local-environment.md) | Environment variables, Docker Compose, setup and troubleshooting |
| API | [api/api-reference.md](api/api-reference.md) | Every REST endpoint grouped by module, auth, error envelope, OpenAPI sync |
| Development | [development/testing-and-quality-gates.md](development/testing-and-quality-gates.md) | Test suites, lint/type/build gates, and the order to run them |
| Development | [development/adding-a-feature.md](development/adding-a-feature.md) | Step-by-step recipe for adding a new feature end to end |
| History | [TASK_LOG.md](TASK_LOG.md) | Log of every completed phase, wave, and task, with verification results |

> [!NOTE]
> Facts in these documents (ports, table names, endpoints, cache keys, schedules) are taken from the source code. If you change the code, update the matching document in the same change.

# ADR 021 — Front em React no Cloudflare Pages; back em Docker na Oracle via Tunnel

**Data:** 2026-12-16
**Status:** aceito em 2026-12-16 (plano do projeto V1–V3, tarefa F1.1; aprovado pelo Leon)

## Contexto

A V1 é aceita com *O Processo* (edição em domínio público) navegável na internet (grafo, vizinhança, filtros, prova no
texto, busca, revisão e exportação), com custo fixo zero (RNF-07) e nenhuma porta aberta no
servidor (RNF-08). O back (serviços, API, Neo4j, fila) roda em Docker (princípio 13).

## Decisão

- **Front:** React com TypeScript e Vite, TanStack Query, cliente e tipos gerados da
  OpenAPI (ADR 016), visualização com Cytoscape.js. Build estático publicado no
  **Cloudflare Pages**, com pré-visualização por PR (F4.1).
- **Back:** o mesmo Docker Compose da máquina local, em produção numa instância **Oracle
  Always Free** (Ampere A1, 2 OCPU, 12 GB, ARM64), com API, Neo4j e fila.
- **Sem porta aberta:** a API sai pelo **Cloudflare Tunnel**; **Cloudflare Access** restringe
  o que precisar de login (revisão, por exemplo).
- **Deploy pelo CI** a cada merge no master (F5.2); imagens ARM64 e x86-64 (RNF-09).
- **Só local:** ingestão com Docling, CLI de avaliação, MLflow e o modo análise (ADR 022).

## Alternativas

- **Svelte (ou SvelteKit):** mais leve, mas ecossistema menor para grafo e para geração de
  cliente a partir de OpenAPI; React tem Cytoscape e TanStack maduros.
- **Porta aberta no servidor** (com proxy e TLS próprios): mais superfície de ataque e mais
  manutenção; o Tunnel resolve TLS e exposição sem abrir porta.

## Consequências

- Capacidade da Oracle Always Free pode faltar: criar a instância cedo; plano B é rodar
  local com Tunnel durante a demo (risco do plano).
- Este ADR mudou premissas do CLAUDE.md (produto "quase todo no navegador", interface e
  TypeScript fora do escopo, apps só a partir do antigo B09); o CLAUDE.md foi atualizado na
  sessão 2 da F1.1.
- O front nunca recebe texto de obra protegida: só o servidor público, que só tem domínio
  público (ADR 022).

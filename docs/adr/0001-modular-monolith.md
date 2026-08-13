# ADR-0001 — Modular monolith first

**Decision:** use a modular monolith plus worker/adapters rather than starting with microservices.

**Why:** simpler transactions, deployment and local/VPS operation while preserving module boundaries for future extraction.

**Consequence:** module coupling is reviewed; cross-module calls use application contracts/events rather than arbitrary table access.

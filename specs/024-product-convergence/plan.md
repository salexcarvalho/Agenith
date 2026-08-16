# Implementation Plan: Product Convergence and Complete User Journeys

**Branch**: `024-product-convergence` | **Date**: 2026-08-16 | **Spec**: [spec.md](./spec.md)

## Summary

Converge already-built APIs and isolated UI components into complete user journeys. Start with the
project-management core, then connect approval/notification, SpecKit/AI/GitHub, correct mobile,
and finally execute every outstanding validation drill. Prefer composition and existing contracts;
add backend surface only when an inaccessible scope cannot be resolved safely.

## Technical Context

**Language/Version**: Python 3.13, TypeScript 5

**Primary Dependencies**: FastAPI, SQLAlchemy, React 19, React Router 7, Expo Router

**Storage**: Existing PostgreSQL and S3-compatible storage; no new persistence planned initially

**Testing**: pytest, Vitest/Testing Library, Jest/React Native Testing Library, live Chrome/Compose

**Target Platform**: modern desktop web at 767px+, Expo mobile, Docker Compose self-hosting

## Constitution Check

- Spec-driven gate: PASS — this spec and tasks precede convergence code.
- Human approval: PASS — approval/AI/external-action flows are made reachable, never bypassed.
- RBAC/isolation: PASS — existing server contracts remain authoritative; negative paths required.
- API/provider/storage boundaries: PASS — no vendor logic moves into UI/domain.
- i18n/theme/accessibility: PASS — explicit cross-cutting acceptance and tests.
- Quality/docs: PASS — prior specs remain open until evidence exists.

## Project Structure

Work remains in existing feature-oriented modules under `apps/web/src/features`, `apps/mobile`, and
`apps/api/src/agenith`; shared route/navigation/error patterns remain under `apps/web/src/shell`.
This feature adds no service or new architectural boundary.

## Execution Order

1. Project Overview and complete Boards/Tasks authoring/detail.
2. Approval and Notification routes.
3. SpecKit workflow, AI administration and complete Runs.
4. GitHub organization/project/task workflow.
5. Mobile localization and deep-link resolution.
6. Outstanding quickstarts and release/backup/observability drills.

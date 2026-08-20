# ADR 0012 — Paridade de paleta entre Web e Mobile

**Status:** aceito · 2026-08-20

## Contexto

O Web passou pelo redesenho de identidade (Signal Blue `#1868db`, superfícies azul-tingidas,
tokens documentados em `DESIGN.md`). O Mobile nasceu espelhando os *nomes* dos tokens do Web
(`apps/mobile/__tests__/i18n/theme.test.ts` garante isso), mas os *valores* ficaram na paleta
anterior (accent `#0066cc`, neutros cinza). As duas superfícies divergem visualmente e nenhum
teste sinaliza — o teste de paridade compara nomes, não valores.

## Decisão

1. O Web é a fonte canônica da paleta; `DESIGN.md` (frontmatter) é o registro.
2. O Mobile adota os valores do Web na próxima feature de UI mobile — não como hotfix,
   porque re-pintar o app é mudança visível que merece validação em device (pendência 018-020).
3. Um valor só pode divergir por limitação de plataforma documentada neste ADR.
4. O teste de paridade passa a comparar também os valores dos tokens compartilhados quando a
   adoção acontecer — divergência silenciosa é o defeito que este ADR encerra.

## Consequências

- Curto prazo: divergência conhecida e registrada (não mais silenciosa).
- Ao adotar: mobile ganha o mesmo contraste auditado do Web (WCAG 2.2 AA verificado token a token).
- Novos tokens (`colorBorderStrong`, `colorAccentStrong`, hover/active) já nasceram nos dois
  lados com o mesmo raciocínio de contraste; só os valores herdados esperam a migração.

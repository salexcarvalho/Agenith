# Product

## Register

product

## Users

Builders and small product/engineering teams running several parallel initiatives, plus
open-source maintainers, technical managers who live in GitHub, and organizations that
require self-hosted infrastructure.

Context of use: a work session at a desk, multiple projects in flight, context scattered
across chats, notes, boards and issue trackers. The user arrives already mid-task — they
are not browsing, they are trying to recover context and move one specific piece of work
forward.

Jobs to be done:
- capture a raw idea before it is lost, and later find it attached to the decision it produced;
- turn validated ideas into boards, tasks and specs without re-typing context;
- ask AI for help on writing, risk-finding and review, then approve or reject what it proposes;
- see, at a glance, what is waiting on *me* across every project I belong to;
- keep an auditable trail of who approved which external or AI-driven action.

## Product Purpose

Agenith is a self-hosted workspace that turns ideas into structured, trackable project work
without losing context. It unifies brainstorming, idea validation, boards, tasks, docs,
GitHub integration and assistive AI under one tenancy model (Organization > Workspace > Project).

The differentiator is not autonomous execution. It is context preservation + structured human
decision-making + AI assistance + traceable approvals. AI proposes; a human decides. Agenith is
the source of truth for tasks in the initial GitHub integration.

Success looks like: a user opens Agenith, immediately knows what needs their decision, acts on
it in a few keystrokes, and can later trace why that decision was made.

## Brand Personality

Three words: **precise, calm, trustworthy**.

Voice: plain and specific. It names things exactly (approval, run, workspace) and never
oversells the AI. Labels say what will happen, not how clever the system is. Errors state the
cause and the next action.

Emotional goal: the confidence of a well-made instrument. The user should feel the product is
under their control — never that something is happening on their behalf that they did not
authorize. No urgency theater, no celebration confetti, no anxiety-inducing density.

Positive references, and the specific thing taken from each:
- **Linear** — calm density. Hierarchy comes from weight, spacing and alignment rather than
  boxes-inside-boxes. Keyboard is a first-class path. Nothing decorative on screen.
- **Stripe Dashboard** — legible data. Dense tables that stay readable, a disciplined semantic
  state vocabulary (success / warning / error / pending), progressive disclosure of detail.
- **Height / Loom** — one confident blue carrying primary action and current selection, with
  everything else neutral. This is already the basis of the committed token palette.

## Anti-references

- **Heavyweight enterprise trackers (Jira and kin)** — the explicit anti-reference. Chaotic
  density, deep nested menus, corporate gray with no hierarchy, configuration surfaced before
  the work, every screen equally loud. Agenith must stay legible at the same information volume.
- Generic SaaS decoration: hero-metric templates, identical card grids, gradient text, purple-blue
  gradients, 3D illustrations.
- Chatbot-first AI framing: a UI dominated by a chat box, sparkles on every affordance, copy that
  implies autonomy. AI in Agenith lives inside the task, behind an approval.
- Literal cloning of a competitor's visual system without an identity of its own.

## Design Principles

1. **The decision is the interface.** Approvals, reviews and human choices are first-class
   domain concepts, so they are first-class visually: always findable, never buried in a menu,
   never auto-resolved. If the product is waiting on a human, that is the most legible thing
   on screen.

2. **AI proposes, the human disposes — and the UI says so.** Anything AI-generated is visibly
   marked as a proposal with an explicit accept/reject path and a visible provenance trail.
   Never render an AI suggestion in the same visual weight as a committed fact.

3. **Density without noise.** These users hold many projects at once; hiding information is not
   kindness. Earn density through hierarchy, alignment and restraint — one accent, one type
   family, one component vocabulary — not through boxes, borders and color.

4. **Context travels with the work.** Every artifact shows where it came from (idea → decision →
   task → run). Navigation should never force a user to reconstruct context they already gave us.

5. **Self-hosted means legible.** Operators run this themselves. States, errors, limits, quotas
   and integration health are shown plainly instead of abstracted away. No magic, no silent
   retries the user cannot see.

## Accessibility & Inclusion

- Target: **WCAG 2.2 AA**. Body text ≥ 4.5:1, large text ≥ 3:1, non-text/UI boundaries ≥ 3:1,
  including placeholder and disabled-but-informative text.
- Full keyboard operability on every flow, with a visible `:focus-visible` indicator meeting
  3:1 against its adjacent background. No keyboard traps in dialogs or the brainstorm canvas.
- Light and dark themes are mandatory and must both meet the contrast floor; theme follows the
  system by default with an explicit user override.
- `prefers-reduced-motion: reduce` is honored on every transition and reveal; the reduced path
  is a crossfade or an instant state change, never a removed affordance.
- Color is never the only carrier of state — status, approval outcome and run health always pair
  color with a label, icon or shape (covers deuteranopia/protanopia).
- `pt-BR` and `en-US` from the beginning; every string is a key in both locales, and layouts
  tolerate the length difference without truncation or overflow.
- Loading, empty and error states are required parts of a component, not follow-up work. Empty
  states teach the interface.

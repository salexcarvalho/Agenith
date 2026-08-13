# AI Gateway

## Goal

Provide a stable application contract over multiple AI providers while enforcing model catalog, budget/usage telemetry, project scope and approval policies.

## Provider contract (conceptual)

```python
class AIProviderPort:
    async def list_capabilities(...): ...
    async def generate(...): ...
    async def stream(...): ...
    async def embeddings(...): ...
```

Not every provider/model must implement every capability. Capability discovery is explicit.

## Providers planned

- OpenAI
- Anthropic
- Google Gemini
- NVIDIA
- future local/custom adapters

## BYOK hierarchy

1. installation/global provider credentials;
2. optional Workspace override when policy permits;
3. Project selects from allowed model catalog, never raw secret.

Credentials are encrypted at rest and never returned in full after save.

## Model catalog

Administrator defines concrete models with:
- provider;
- model ID;
- display name;
- capabilities (chat, reasoning, vision, tools, embedding, etc.);
- enabled state;
- optional cost metadata;
- allowed agent keys;
- default/context limits if known;
- policy tags.

Users choose among catalog entries made available in their scope. Agents may narrow choices further.

## Usage record

Capture when provider returns the information:
- request/run/step ID;
- provider/model;
- input/output/cached tokens;
- latency;
- success/failure;
- estimated cost + currency + pricing version/source;
- user/project/agent/skill.

Cost is explicitly an estimate unless provider billing reconciliation is implemented.

## Prompt/data controls

- never include other-project memory by default;
- minimize context sent to providers;
- tag generated artifacts as AI-assisted;
- do not log raw secrets;
- allow admins to disable providers/models.

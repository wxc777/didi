# Tech Stack and Architecture Baseline

## Baseline Stack
- React function components + hooks
- Vite build/dev workflow
- Tailwind + CSS variables
- React Router SPA shell
- Recharts for analytics visualization
- markdown rendering for long-form assistant/help content

## Architecture Patterns
- Page-level container + composable domain components.
- Shared primitives in `components/`.
- Domain-heavy components grouped by feature (e.g., benchmark).
- API wrappers in `lib/*-api.ts`.
- Type models in `lib/types.ts`.

## State and Data
- Local component state first.
- Polling/SSE where needed for runtime updates.
- Local persistence for preferences and user workflow continuity.

# State and Error Model

## State Management Strategy
- Local-first state (`useState`, `useCallback`).
- Lightweight persistence via `localStorage` for user preferences.
- Avoid heavyweight global stores unless complexity requires.

## Required UI States
Each feature should define:
- default/resting
- loading
- empty
- success
- error
- disabled
- focus-visible

## Error UX
- Toast for transient feedback.
- Inline banners for blocking/degraded system states.
- ErrorBoundary around critical heavy views.
- Error copy should indicate next action.

## Empty States
- Use icon + concise explanation + optional CTA.
- Distinguish “not loaded yet” from “loaded but empty”.

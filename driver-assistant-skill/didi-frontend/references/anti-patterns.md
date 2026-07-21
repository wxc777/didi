# Anti-Patterns

## Styling
- Hard-coded accent colors in JSX when tokens exist.
- Nested card stacks creating visual noise.
- Pure black/white extremes without theme intent.
- Gray text on saturated color backgrounds.
- Decorative glassmorphism outside intentional overlay use.

## Motion
- Bounce/elastic easing.
- Decorative motion that does not communicate state.
- Unbounded animation without reduced-motion handling.

## Interaction
- Multiple primary CTAs competing in one scope.
- Modal-first design when inline disclosure is clearer.
- Missing loading/empty/error states.
- Color-only status signaling.

## Architecture
- Premature heavy UI framework adoption.
- Unnecessary global state managers.
- Inconsistent style systems mixed ad hoc.
- Component duplication instead of extraction.

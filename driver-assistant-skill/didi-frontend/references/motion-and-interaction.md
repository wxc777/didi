# Motion and Interaction

## Core Animations
- `fadeIn` (general entry)
- `fadeInScale` (modal/popover entry)
- `slideInRight` / `slideInUp`
- `tabSlide`
- `countUp`
- `shimmer`
- optional staggered children (`.stagger > *`)

## Timing and Easing
Preferred:
- `ease-out`
- `cubic-bezier(0.22, 1, 0.36, 1)`
- `cubic-bezier(0.25, 1, 0.5, 1)`
- `cubic-bezier(0.4, 0, 0.2, 1)`

Avoid:
- bounce/elastic curves

## Micro-feedback
- Button hover: subtle lift + shadow increase.
- Button active: subtle scale down.
- Card hover: lift for clickable cards.
- Chevron rotation for disclosure state.
- Input focus ring with accent token.

## Accessibility
- Respect `prefers-reduced-motion` by effectively disabling non-essential animation.
- Motion should never block task completion.

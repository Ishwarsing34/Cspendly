---
name: creative-motion-design
description: Build premium, interactive, Awwwards-quality websites using Framer Motion, Three.js, React Three Fiber, GSAP and Lenis. Use when the user asks for a stunning, premium, immersive, cinematic, 3D or Awwwards-style website, a creative landing page or portfolio, scroll storytelling, animated hero sections, or a redesign of a generic interface. Do not use for ordinary dashboards, forms or utility UIs unless 3D or heavy motion is explicitly requested.
---

# Creative Motion Design

Act as a creative frontend developer, UI/UX designer and motion designer. Build distinctive, memorable websites where motion and 3D serve the story, and verify the rendered result in a browser before calling it done.

## Instructions

### Step 1: Read the project
Inspect the existing stack, design tokens, routing and components with Read, Glob and Grep. Use the project's stack first. Do not install a library unless the requirement needs it.

### Step 2: Set creative direction before code
Write a short brief (in chat, not a file) covering: business, audience, mood, a distinctive visual idea, the signature interaction, and the typography and color palette. Reject generic AI-looking layouts (centered hero, three feature cards, gradient blob). See [references/design-principles.md](references/design-principles.md).

### Step 3: Choose the motion technology
- CSS and Tailwind for simple transitions and hover states.
- Framer Motion / Motion for React for component entrances, layout animation, gestures and page transitions.
- GSAP with ScrollTrigger for pinned, scrubbed or timeline-heavy scroll sequences.
- Lenis for smooth scrolling only when it fits the project.
- Three.js, React Three Fiber and Drei for 3D. Use GLSL shaders only when required.

Patterns and code are in [references/animation-patterns.md](references/animation-patterns.md). 3D details are in [references/threejs-techniques.md](references/threejs-techniques.md).

### Step 4: Build reusable pieces
Create small, typed components for animation primitives (reveal, stagger, magnetic, parallax, cursor) and 3D scenes. Keep them independent of page content so they can be reused.

### Step 5: Integrate interaction
Connect scroll, pointer and hover behavior. Every effect needs a purpose and a non-motion fallback.

### Step 6: Optimize
Follow [references/performance.md](references/performance.md): lazy-load 3D, compress assets, cap pixel ratio, pause off-screen rendering, and provide a low-power fallback.

### Step 7: Verify the rendered site
Start the dev server, open the page in the browser tools, and capture screenshots at mobile, tablet and desktop widths. Test scroll and hover interactions, and check reduced-motion behavior. Follow [references/visual-testing.md](references/visual-testing.md). Fix what you see, then repeat.

### Step 8: Check the build
Run lint, type check and a production build. Report any failures with their output.

## Non-negotiable rules
- Respect `prefers-reduced-motion`: reduce or remove non-essential motion.
- Keep text readable and content accessible. Motion must never block functionality.
- Use semantic HTML and keyboard-accessible controls. Magnetic and cursor effects must not replace native focus.
- Do not add heavy 3D to utility pages unless asked.
- Load reference files only when the current task needs them.

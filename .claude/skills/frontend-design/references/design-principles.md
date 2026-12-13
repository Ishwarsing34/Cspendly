# Creative Design Principles

## Avoid the generic AI look
Reject these by default unless the brief asks for them:
- Centered hero with a gradient blob and a "Get started" button.
- Three identical feature cards with icons.
- Purple-to-blue gradients on dark backgrounds with glassmorphism on everything.
- Stock 3D spheres floating over nothing.
- Animation applied to every element equally.

## Start from an idea
Every site needs one organizing idea, such as a material, a physical metaphor, a diagrammatic system, or a single hero object that tells the story. Name it in the brief. Every section should extend that idea.

## Typography
- Pick one expressive display face and one readable text face. Limit weights.
- Use large display sizes with tight tracking. Use generous line height for body text (1.5 to 1.7).
- Keep line length between 45 and 75 characters.
- Use type as a graphic element when it fits: oversized words, outlined text, vertical labels.

## Whitespace
- Use intentional empty space to pace the scroll. Large gaps before a reveal make it land.
- Align to a grid, but break it once on purpose for emphasis.

## Color
- Use a restrained palette: one background, one text color, one accent, plus neutrals.
- Check contrast for body text (WCAG AA at minimum). Motion and 3D must not reduce contrast of text.
- Use color in 3D and shaders to echo the page palette.

## Hierarchy
- One primary focal point per viewport.
- Size and contrast set importance, not animation. Animation supports the hierarchy.

## Motion principles
- Motion should explain: show cause and effect, direct attention, or reveal content.
- Use easing curves with character (for example `[0.22, 1, 0.36, 1]`). Avoid default linear easing.
- Keep most UI motion between 200 and 900 ms. Longer motion is for scroll storytelling only.
- Be consistent: the same kind of element moves the same way everywhere.

## Responsive design
- Design mobile first. Replace heavy 3D with a static or simpler scene below a breakpoint.
- Reduce parallax and pinning on small screens. Pinned sections can cause scroll traps on phones.
- Make touch targets at least 44 px.

## Accessibility and usability
- Respect `prefers-reduced-motion`.
- Keep focus states visible. Do not remove outlines without a replacement.
- Use real links and buttons. Make sure all content is readable without JavaScript where possible.
- Provide captions or text alternatives for 3D content that carries meaning.

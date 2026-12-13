# Animation Patterns

Choose the simplest tool that does the job.

## Text reveals (Framer Motion)
Split headings into words or lines, then stagger them in.

```tsx
const container = { hidden: {}, show: { transition: { staggerChildren: 0.04 } } };
const word = {
  hidden: { y: "110%", opacity: 0 },
  show: { y: "0%", opacity: 1, transition: { duration: 0.9, ease: [0.22, 1, 0.36, 1] } },
};
```

Wrap each word in `overflow: hidden` so the mask reads as a reveal.

## Staggered entrances
Use `variants` with `staggerChildren` on a parent. Keep stagger between 0.03 and 0.08 seconds. Trigger with `whileInView` and `viewport={{ once: true, amount: 0.3 }}`.

## Magnetic buttons
Move the element a fraction of the pointer offset, then spring back.

```tsx
const x = useSpring(0, { stiffness: 200, damping: 15 });
const y = useSpring(0, { stiffness: 200, damping: 15 });
function onMove(e: React.PointerEvent<HTMLElement>) {
  const r = e.currentTarget.getBoundingClientRect();
  x.set((e.clientX - r.left - r.width / 2) * 0.3);
  y.set((e.clientY - r.top - r.height / 2) * 0.3);
}
function onLeave() { x.set(0); y.set(0); }
```

Apply only on fine pointers (`matchMedia("(pointer: fine)")`). Keep the button's own focus and click behavior.

## Custom cursor
Render a fixed element with `pointer-events: none`, follow the pointer with a spring, and scale it on hover over interactive targets. Hide the native cursor only on fine pointers, and never on touch devices.

## Parallax
Map scroll progress to a transform on separate layers.
- Framer Motion: `useScroll({ target })` then `useTransform(scrollYProgress, [0, 1], [0, -200])`.
- GSAP: `gsap.to(layer, { yPercent: -20, scrollTrigger: { scrub: true } })`.

Use a small range (20 to 80 px). Large parallax causes motion sickness.

## Scroll-driven storytelling (GSAP ScrollTrigger)
Pin a section and scrub a timeline to it.

```ts
gsap.timeline({
  scrollTrigger: { trigger: section, start: "top top", end: "+=150%", scrub: 1, pin: true },
})
  .to(scene, { scale: 1.1, rotate: 8 })
  .from(caption, { opacity: 0, y: 40 }, "<");
```

Use `scrub` with a value (0.5 to 1.5) for smoothing. Call `ScrollTrigger.refresh()` after layout changes. Kill timelines on unmount.

## Page transitions
Use `AnimatePresence` with a keyed route element, or a fixed overlay that wipes in, swaps routes, then wipes out. Keep the total under 800 ms. Always make the content reachable before the transition ends.

## Morphing shapes and fluid transitions
Interpolate SVG `d` paths with the same point count, or use Framer Motion `layout` and `layoutId` for shared-element transitions between states.

## Loading screens
Show a short, purposeful loader (a counter or a line) while assets load. Gate the hero reveal on a real load event, not a fixed timer. Cap the loader at about 1.5 s on fast connections, and skip it when the content is already cached.

## Micro-interactions
Use 150 to 250 ms for hover and press feedback. Scale to 0.97 on press, and animate color or underline on hover. Keep them consistent across the site.

## Reduced motion
```tsx
const reduce = useReducedMotion(); // framer-motion
```
When true, replace transforms with opacity fades or no animation. Stop scroll-scrubbed and looping effects.

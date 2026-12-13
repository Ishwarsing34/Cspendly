# Performance

## Budgets (guidelines)
- Initial JavaScript for the first view: aim under 200 KB gzipped, excluding 3D.
- 3D bundle loaded lazily after first paint.
- Target 60 fps on mid-range phones. Check frame time in the browser profiler.

## Code splitting
- Load R3F scenes with `React.lazy` and `Suspense`, and only on routes or sections that need them.
- Import only what you use from GSAP, Drei and Motion. Prefer named imports from subpaths.
- Use dynamic `import()` for heavy plugins.

## Assets
- Convert textures to KTX2 or WebP/AVIF. Resize to the displayed size.
- Compress GLB with Draco or Meshopt. Remove unused animations and materials.
- Use `loading="lazy"` for off-screen images and `decoding="async"`.
- Preload only the hero asset.

## Rendering
- Cap `dpr` at 1.5 or 2.
- Pause rendering when the canvas is off screen (IntersectionObserver) or the tab is hidden (`document.visibilityState`).
- Use `frameloop="demand"` in R3F for static or rarely changing scenes, and call `invalidate()` on change.
- Avoid real-time shadows and post-processing on mobile. Drop bloom and SSAO first.
- Reduce particle count and geometry detail based on device tier.

## Animation performance
- Animate `transform` and `opacity` only. Avoid animating layout properties (`top`, `width`, `margin`).
- Use `will-change` sparingly and remove it after the animation.
- Do not run scroll handlers that touch layout. Use ScrollTrigger or motion values.
- Batch React updates. Keep scroll-driven values out of React state.

## Low-power fallback
Detect the situation and degrade:
- `prefers-reduced-motion`: disable scrubbed, looping and parallax effects.
- No WebGL or low GPU tier (for example, via `navigator.hardwareConcurrency` or a short frame-time probe): show a static image or CSS version.
- Save-Data or slow connection: skip heavy assets.

## Memory
- Dispose three.js resources on unmount.
- Kill GSAP timelines and ScrollTriggers on unmount (`ctx.revert()` with `gsap.context`).
- Remove event listeners in cleanup functions.

## Checks before shipping
- Run a production build and inspect bundle sizes.
- Check the Performance panel for long tasks during scroll.
- Test one mid-range Android profile if available, or throttle CPU 4x in dev tools.

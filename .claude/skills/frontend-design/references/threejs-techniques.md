# Three.js and React Three Fiber Techniques

## Setup
- Use `@react-three/fiber` for the canvas and `@react-three/drei` for helpers (`useGLTF`, `Environment`, `Float`, `ContactShadows`, `OrbitControls`, `useScroll`).
- Mount one `<Canvas>` per visual region. Do not create many canvases.
- Set `dpr={[1, 2]}` to cap pixel ratio. Use `gl={{ antialias: true, powerPreference: "high-performance" }}` only when needed.

## Interactive 3D objects
- Read pointer position from `state.pointer` inside `useFrame` and ease rotation toward it with `THREE.MathUtils.damp`.
- Use `Float` from Drei for idle motion. Keep amplitude small.
- Use `onPointerOver` and `onPointerOut` for hover states, and set `document.body.style.cursor`.

```tsx
useFrame((state, dt) => {
  mesh.current.rotation.y = THREE.MathUtils.damp(mesh.current.rotation.y, state.pointer.x * 0.5, 4, dt);
});
```

## 3D product showcases
- Load compressed GLB files (Draco or Meshopt). Use `useGLTF.preload`.
- Use `Environment` with an HDR preset for believable reflections.
- Use `ContactShadows` instead of real-time shadow maps when possible.
- Drive camera moves from scroll with GSAP or Drei `ScrollControls`.

## Particle systems
- Use `THREE.Points` with a `BufferGeometry` and a single draw call. Never create one mesh per particle.
- Use `InstancedMesh` for many identical solid objects.
- Keep particle counts to a few thousand on mobile and tens of thousands on desktop.

## Backgrounds and shaders
- Use a full-screen plane with a fragment shader for gradients, noise and fluid effects. Pass `uTime` and `uResolution` as uniforms.
- Use `ShaderMaterial` in R3F with `extend` or raw GLSL strings. Keep shaders short.
- Render at half resolution for expensive effects.

## Scroll-linked 3D
- Use `useScroll` from Drei inside `ScrollControls` for scroll-driven scenes, or sync GSAP ScrollTrigger progress to a ref read in `useFrame`.
- Avoid React state updates on every scroll tick. Store progress in a ref or a motion value.

## Mouse-responsive scenes
- Normalize pointer to -1 to 1. Smooth it with damping. Clamp the range so the scene stays framed.

## Cleanup
- Dispose geometries, materials and textures on unmount. R3F handles most of this, but dispose manually created resources.
- Stop the render loop when the canvas is off screen (see [performance.md](performance.md)).

## Fallbacks
- Detect WebGL support. If unavailable, render a static image or CSS version of the scene.
- Offer a 2D or static poster for low-power devices.

# Visual Testing

Judge the rendered page, not only the source code.

## 1. Start the app
- Use the project's existing dev script. Find it in `package.json`.
- Wait until the server responds before opening the browser.

## 2. Capture the viewports
Take screenshots at these widths, each after the page has finished loading and the hero animation has settled:
- Mobile: 390 x 844
- Tablet: 768 x 1024
- Desktop: 1440 x 900

Capture the top of the page, then scroll and capture each major section.

## 3. Inspect each screenshot
Check for:
- Text clipped by masks or overflow.
- Overlapping elements, especially around pinned sections and 3D canvases.
- Empty or black canvases (a sign of failed WebGL or a missing asset).
- Contrast problems where motion or 3D sits behind text.
- Images or 3D stretched or cropped in a way that hides content.
- Horizontal scrolling on mobile.

## 4. Test interactions
- Hover each magnetic button and cursor target. Confirm the effect and that the click still works.
- Scroll slowly through pinned and scrubbed sections. Confirm the timeline completes and the next section is reachable.
- Click each navigation link and confirm page transitions finish and content loads.
- Confirm keyboard focus is visible when tabbing through the page.

## 5. Test reduced motion
Emulate `prefers-reduced-motion: reduce` and confirm:
- Scrubbed, looping and parallax effects are disabled or reduced.
- Content is still visible without waiting on animation.

## 6. Read the console
Check for errors and warnings, especially WebGL, hydration, missing assets and unhandled promise rejections. Fix them before moving on.

## 7. Check the build
Run lint, type checking and the production build. Confirm the production server renders the same as dev.

## 8. Iterate
Fix each issue, then repeat steps 2 to 7 until the screenshots match the creative direction and nothing is broken.

## Reporting
When finished, report:
- The viewports tested and what was checked.
- Issues found and fixed.
- Any issues left open, with the reason.
- Build, lint and type-check results, with output for any failure.

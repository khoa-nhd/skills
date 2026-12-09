# Act on pointerdown, not click

`click` fires when the button is released. A mouse press usually lasts 80–120 ms, a tap longer. Acting on `pointerdown` responds the instant the press starts: about 100 ms saved on every press. Nobody can say why the app feels better; it just does.

## Where it fits, where it doesn't

**Good targets:** cheap, reversible actions with no "slide off to cancel" expectation:

- tabs and segmented controls
- toggles, switches, checkboxes styled as buttons
- opening menus, dropdowns, popovers, accordions
- selecting an item in a list or picker (on mouse; see touch below)
- app-shell navigation in an SPA (sidebar items, bottom tab bar)

**Keep `click` for:**

- **Destructive or committing actions** (Delete, Send payment, Submit, Publish). Pressing and dragging off before releasing is how people cancel; pointerdown removes that escape.
- **Ordinary links** people open with Ctrl/Cmd-click, middle-click or "open in new tab". Navigating on pointerdown breaks those. For links, start the *prefetch* on pointerdown/touchstart and navigate on click: most of the gain, none of the risk (see prefetch.md).
- **Anything inside a touch-scrolled area.** On touch, pointerdown fires when a finger lands to start a scroll, so the item would activate on every scroll attempt.
- **Draggable things**, where a press might become a drag.
- **Native form controls** (`<select>`, `<input>`): leave their behaviour alone.

## Rules

- **Primary button only**: `event.button === 0`, and no modifier keys.
- **Keyboard and assistive tech still work.** Enter/Space and screen readers fire `click`, not `pointerdown`. Keep the `click` handler, and make sure one press never runs the action twice.
- **Touch is opt-in per target.** Act on pointerdown for `pointerType === 'mouse'` everywhere it fits; for touch and pen, only on targets that are not in a scrollable region (a fixed bottom tab bar, a toolbar).
- **Instant visual feedback too.** A `:active` style (slight scale or background change) shows the press even where the action itself stays on click.
- **Remove the old tap delay.** `touch-action: manipulation` on interactive elements (and `<meta name="viewport" content="width=device-width, initial-scale=1">`) stops browsers waiting for a possible double-tap zoom.

## Vanilla helper

```js
/**
 * Runs `handler` on press for mouse (and for touch/pen when `touch` is true),
 * and on click for keyboard, assistive tech and the remaining pointer types.
 */
export function onPress(el, handler, { touch = false } = {}) {
  let pressedAt = -Infinity;

  el.addEventListener('pointerdown', (e) => {
    if (e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    if (e.pointerType !== 'mouse' && !touch) return;
    pressedAt = e.timeStamp;
    handler(e);
  });

  el.addEventListener('click', (e) => {
    if (e.timeStamp - pressedAt < 1000) return;   // the click that ends a press we already handled
    handler(e);
  });
}

// Tabs
for (const tab of document.querySelectorAll('[role="tab"]')) {
  onPress(tab, () => selectTab(tab.id), { touch: true });   // the tab bar doesn't scroll
}
```

Comparing timestamps instead of a boolean flag avoids a stuck state when someone presses, slides off, and never produces a click.

## React hook

```jsx
import { useRef } from 'react';

export function usePress(handler, { touch = false } = {}) {
  const pressedAt = useRef(-Infinity);
  return {
    onPointerDown(e) {
      if (e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
      if (e.pointerType !== 'mouse' && !touch) return;
      pressedAt.current = e.timeStamp;
      handler(e);
    },
    onClick(e) {
      if (e.timeStamp - pressedAt.current < 1000) return;
      handler(e);
    },
  };
}

function Tabs({ tabs, active, onChange }) {
  return (
    <div role="tablist">
      {tabs.map((t) => (
        <TabButton key={t.id} tab={t} selected={t.id === active} onSelect={() => onChange(t.id)} />
      ))}
    </div>
  );
}

function TabButton({ tab, selected, onSelect }) {
  const press = usePress(onSelect, { touch: true });
  return (
    <button role="tab" aria-selected={selected} {...press}>
      {tab.label}
    </button>
  );
}
```

(Hooks can't be called inside `.map`, hence the small `TabButton` component.)

## Vue

```vue
<script setup>
const props = defineProps({ touch: Boolean });
const emit = defineEmits(['press']);
let pressedAt = -Infinity;

function down(e) {
  if (e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
  if (e.pointerType !== 'mouse' && !props.touch) return;
  pressedAt = e.timeStamp;
  emit('press', e);
}
function click(e) {
  if (e.timeStamp - pressedAt < 1000) return;
  emit('press', e);
}
</script>

<template>
  <button @pointerdown="down" @click="click"><slot /></button>
</template>
```

## CSS that goes with it

```css
button, [role="tab"], a { touch-action: manipulation; }
button:active, [role="tab"]:active { transform: scale(0.97); }
@media (prefers-reduced-motion: reduce) {
  button:active, [role="tab"]:active { transform: none; }
}
```

## Check it

- With a mouse, press and hold a tab: it switches before you release.
- Tab to it with the keyboard and press Enter or Space: it switches once, not twice.
- On a phone (or DevTools touch emulation), scroll a list by dragging on an item: nothing activates.
- Press Delete, slide off, release: nothing is deleted.

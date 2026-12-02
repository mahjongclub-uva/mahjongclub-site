import { useSyncExternalStore } from "react";

/** For one-off checks outside React: `matchMedia(REDUCED_MOTION).matches`. */
export const REDUCED_MOTION = "(prefers-reduced-motion: reduce)";

function subscribe(callback: () => void) {
  const media = window.matchMedia(REDUCED_MOTION);
  media.addEventListener("change", callback);
  return () => media.removeEventListener("change", callback);
}

/**
 * The visitor's reduced-motion setting, kept live. Null until hydration, so
 * callers can wait rather than guess before they know.
 */
export function useReducedMotion() {
  return useSyncExternalStore(
    subscribe,
    () => window.matchMedia(REDUCED_MOTION).matches,
    () => null,
  );
}

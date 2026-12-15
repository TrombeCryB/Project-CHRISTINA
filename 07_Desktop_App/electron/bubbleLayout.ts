export interface Rect {
  x: number;
  y: number;
  width: number;
  height: number;
}

export type BubblePlacement = 'top' | 'left' | 'right' | 'bottom';

export interface BubbleLayoutResult {
  x: number;
  y: number;
  width: number;
  height: number;
  placement: BubblePlacement;
  /** Tail offset along the anchored edge in pixels (for CSS pointer alignment) */
  tailOffsetPx: number;
}

/**
 * Computes screen bounds for the detached floating speech bubble window so it NEVER overlaps
 * Makise Kurisu's head or face in either full-body or bust view modes:
 *   1. Preferred: floating cleanly ABOVE Kurisu's head (pointing down).
 *   2. If near the top edge of the display: flips cleanly to the LEFT of her head (pointing right).
 *   3. If near the top-left corner: flips cleanly to the RIGHT of her head (pointing left).
 *   4. Extreme constrained viewport fallback: bottom of the pet window (below chin/chest, never head).
 */
export function computeBubbleBounds(
  petBounds: Rect,
  workArea: Rect,
  bubbleWidth: number,
  bubbleHeight: number,
  viewMode: 'full' | 'bust' = 'full',
): BubbleLayoutResult {
  const margin = 8;
  const gap = 6;
  const w = Math.max(220, Math.min(bubbleWidth, Math.max(220, workArea.width - margin * 2)));
  const h = Math.max(64, Math.min(bubbleHeight, Math.max(80, workArea.height - margin * 2)));

  // Top of Kurisu's head inside the pet window:
  // bust view frames her head right near the top edge (~2%); full view has ~8% headroom.
  const headTopOffset = viewMode === 'bust'
    ? Math.round(petBounds.height * 0.02)
    : Math.round(petBounds.height * 0.08);
  const headTopY = petBounds.y + headTopOffset;
  const petCenterX = petBounds.x + petBounds.width / 2;

  const clampX = (rawX: number) =>
    Math.round(Math.max(workArea.x + margin, Math.min(workArea.x + workArea.width - w - margin, rawX)));
  const clampY = (rawY: number) =>
    Math.round(Math.max(workArea.y + margin, Math.min(workArea.y + workArea.height - h - margin, rawY)));

  // 1. Preferred: cleanly ABOVE Kurisu's head
  const topY = headTopY - h - gap;
  if (topY >= workArea.y + margin) {
    const x = clampX(petCenterX - w / 2);
    const tailOffsetPx = Math.round(Math.max(26, Math.min(w - 26, petCenterX - x)));
    return { x, y: Math.round(topY), width: w, height: h, placement: 'top', tailOffsetPx };
  }

  // 2. Near top edge: place cleanly to the LEFT of the pet window
  const leftSpace = petBounds.x - workArea.x;
  if (leftSpace >= w + margin + gap) {
    const x = Math.round(petBounds.x - w - gap);
    const y = clampY(headTopY + 8);
    const tailOffsetPx = Math.round(Math.max(22, Math.min(h - 22, headTopY + 42 - y)));
    return { x, y, width: w, height: h, placement: 'left', tailOffsetPx };
  }

  // 3. Near top-left corner: place cleanly to the RIGHT of the pet window
  const rightStart = petBounds.x + petBounds.width + gap;
  const rightSpace = workArea.x + workArea.width - rightStart;
  if (rightSpace >= w + margin) {
    const x = Math.round(rightStart);
    const y = clampY(headTopY + 8);
    const tailOffsetPx = Math.round(Math.max(22, Math.min(h - 22, headTopY + 42 - y)));
    return { x, y, width: w, height: h, placement: 'right', tailOffsetPx };
  }

  // 4. Constrained fallback: anchor to bottom of pet window (never covers head/face)
  const x = clampX(petCenterX - w / 2);
  const y = clampY(petBounds.y + petBounds.height - h - margin);
  return { x, y, width: w, height: h, placement: 'bottom', tailOffsetPx: Math.round(w / 2) };
}

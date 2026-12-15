import { describe, expect, it } from 'vitest';
import { computeBubbleBounds } from '../electron/bubbleLayout';

describe('Detached Speech Bubble Non-Overlapping Layout', () => {
  const workArea = { x: 0, y: 25, width: 1512, height: 920 };

  it('places the bubble cleanly ABOVE Kurisu head when sitting near bottom-right (bust mode)', () => {
    const pet = { x: 1120, y: 410, width: 368, height: 528 };
    const layout = computeBubbleBounds(pet, workArea, 316, 210, 'bust');

    expect(layout.placement).toBe('top');
    // Entire bubble bottom edge MUST stay strictly above the top of Kurisu's head!
    const headTopY = pet.y + Math.round(pet.height * 0.02);
    expect(layout.y + layout.height).toBeLessThan(headTopY);
    expect(layout.y).toBeGreaterThanOrEqual(workArea.y + 8);
    expect(layout.x + layout.width).toBeLessThanOrEqual(workArea.x + workArea.width - 8);
  });

  it('flips cleanly to the LEFT of Kurisu head when she is dragged to the top-right corner', () => {
    const pet = { x: 1120, y: 30, width: 368, height: 528 };
    const layout = computeBubbleBounds(pet, workArea, 316, 190, 'bust');

    expect(layout.placement).toBe('left');
    // Entire bubble right edge MUST stay strictly to the left of the pet window!
    expect(layout.x + layout.width).toBeLessThan(pet.x);
    expect(layout.x).toBeGreaterThanOrEqual(workArea.x + 8);
  });

  it('flips cleanly to the RIGHT of Kurisu head when she is in the top-left corner', () => {
    const pet = { x: 12, y: 30, width: 368, height: 528 };
    const layout = computeBubbleBounds(pet, workArea, 316, 190, 'full');

    expect(layout.placement).toBe('right');
    expect(layout.x).toBeGreaterThan(pet.x + pet.width);
    expect(layout.x + layout.width).toBeLessThanOrEqual(workArea.x + workArea.width - 8);
  });

  it('falls back to bottom anchor (never head) on an ultra-narrow viewport', () => {
    const tinyWork = { x: 0, y: 0, width: 420, height: 560 };
    const pet = { x: 20, y: 10, width: 380, height: 540 };
    const layout = computeBubbleBounds(pet, tinyWork, 316, 140, 'bust');

    expect(layout.placement).toBe('bottom');
    // Anchored near the bottom, well below Kurisu's head/face (top ~45%)
    expect(layout.y).toBeGreaterThan(pet.y + pet.height * 0.55);
  });
});

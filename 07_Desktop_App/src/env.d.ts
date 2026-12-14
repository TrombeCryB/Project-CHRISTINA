/// <reference types="vite/client" />
import type { ChristinaBridge } from '../electron/preload';

declare global {
  interface Window {
    christina?: ChristinaBridge;
    __CHRISTINA__?: {
      switchSkin: (skinId: string) => Promise<void>;
      setExpression: (primary: string, secondary?: string, weight?: number, playVoice?: boolean) => void;
      setMotion: (motion: string) => void;
      toggleProp: (prop: string, enabled?: boolean) => void;
      speak: (opts: { voiceId?: string; text?: string; expression?: string }) => Promise<void>;
      getState: () => Record<string, unknown>;
      getRenderStats: () => Record<string, unknown>;
      openPanel: (open: boolean) => void;
      setView: (zoom: number, x?: number, y?: number) => void;
      setViewMode: (mode: 'full' | 'bust') => void;
      setArmPose: (mode: 'auto' | 'relaxed' | 'crossed') => void;
      setShowQuickPills: (visible: boolean) => void;
      clearView: () => void;
    };
  }
}

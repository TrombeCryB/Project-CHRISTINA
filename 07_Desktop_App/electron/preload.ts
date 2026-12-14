import { contextBridge, ipcRenderer } from 'electron';

export interface ChristinaBridge {
  setIgnoreMouseEvents: (ignore: boolean) => void;
  startDrag: () => void;
  moveDrag: () => void;
  endDrag: () => void;
  moveWindowBy: (dx: number, dy: number) => void;
  setWindowScale: (scale: number) => void;
  setAlwaysOnTop: (onTop: boolean) => void;
  setOpenAtLogin: (enabled: boolean) => void;
  hideWindow: () => void;
  showWindow: () => void;
  getSettings: () => Promise<Record<string, unknown>>;
  saveSettings: (patch: Record<string, unknown>) => Promise<void>;
  getApiInfo: () => Promise<{ host: string; port: number; token: string }>;
  synthesizeColabTts: (req: { endpoint: string; text: string; speaker: string; language: string }) => Promise<{ ok: boolean; audioBase64?: string; mimeType?: string; error?: string }>;
  reportStatus: (status: Record<string, unknown>) => void;
  onGlobalCursor: (cb: (pos: { normX: number; normY: number }) => void) => () => void;
  onAgentCommand: (cb: (msg: { cmd: string; payload: Record<string, unknown> }) => void) => () => void;
  onToggleControls: (cb: () => void) => () => void;
  onClickThroughChanged: (cb: (locked: boolean) => void) => () => void;
  onStatusChipChanged: (cb: (visible: boolean) => void) => () => void;
}

const bridge: ChristinaBridge = {
  setIgnoreMouseEvents: (ignore) => ipcRenderer.send('pet:ignore-mouse', ignore),
  startDrag: () => ipcRenderer.send('pet:drag-start'),
  moveDrag: () => ipcRenderer.send('pet:drag-move'),
  endDrag: () => ipcRenderer.send('pet:drag-end'),
  moveWindowBy: (dx, dy) => ipcRenderer.send('pet:move-by', { dx, dy }),
  setWindowScale: (scale) => ipcRenderer.send('pet:set-scale', scale),
  setAlwaysOnTop: (onTop) => ipcRenderer.send('pet:set-always-on-top', onTop),
  setOpenAtLogin: (enabled) => ipcRenderer.send('pet:set-open-at-login', enabled),
  hideWindow: () => ipcRenderer.send('pet:hide'),
  showWindow: () => ipcRenderer.send('pet:show'),
  getSettings: () => ipcRenderer.invoke('pet:get-settings'),
  saveSettings: (patch) => ipcRenderer.invoke('pet:save-settings', patch),
  getApiInfo: () => ipcRenderer.invoke('pet:get-api-info'),
  synthesizeColabTts: (req) => ipcRenderer.invoke('pet:colab-tts', req),
  reportStatus: (status) => ipcRenderer.send('pet:status-report', status),
  onGlobalCursor: (cb) => {
    const listener = (_e: unknown, pos: { normX: number; normY: number }) => cb(pos);
    ipcRenderer.on('pet:global-cursor', listener);
    return () => ipcRenderer.removeListener('pet:global-cursor', listener);
  },
  onAgentCommand: (cb) => {
    const listener = (_e: unknown, msg: { cmd: string; payload: Record<string, unknown> }) => cb(msg);
    ipcRenderer.on('pet:agent-command', listener);
    return () => ipcRenderer.removeListener('pet:agent-command', listener);
  },
  onToggleControls: (cb) => {
    const listener = () => cb();
    ipcRenderer.on('pet:toggle-controls', listener);
    return () => ipcRenderer.removeListener('pet:toggle-controls', listener);
  },
  onClickThroughChanged: (cb) => {
    const listener = (_e: unknown, locked: boolean) => cb(locked);
    ipcRenderer.on('pet:click-through-changed', listener);
    return () => ipcRenderer.removeListener('pet:click-through-changed', listener);
  },
  onStatusChipChanged: (cb) => {
    const listener = (_e: unknown, visible: boolean) => cb(visible);
    ipcRenderer.on('pet:status-chip-changed', listener);
    return () => ipcRenderer.removeListener('pet:status-chip-changed', listener);
  },
};

contextBridge.exposeInMainWorld('christina', bridge);

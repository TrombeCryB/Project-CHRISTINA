import React, { useEffect, useRef, useState, useCallback } from 'react';
import { Live2DEngine } from './engine/live2dRenderer';
import { EXPRESSIONS, EXPRESSION_MAP, ExpressionController, type ExpressionName } from './engine/expressionSystem';
import { MotionController } from './engine/motionSystem';
import { PetStateMachine, type PetStateSnapshot } from './engine/stateMachine';
import { VoiceEngine, type VoiceEntry } from './engine/voiceEngine';
import { SKIN_CATALOG, SKIN_MAP, PROP_CATALOG, ALL_MOTIONS, type PropId } from './engine/skinsCatalog';

const MOTION_LABELS: Record<string, string> = {
  idle: '自然站立',
  observe: '左右观察',
  think: '托腮思考',
  greeting: '打招呼',
  arms_crossed: '抱臂冷静',
  hair_tuck: '轻微撩发',
  stretch: '伸懒腰',
  yawn: '打哈欠',
  nod: '点头确认',
  shake_head: '摇头否定',
  sit_edge: '坐屏幕边缘',
  desk_sleep: '趴桌小憩',
  laptop_work: '使用笔记本',
  read_notes: '阅读研究资料',
  check_phone: '查看手机',
  drink_dr_pepper: '喝 Dr Pepper',
  zone_out: '发呆放空',
  typing: '操作键盘',
  look_user: '注视用户',
};

type PanelTab = 'skins' | 'expressions' | 'motions' | 'agent' | 'settings';

export function App() {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const engineRef = useRef<Live2DEngine | null>(null);
  const exprCtrlRef = useRef(new ExpressionController());
  const motionCtrlRef = useRef(new MotionController());
  const fsmRef = useRef(new PetStateMachine('Skin_08_Reboot_Default'));
  const voiceRef = useRef<VoiceEngine | null>(null);

  const [petState, setPetState] = useState<PetStateSnapshot>(() => fsmRef.current.getSnapshot());
  const [skinFading, setSkinFading] = useState(false);
  const [panelOpen, setPanelOpen] = useState(false);
  const [activeTab, setActiveTab] = useState<PanelTab>('skins');
  const [subtitle, setSubtitle] = useState('');
  const [subtitleCn, setSubtitleCn] = useState('');
  const [speakerTag, setSpeakerTag] = useState('KURISU');
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [voices, setVoices] = useState<VoiceEntry[]>([]);
  const [apiInfo, setApiInfo] = useState<{ host: string; port: number; token: string }>({
    host: '127.0.0.1', port: 38274, token: '',
  });

  // User preferences
  const [scale, setScale] = useState(1.0);
  const [viewMode, setViewMode] = useState<'full' | 'bust'>('full');
  const [showStatusChip, setShowStatusChip] = useState(false);
  const [armPoseMode, setArmPoseMode] = useState<'auto' | 'relaxed' | 'crossed'>('auto');
  const armPoseModeRef = useRef<'auto' | 'relaxed' | 'crossed'>('auto');
  armPoseModeRef.current = armPoseMode;
  const [alwaysOnTop, setAlwaysOnTop] = useState(true);
  const [clickThroughLocked, setClickThroughLocked] = useState(false);
  const [muted, setMuted] = useState(false);
  const [volume, setVolume] = useState(0.88);
  const [fpsMode, setFpsMode] = useState<60 | 30 | 15>(60);
  const [openAtLogin, setOpenAtLogin] = useState(false);
  const [autoVoiceOnExpr, setAutoVoiceOnExpr] = useState(true);
  const [colabEndpoint, setColabEndpoint] = useState('https://aadcae2b3627ebd152.gradio.live');

  // Expression blending state
  const [secondaryExpr, setSecondaryExpr] = useState<ExpressionName | ''>('');
  const [blendWeight, setBlendWeight] = useState(0.45);

  // Live Colab TTS input box (defaults to authentic Japanese Makise Kurisu)
  const [ttsInput, setTtsInput] = useState('仮説を立てたなら、まずは検証しなさい。話はそれからよ。');
  const [ttsSpeaker, setTtsSpeaker] = useState<'kurisu' | 'amadeus' | 'phone'>('kurisu');
  const [ttsLang, setTtsLang] = useState<'Japanese' | 'Chinese' | 'English'>('Japanese');
  const [ttsBusy, setTtsBusy] = useState(false);

  // Telemetry
  const [renderStats, setRenderStats] = useState({ fps: 60, meshCount: 0, parameterCount: 0, skinSwitchCount: 0, lastSwitchMs: 0 });
  const [bootError, setBootError] = useState('');

  // Pointer drag state
  const dragRef = useRef<{ active: boolean; moved: boolean; lastX: number; lastY: number }>({
    active: false, moved: false, lastX: 0, lastY: 0,
  });
  const bubbleTimerRef = useRef<number | null>(null);
  const autoVoiceRef = useRef(true);
  autoVoiceRef.current = autoVoiceOnExpr;

  const showTimedBubble = useCallback((text: string, tag = 'KURISU', durationMs = 5200, cn = '') => {
    setSubtitle(text);
    setSubtitleCn(cn);
    setSpeakerTag(tag.toUpperCase());
    if (bubbleTimerRef.current) window.clearTimeout(bubbleTimerRef.current);
    bubbleTimerRef.current = window.setTimeout(() => {
      setSubtitle((cur) => {
        if (cur === text) {
          setSubtitleCn('');
          return '';
        }
        return cur;
      });
    }, durationMs);
  }, []);

  const switchSkin = useCallback(async (skinId: string, speakReaction = true) => {
    const skin = SKIN_MAP[skinId];
    if (!skin || !engineRef.current) return;
    fsmRef.current.dispatch({ type: 'SKIN_CHANGE_START', skinId });
    setSkinFading(true);
    try {
      await engineRef.current.loadSkin(skin.id, skin.p2lrtUrl, 1.0);
      const eff = fsmRef.current.dispatch({ type: 'SKIN_CHANGE_DONE', skinId: skin.id });
      if (eff.expression) exprCtrlRef.current.setExpression(eff.expression);
      window.christina?.saveSettings({ skinId: skin.id });
      if (speakReaction && autoVoiceRef.current && eff.voiceId) {
        voiceRef.current?.playVoiceId(eff.voiceId);
      }
    } catch (e: any) {
      setBootError(String(e?.message || e));
    } finally {
      window.setTimeout(() => setSkinFading(false), 90);
    }
  }, []);

  const triggerExpression = useCallback(
    (primary: ExpressionName, secondary?: ExpressionName, weight = 0.45, playVoice = autoVoiceRef.current) => {
      const blend = { primary, secondary: secondary || undefined, secondaryWeight: weight };
      fsmRef.current.dispatch({ type: 'USER_SET_EXPRESSION', blend });
      exprCtrlRef.current.setExpression(blend);
      if (playVoice) {
        const def = EXPRESSION_MAP[primary];
        if (def) voiceRef.current?.playVoiceId(def.voiceId);
      }
    },
    [],
  );

  const triggerMotion = useCallback((motion: string) => {
    fsmRef.current.dispatch({ type: 'USER_SET_MOTION', motion });
    motionCtrlRef.current.setMotion(motion);
  }, []);

  const toggleProp = useCallback((prop: PropId, enabled?: boolean) => {
    const eff = fsmRef.current.dispatch({ type: 'USER_TOGGLE_PROP', prop, enabled });
    if (eff.expression) exprCtrlRef.current.setExpression(eff.expression);
    if (eff.motion) motionCtrlRef.current.setMotion(eff.motion);
    if (eff.voiceId && autoVoiceRef.current) voiceRef.current?.playVoiceId(eff.voiceId);
  }, []);

  const handleSpeak = useCallback(
    async (opts: {
      voiceId?: string;
      text?: string;
      expression?: string;
      audioUrl?: string;
      audioBase64?: string;
      mimeType?: string;
    }) => {
      if (opts.expression && opts.expression in EXPRESSION_MAP) {
        exprCtrlRef.current.setExpression({ primary: opts.expression as ExpressionName });
      }
      if (opts.audioBase64) {
        await voiceRef.current?.playBase64Audio(opts.audioBase64, opts.mimeType || 'audio/wav', opts.text || '');
      } else if (opts.audioUrl) {
        await voiceRef.current?.playAudioUrl(opts.audioUrl, opts.text || '');
      } else if (opts.voiceId) {
        await voiceRef.current?.playVoiceId(opts.voiceId);
      } else if (opts.expression && opts.expression in EXPRESSION_MAP) {
        const ok = await voiceRef.current?.playForExpression(opts.expression);
        if (!ok && opts.text) showTimedBubble(opts.text, 'KURISU');
      } else if (opts.text) {
        showTimedBubble(opts.text, 'KURISU');
      }
    },
    [showTimedBubble],
  );

  // Initialize Live2D Engine, Voice Engine, IPC & Idle Loop
  useEffect(() => {
    const unsubFsm = fsmRef.current.subscribe((snap) => setPetState(snap));

    const voice = new VoiceEngine((vs) => {
      setIsSpeaking(vs.speaking);
      if (vs.speaking) {
        fsmRef.current.dispatch({ type: 'SPEAK_START' });
        if (vs.subtitle) {
          setSubtitle(vs.subtitle);
          setSubtitleCn(vs.subtitleCn || '');
          setSpeakerTag((vs.speaker || 'kurisu').toUpperCase());
        }
      } else {
        fsmRef.current.dispatch({ type: 'SPEAK_END' });
        if (bubbleTimerRef.current) window.clearTimeout(bubbleTimerRef.current);
        bubbleTimerRef.current = window.setTimeout(() => {
          setSubtitle('');
          setSubtitleCn('');
        }, 1800);
      }
    });
    voiceRef.current = voice;

    const canvas = canvasRef.current;
    if (!canvas) return () => unsubFsm();

    const engine = new Live2DEngine(canvas, (dt) => {
      const exprOut = exprCtrlRef.current.update(dt);
      const activePrimary = exprCtrlRef.current.getActiveBlend().primary;
      const primaryDef = EXPRESSION_MAP[activePrimary] ?? EXPRESSION_MAP.Neutral;
      const lipOut = voice.sampleLipSync(dt);
      const motionOut = motionCtrlRef.current.update(
        dt,
        primaryDef.eyeCloseFloor ?? 1.0,
        exprOut.bodyPose,
        lipOut.speaking ? lipOut.openY : 0,
      );
      const gaze = motionCtrlRef.current.getGaze();

      // Official Steins;Gate Re:Boot E-mote Pose A (hanging) <-> Pose B (arms-crossed) switching!
      const curMotion = motionCtrlRef.current.getMotion();
      let armPose: 0 | 1 = 0;
      if (armPoseModeRef.current === 'crossed') {
        armPose = 1;
      } else if (armPoseModeRef.current === 'relaxed') {
        armPose = 0;
      } else {
        const crossedMotions = new Set(['arms_crossed', 'think', 'observe']);
        const crossedExprs = new Set<ExpressionName>(['Tsundere', 'Annoyed', 'Angry', 'Disdain', 'Smirk', 'Focused', 'Determined']);
        if (crossedMotions.has(curMotion) || (curMotion === 'idle' && crossedExprs.has(activePrimary))) {
          armPose = 1;
        }
      }

      return {
        exprParams: exprOut.params,
        headBias: exprOut.headBias,
        motion: motionOut,
        lip: lipOut,
        gaze,
        armPose,
      };
    });
    engineRef.current = engine;

    // Boot sequence
    (async () => {
      const [saved, info, manifest] = await Promise.all([
        window.christina?.getSettings().catch(() => null),
        window.christina?.getApiInfo().catch(() => null),
        voice.loadManifest('./voices/voices_manifest.json'),
      ]);

      if (manifest) {
        setVoices(manifest.voices);
        if (manifest.gradio_endpoint) setColabEndpoint(manifest.gradio_endpoint);
      }
      if (info) setApiInfo(info);

      let initSkin = 'Skin_08_Reboot_Default';
      if (saved) {
        if (typeof saved.skinId === 'string' && SKIN_MAP[saved.skinId]) initSkin = saved.skinId;
        if (typeof saved.scale === 'number') setScale(saved.scale);
        if (saved.viewMode === 'full' || saved.viewMode === 'bust') {
          setViewMode(saved.viewMode);
          engine.setViewMode(saved.viewMode);
        }
        if (typeof saved.showStatusChip === 'boolean') setShowStatusChip(saved.showStatusChip);
        if (typeof saved.alwaysOnTop === 'boolean') setAlwaysOnTop(saved.alwaysOnTop);
        if (typeof saved.clickThroughLocked === 'boolean') setClickThroughLocked(saved.clickThroughLocked);
        if (typeof saved.muted === 'boolean') { setMuted(saved.muted); voice.setMuted(saved.muted); }
        if (typeof saved.volume === 'number') { setVolume(saved.volume); voice.setVolume(saved.volume); }
        if (saved.fpsMode === 60 || saved.fpsMode === 30 || saved.fpsMode === 15) {
          setFpsMode(saved.fpsMode);
          engine.setTargetFps(saved.fpsMode);
        }
        if (typeof saved.openAtLogin === 'boolean') setOpenAtLogin(saved.openAtLogin);
        if (typeof saved.autoVoiceOnExpression === 'boolean') setAutoVoiceOnExpr(saved.autoVoiceOnExpression);
        if (typeof saved.colabGradioUrl === 'string' && saved.colabGradioUrl) setColabEndpoint(saved.colabGradioUrl);
      }

      try {
        const skin = SKIN_MAP[initSkin] ?? SKIN_CATALOG[0];
        await engine.loadSkin(skin.id, skin.p2lrtUrl, 1.0);
        fsmRef.current.dispatch({ type: 'SKIN_CHANGE_DONE', skinId: skin.id });
        exprCtrlRef.current.setExpression({ primary: 'Smile' });
        showTimedBubble(
          'システム接続完了。……一応確認しておくけど、今日の実験は何から始めるつもり？',
          'KURISU',
          5000,
          '系统连接完成。……先确认一下，今天的实验你打算从哪项开始？',
        );
      } catch (e: any) {
        setBootError(`Live2D 初始化失败: ${e?.message || e}`);
      }
    })();

    // IPC listeners from Electron Main Process
    const unsubCursor = window.christina?.onGlobalCursor(({ normX, normY }) => {
      motionCtrlRef.current.setGazeTarget(normX, normY);
    });
    const unsubToggle = window.christina?.onToggleControls(() => setPanelOpen((o) => !o));
    const unsubLock = window.christina?.onClickThroughChanged((locked) => setClickThroughLocked(locked));
    const unsubStatusChip = window.christina?.onStatusChipChanged((visible) => setShowStatusChip(visible));
    const unsubAgent = window.christina?.onAgentCommand(({ cmd, payload }) => {
      if (cmd === 'expression' && typeof payload.expression === 'string') {
        triggerExpression(
          payload.expression as ExpressionName,
          typeof payload.secondary === 'string' ? (payload.secondary as ExpressionName) : undefined,
          typeof payload.secondaryWeight === 'number' ? payload.secondaryWeight : 0.45,
          payload.playVoice === true,
        );
      } else if (cmd === 'motion' && typeof payload.motion === 'string') {
        triggerMotion(payload.motion);
        if (typeof payload.prop === 'string') toggleProp(payload.prop as PropId, true);
      } else if (cmd === 'skin' && typeof payload.skinId === 'string') {
        switchSkin(payload.skinId, false);
      } else if (cmd === 'speak') {
        handleSpeak(payload as any);
      } else if (cmd === 'look-at' && typeof payload.x === 'number' && typeof payload.y === 'number') {
        motionCtrlRef.current.setGazeTarget(payload.x, payload.y);
      } else if (cmd === 'notification' && typeof payload.text === 'string') {
        if (typeof payload.agentStatus === 'string') {
          const eff = fsmRef.current.dispatch({
            type: 'AGENT_EVENT',
            status: payload.agentStatus as any,
            expression: payload.expression as ExpressionName | undefined,
          });
          if (eff.expression) exprCtrlRef.current.setExpression(eff.expression);
          if (eff.motion) motionCtrlRef.current.setMotion(eff.motion);
        } else if (typeof payload.expression === 'string' && payload.expression in EXPRESSION_MAP) {
          exprCtrlRef.current.setExpression({ primary: payload.expression as ExpressionName });
        }
        if (typeof payload.voiceId === 'string') {
          voiceRef.current?.playVoiceId(payload.voiceId);
        }
        showTimedBubble(payload.text, String(payload.title || 'AMADEUS'), 6500);
      } else if (cmd === 'state') {
        if (typeof payload.agentStatus === 'string') {
          const eff = fsmRef.current.dispatch({ type: 'AGENT_EVENT', status: payload.agentStatus as any });
          if (eff.expression) exprCtrlRef.current.setExpression(eff.expression);
          if (eff.motion) motionCtrlRef.current.setMotion(eff.motion);
          if (eff.voiceId && autoVoiceRef.current) voiceRef.current?.playVoiceId(eff.voiceId);
        } else if (typeof payload.state === 'string') {
          const eff = fsmRef.current.dispatch({ type: 'SET_STATE', state: payload.state as any });
          if (eff.expression) exprCtrlRef.current.setExpression(eff.expression);
          if (eff.motion) motionCtrlRef.current.setMotion(eff.motion);
        }
      }
    });

    // Expose programmatic test & automation bridge for Playwright QA
    window.__CHRISTINA__ = {
      switchSkin: (id) => switchSkin(id, false),
      setExpression: (p, s, w, pv) =>
        triggerExpression(p as ExpressionName, s as ExpressionName | undefined, w ?? 0.45, pv ?? false),
      setMotion: (m) => triggerMotion(m),
      toggleProp: (p, en) => toggleProp(p as PropId, en),
      speak: (opts) => handleSpeak(opts),
      getState: () => ({ ...fsmRef.current.getSnapshot(), subtitle, isSpeaking, voicesCount: voice.getVoices().length }),
      getRenderStats: () => ({ ...engine.getStats() }),
      openPanel: (open) => setPanelOpen(open),
      setView: (z: number, x = 0, y = 0) => engine.setView(z, x, y),
      setViewMode: (m: 'full' | 'bust') => {
        setViewMode(m);
        engine.setViewMode(m);
      },
      setArmPose: (m: 'auto' | 'relaxed' | 'crossed') => {
        armPoseModeRef.current = m;
        setArmPoseMode(m);
      },
      clearView: () => engine.clearViewOverride(),
    };

    // Telemetry + idle state timer (every 1s)
    const timer = window.setInterval(() => {
      const stats = engine.getStats();
      setRenderStats(stats);
      const eff = fsmRef.current.dispatch({ type: 'IDLE_TICK', now: Date.now() });
      if (eff.expression) exprCtrlRef.current.setExpression(eff.expression);
      if (eff.motion) motionCtrlRef.current.setMotion(eff.motion);
      const snap = fsmRef.current.getSnapshot();
      window.christina?.reportStatus({
        coreState: snap.coreState,
        skinId: snap.skinId,
        expression: snap.expression.primary,
        motion: snap.motion,
        activeProps: snap.activeProps,
        agentStatus: snap.agentStatus,
        fps: stats.fps,
        meshCount: stats.meshCount,
        parameterCount: stats.parameterCount,
      });
    }, 1000);

    return () => {
      window.clearInterval(timer);
      unsubFsm();
      unsubCursor?.();
      unsubToggle?.();
      unsubLock?.();
      unsubStatusChip?.();
      unsubAgent?.();
      voice.stop();
      engine.dispose();
    };
  }, [switchSkin, triggerExpression, triggerMotion, toggleProp, handleSpeak, showTimedBubble]);

  // Precision click-through: ignore mouse when pointer is over transparent canvas area
  const handlePointerMove = (e: React.PointerEvent<HTMLDivElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const nx = ((e.clientX - rect.left) / rect.width) * 2 - 1;
    const ny = 1 - ((e.clientY - rect.top) / rect.height) * 2;
    motionCtrlRef.current.setGazeTarget(nx, ny);

    if (dragRef.current.active) {
      const dx = e.screenX - dragRef.current.lastX;
      const dy = e.screenY - dragRef.current.lastY;
      if (Math.abs(dx) > 1 || Math.abs(dy) > 1) {
        dragRef.current.moved = true;
        if (window.christina?.moveDrag) {
          window.christina.moveDrag();
        } else {
          window.christina?.moveWindowBy(dx, dy);
        }
        dragRef.current.lastX = e.screenX;
        dragRef.current.lastY = e.screenY;
      }
      return;
    }

    if (panelOpen) {
      window.christina?.setIgnoreMouseEvents(false);
      return;
    }
    const target = e.target as HTMLElement;
    const onUi = !!target.closest('.quick-pills, .speech-bubble, .control-panel');
    if (onUi) {
      window.christina?.setIgnoreMouseEvents(false);
    } else {
      const hit = engineRef.current?.hitTest(e.clientX, e.clientY);
      window.christina?.setIgnoreMouseEvents(!hit);
    }
  };

  const handlePointerDown = (e: React.PointerEvent<HTMLDivElement>) => {
    if (panelOpen || e.button !== 0) return;
    const target = e.target as HTMLElement;
    if (target.closest('.quick-pills, .speech-bubble, .control-panel')) return;
    const hit = engineRef.current?.hitTest(e.clientX, e.clientY);
    if (!hit) return;
    dragRef.current = { active: true, moved: false, lastX: e.screenX, lastY: e.screenY };
    window.christina?.startDrag?.();
    e.currentTarget.setPointerCapture(e.pointerId);
  };

  const handlePointerUp = (e: React.PointerEvent<HTMLDivElement>) => {
    if (!dragRef.current.active) return;
    const wasMoved = dragRef.current.moved;
    dragRef.current.active = false;
    window.christina?.endDrag?.();
    try {
      e.currentTarget.releasePointerCapture(e.pointerId);
    } catch {}

    if (wasMoved) {
      const eff = fsmRef.current.dispatch({ type: 'USER_DRAG_END' });
      if (eff.expression) exprCtrlRef.current.setExpression(eff.expression);
      return;
    }

    const hit = engineRef.current?.hitTest(e.clientX, e.clientY);
    const eff = fsmRef.current.dispatch({
      type: hit === 'head' ? 'USER_CLICK_HEAD' : 'USER_CLICK_BODY',
    });
    if (eff.expression) exprCtrlRef.current.setExpression(eff.expression);
    if (eff.motion) motionCtrlRef.current.setMotion(eff.motion);
    if (eff.voiceId && autoVoiceOnExpr) voiceRef.current?.playVoiceId(eff.voiceId);
  };

  const handleContextMenu = (e: React.MouseEvent) => {
    e.preventDefault();
    setPanelOpen((o) => !o);
    window.christina?.setIgnoreMouseEvents(false);
  };

  const handleLiveColabSynthesize = async () => {
    if (!ttsInput.trim() || ttsBusy) return;
    setTtsBusy(true);
    try {
      if (window.christina) {
        const res = await window.christina.synthesizeColabTts({
          endpoint: colabEndpoint,
          text: ttsInput.trim(),
          speaker: ttsSpeaker,
          language: ttsLang,
        });
        if (res.ok && res.audioBase64) {
          await voiceRef.current?.playBase64Audio(res.audioBase64, res.mimeType || 'audio/wav', ttsInput.trim());
        } else {
          showTimedBubble(`Colab 实时合成离线，已切换离线语音 (${res.error || 'offline'})`, 'SYSTEM', 4500);
          await voiceRef.current?.playForExpression(petState.expression.primary);
        }
      } else {
        await voiceRef.current?.playForExpression(petState.expression.primary);
      }
    } finally {
      setTtsBusy(false);
    }
  };

  return (
    <div
      className="pet-stage"
      onPointerMove={handlePointerMove}
      onPointerDown={handlePointerDown}
      onPointerUp={handlePointerUp}
      onContextMenu={handleContextMenu}
    >
      {/* Real WebGL Live2D Canvas (native face-clipped ParamBlush/ParamTears/ParamSweat + 15-bone skeleton!) */}
      <canvas ref={canvasRef} className={`live2d-canvas ${skinFading ? 'fading' : ''}`} />

      {/* Independent Toggleable Props */}
      <div className="prop-layer">
        {PROP_CATALOG.filter((p) => petState.activeProps.includes(p.id)).map((prop) => (
          <img
            key={prop.id}
            src={prop.imageUrl}
            alt={prop.nameCn}
            className="prop-item"
            style={{
              left: `${prop.x * 100}%`,
              top: `${prop.y * 100}%`,
              width: `${prop.widthPct * 100}%`,
              zIndex: prop.zIndex,
            }}
          />
        ))}
      </div>

      {/* Anime Speech Bubble */}
      {(subtitle || bootError) && !panelOpen && (
        <div className="speech-bubble" onClick={() => voiceRef.current?.stop()}>
          <div className="speech-header">
            <span>MAKISE KURISU</span>
            <span className="speech-badge">{bootError ? 'ERROR' : speakerTag}</span>
          </div>
          <div className="speech-text">{bootError || subtitle}</div>
          {!bootError && subtitleCn && <div className="speech-sub-cn">{subtitleCn}</div>}
        </div>
      )}

      {/* Subtle status badge (hidden by default; toggleable in Settings or System Tray) */}
      {showStatusChip && (
        <div className={`status-chip ${isSpeaking ? 'visible' : ''}`}>
          {petState.coreState} · {petState.expression.primary} · {renderStats.fps} FPS
        </div>
      )}

      <div className={`quick-pills ${panelOpen ? 'visible' : ''}`}>
        <button
          className="pill-btn"
          title="打开换装、表情与语音面板 (右键)"
          onClick={() => {
            setPanelOpen((o) => !o);
            window.christina?.setIgnoreMouseEvents(false);
          }}
        >
          ⚙
        </button>
        <button
          className="pill-btn"
          title="播放当前表情语音"
          onClick={() => voiceRef.current?.playForExpression(petState.expression.primary)}
        >
          ♪
        </button>
        <button
          className="pill-btn"
          title="Amadeus 问候"
          onClick={() => voiceRef.current?.playVoiceId('evt_amadeus')}
        >
          A
        </button>
        <button
          className="pill-btn"
          title={viewMode === 'full' ? '切换半身特写（游戏立绘视角）' : '切换全身视图'}
          onClick={() => {
            const next = viewMode === 'full' ? 'bust' : 'full';
            setViewMode(next);
            engineRef.current?.setViewMode(next);
            window.christina?.saveSettings({ viewMode: next });
          }}
        >
          {viewMode === 'full' ? '半' : '全'}
        </button>
        <button
          className="pill-btn"
          title={muted ? '取消静音' : '静音'}
          onClick={() => {
            const next = !muted;
            setMuted(next);
            voiceRef.current?.setMuted(next);
            window.christina?.saveSettings({ muted: next });
          }}
        >
          {muted ? '✕' : '🔊'}
        </button>
      </div>

      {/* Main Control Panel */}
      {panelOpen && (
        <div className="control-panel" onPointerDown={(e) => e.stopPropagation()}>
          <div className="panel-header">
            <div className="panel-title">
              <span>Project CHRISTINA</span>
              <span className="nixie-tag">1.048596</span>
            </div>
            <button className="close-btn" onClick={() => setPanelOpen(false)}>
              ×
            </button>
          </div>

          <div className="panel-tabs">
            {(
              [
                ['skins', `换装(${SKIN_CATALOG.length})`],
                ['expressions', '表情&语音'],
                ['motions', '动作&道具'],
                ['agent', 'Agent&TTS'],
                ['settings', '设置'],
              ] as [PanelTab, string][]
            ).map(([id, label]) => (
              <button
                key={id}
                className={`tab-btn ${activeTab === id ? 'active' : ''}`}
                onClick={() => setActiveTab(id)}
              >
                {label}
              </button>
            ))}
          </div>

          <div className="panel-body">
            {activeTab === 'skins' && (
              <div className="skin-grid">
                {SKIN_CATALOG.map((skin) => (
                  <button
                    key={skin.id}
                    className={`skin-card ${petState.skinId === skin.id ? 'active' : ''}`}
                    onClick={() => switchSkin(skin.id, true)}
                  >
                    <img src={skin.thumbnailUrl} alt={skin.nameCn} className="skin-thumb" />
                    <div className="skin-name">{skin.nameCn}</div>
                  </button>
                ))}
              </div>
            )}

            {activeTab === 'expressions' && (
              <>
                <div className="section-label">20 种 Live2D 表情（点击联动牧濑红莉栖原声语音）</div>
                <div className="expr-grid">
                  {EXPRESSIONS.map((e) => (
                    <button
                      key={e.id}
                      className={`chip-btn ${petState.expression.primary === e.id ? 'active' : ''}`}
                      onClick={() =>
                        triggerExpression(
                          e.id,
                          secondaryExpr ? (secondaryExpr as ExpressionName) : undefined,
                          blendWeight,
                          autoVoiceOnExpr,
                        )
                      }
                    >
                      {e.labelCn}
                    </button>
                  ))}
                </div>

                <div className="section-label">表情混合（如 Thinking + Embarrassed）</div>
                <div className="row-control">
                  <span>叠加表情</span>
                  <select
                    className="input-box"
                    style={{ width: 145 }}
                    value={secondaryExpr}
                    onChange={(e) => {
                      const val = e.target.value as ExpressionName | '';
                      setSecondaryExpr(val);
                      triggerExpression(
                        petState.expression.primary,
                        val ? (val as ExpressionName) : undefined,
                        blendWeight,
                        false,
                      );
                    }}
                  >
                    <option value="">无叠加</option>
                    {EXPRESSIONS.map((e) => (
                      <option key={e.id} value={e.id}>
                        {e.id} ({e.labelCn})
                      </option>
                    ))}
                  </select>
                </div>
                <div className="row-control">
                  <span>混合权重 ({Math.round(blendWeight * 100)}%)</span>
                  <input
                    type="range"
                    min={0}
                    max={1}
                    step={0.05}
                    value={blendWeight}
                    onChange={(e) => {
                      const w = Number(e.target.value);
                      setBlendWeight(w);
                      if (secondaryExpr) {
                        triggerExpression(petState.expression.primary, secondaryExpr as ExpressionName, w, false);
                      }
                    }}
                  />
                </div>

                <div className="section-label">特殊场景日语语音（Qwen3-TTS 离线内置）</div>
                <div className="expr-grid">
                  {[
                    ['evt_startup', '启动问候', 'Smile'],
                    ['evt_amadeus', 'Amadeus 电子音', 'Neutral'],
                    ['evt_phone_call', '通话音质', 'Curious'],
                    ['evt_dr_pepper', 'ドクペ 庆祝', 'Happy'],
                    ['evt_poke_head', '摸头傲娇', 'Tsundere'],
                    ['expr_jp_classic', 'ぬるぽ→ガッ！', 'Embarrassed'],
                  ].map(([vid, lbl, ex]) => (
                    <button
                      key={vid}
                      className="chip-btn"
                      onClick={() => {
                        triggerExpression(ex as ExpressionName, undefined, 0, false);
                        voiceRef.current?.playVoiceId(vid);
                      }}
                    >
                      {lbl}
                    </button>
                  ))}
                </div>
              </>
            )}

            {activeTab === 'motions' && (
              <>
                <div className="section-label">姿态与桌面动作 ({ALL_MOTIONS.length} 种)</div>
                <div className="expr-grid">
                  {ALL_MOTIONS.map((m) => (
                    <button
                      key={m}
                      className={`chip-btn ${petState.motion === m ? 'active' : ''}`}
                      onClick={() => triggerMotion(m)}
                    >
                      {MOTION_LABELS[m] || m}
                    </button>
                  ))}
                </div>

                <div className="section-label">独立道具开关 (7 种)</div>
                <div className="expr-grid">
                  {PROP_CATALOG.map((p) => (
                    <button
                      key={p.id}
                      className={`chip-btn ${petState.activeProps.includes(p.id) ? 'active' : ''}`}
                      onClick={() => toggleProp(p.id)}
                    >
                      {p.nameCn}
                    </button>
                  ))}
                </div>
              </>
            )}

            {activeTab === 'agent' && (
              <>
                <div className="section-label">外部 Agent 本地 API (127.0.0.1)</div>
                <div className="telemetry-box">
                  HTTP: http://{apiInfo.host}:{apiInfo.port}/api/status
                  <br />
                  WS: ws://{apiInfo.host}:{apiInfo.port}/ws
                  <br />
                  Token: {apiInfo.token ? `${apiInfo.token.slice(0, 8)}...` : 'dev-mode'}
                  <br />
                  内置离线语音库: {voices.length} 条 (starrydark/Makise_Kurisu_Qwen3_TTS)
                </div>

                <div className="section-label">模拟外部 Agent 状态联动</div>
                <div className="expr-grid">
                  {(
                    [
                      ['working', '开始研究'],
                      ['thinking', '深度思考'],
                      ['completed', '任务完成'],
                      ['failed', '执行失败'],
                      ['waiting', '等待确认'],
                      ['idle', '恢复待机'],
                    ] as const
                  ).map(([st, lbl]) => (
                    <button
                      key={st}
                      className={`chip-btn ${petState.agentStatus === st ? 'active' : ''}`}
                      onClick={() => {
                        const eff = fsmRef.current.dispatch({ type: 'AGENT_EVENT', status: st });
                        if (eff.expression) exprCtrlRef.current.setExpression(eff.expression);
                        if (eff.motion) motionCtrlRef.current.setMotion(eff.motion);
                        if (eff.voiceId && autoVoiceOnExpr) voiceRef.current?.playVoiceId(eff.voiceId);
                      }}
                    >
                      {lbl}
                    </button>
                  ))}
                </div>

                <div className="section-label">Colab 实时语音合成（任意自定义台词）</div>
                <textarea
                  className="input-box"
                  rows={2}
                  value={ttsInput}
                  onChange={(e) => setTtsInput(e.target.value)}
                />
                <div className="row-control" style={{ marginTop: 6 }}>
                  <select
                    className="input-box"
                    style={{ width: '48%' }}
                    value={ttsSpeaker}
                    onChange={(e) => setTtsSpeaker(e.target.value as any)}
                  >
                    <option value="kurisu">kurisu (原声)</option>
                    <option value="amadeus">amadeus (电子音)</option>
                    <option value="phone">phone (通话音质)</option>
                  </select>
                  <select
                    className="input-box"
                    style={{ width: '48%' }}
                    value={ttsLang}
                    onChange={(e) => setTtsLang(e.target.value as any)}
                  >
                    <option value="Japanese">Japanese (原作日语)</option>
                    <option value="Chinese">Chinese</option>
                    <option value="English">English</option>
                  </select>
                </div>
                <button className="primary-btn" disabled={ttsBusy} onClick={handleLiveColabSynthesize}>
                  {ttsBusy ? 'Colab GPU 合成中...' : '实时合成并口型同步播放'}
                </button>
              </>
            )}

            {activeTab === 'settings' && (
              <>
                <div className="row-control">
                  <span>立绘构图视角</span>
                  <div style={{ display: 'flex', gap: 4 }}>
                    {([['full', '全身'], ['bust', '半身特写']] as const).map(([mode, lbl]) => (
                      <button
                        key={mode}
                        className={`chip-btn ${viewMode === mode ? 'active' : ''}`}
                        onClick={() => {
                          setViewMode(mode);
                          engineRef.current?.setViewMode(mode);
                          window.christina?.saveSettings({ viewMode: mode });
                        }}
                      >
                        {lbl}
                      </button>
                    ))}
                  </div>
                </div>
                <div className="row-control">
                  <span>Re:Boot 手臂差分</span>
                  <div style={{ display: 'flex', gap: 4 }}>
                    {([['auto', '跟随表情'], ['relaxed', '自然垂手'], ['crossed', '官方抱臂']] as const).map(([pm, lbl]) => (
                      <button
                        key={pm}
                        className={`chip-btn ${armPoseMode === pm ? 'active' : ''}`}
                        onClick={() => {
                          armPoseModeRef.current = pm;
                          setArmPoseMode(pm);
                        }}
                      >
                        {lbl}
                      </button>
                    ))}
                  </div>
                </div>
                <div className="row-control">
                  <span>桌宠缩放 ({Math.round(scale * 100)}%)</span>
                  <input
                    type="range"
                    min={0.55}
                    max={1.6}
                    step={0.05}
                    value={scale}
                    onChange={(e) => {
                      const s = Number(e.target.value);
                      setScale(s);
                      window.christina?.setWindowScale(s);
                    }}
                  />
                </div>
                <div className="row-control">
                  <span>语音音量 ({Math.round(volume * 100)}%)</span>
                  <input
                    type="range"
                    min={0}
                    max={1}
                    step={0.05}
                    value={volume}
                    onChange={(e) => {
                      const v = Number(e.target.value);
                      setVolume(v);
                      voiceRef.current?.setVolume(v);
                      window.christina?.saveSettings({ volume: v });
                    }}
                  />
                </div>
                <div className="row-control">
                  <span>帧率模式</span>
                  <div style={{ display: 'flex', gap: 4 }}>
                    {([60, 30, 15] as const).map((fps) => (
                      <button
                        key={fps}
                        className={`chip-btn ${fpsMode === fps ? 'active' : ''}`}
                        onClick={() => {
                          setFpsMode(fps);
                          engineRef.current?.setTargetFps(fps);
                          window.christina?.saveSettings({ fpsMode: fps });
                        }}
                      >
                        {fps}fps
                      </button>
                    ))}
                  </div>
                </div>
                <label className="row-control">
                  <span>切换表情时自动播放红莉栖语音</span>
                  <input
                    type="checkbox"
                    checked={autoVoiceOnExpr}
                    onChange={(e) => {
                      setAutoVoiceOnExpr(e.target.checked);
                      window.christina?.saveSettings({ autoVoiceOnExpression: e.target.checked });
                    }}
                  />
                </label>
                <label className="row-control">
                  <span>显示左下角状态条 (动作/表情/帧率)</span>
                  <input
                    type="checkbox"
                    checked={showStatusChip}
                    onChange={(e) => {
                      setShowStatusChip(e.target.checked);
                      window.christina?.saveSettings({ showStatusChip: e.target.checked });
                    }}
                  />
                </label>
                <label className="row-control">
                  <span>始终置顶</span>
                  <input
                    type="checkbox"
                    checked={alwaysOnTop}
                    onChange={(e) => {
                      setAlwaysOnTop(e.target.checked);
                      window.christina?.setAlwaysOnTop(e.target.checked);
                    }}
                  />
                </label>
                <label className="row-control">
                  <span>锁定点击穿透 (Cmd/Ctrl+Shift+L)</span>
                  <input
                    type="checkbox"
                    checked={clickThroughLocked}
                    onChange={(e) => {
                      setClickThroughLocked(e.target.checked);
                      window.christina?.saveSettings({ clickThroughLocked: e.target.checked });
                      window.christina?.setIgnoreMouseEvents(e.target.checked);
                    }}
                  />
                </label>
                <label className="row-control">
                  <span>开机自动启动</span>
                  <input
                    type="checkbox"
                    checked={openAtLogin}
                    onChange={(e) => {
                      setOpenAtLogin(e.target.checked);
                      window.christina?.setOpenAtLogin(e.target.checked);
                    }}
                  />
                </label>

                <div className="section-label">运行时性能遥测 (WebGL + WASM Live2D)</div>
                <div className="telemetry-box">
                  实测 FPS: {renderStats.fps} | ArtMesh: {renderStats.meshCount} | 参数: {renderStats.parameterCount}
                  <br />
                  当前皮肤: {petState.skinId} | 换装次数: {renderStats.skinSwitchCount} ({renderStats.lastSwitchMs}ms)
                  <br />
                  快捷键: Cmd/Ctrl+Shift+H 隐藏 | Cmd/Ctrl+Shift+L 穿透锁
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

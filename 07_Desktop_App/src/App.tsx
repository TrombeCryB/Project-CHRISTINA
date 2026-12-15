import React, { useEffect, useRef, useState, useCallback } from 'react';
import { Live2DEngine } from './engine/live2dRenderer';
import { EXPRESSIONS, EXPRESSION_MAP, ExpressionController, type ExpressionName } from './engine/expressionSystem';
import { MotionController } from './engine/motionSystem';
import { PetStateMachine, type PetStateSnapshot } from './engine/stateMachine';
import { VoiceEngine, type VoiceEntry } from './engine/voiceEngine';
import { SKIN_CATALOG, SKIN_MAP, PROP_CATALOG, ALL_MOTIONS, type PropId } from './engine/skinsCatalog';
import {
  API_PRESETS,
  DEFAULT_AI_UI_CFG,
  type AiBrainUiConfig,
  normalizeAiConfig,
  updateAiConfig,
  selectAiProfile,
  createAiProfile,
  duplicateAiProfile,
  renameAiProfile,
  deleteAiProfile,
  formatProfileHost,
} from './engine/aiProfiles';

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
  const [draftScale, setDraftScale] = useState(1.0);
  const [viewMode, setViewMode] = useState<'full' | 'bust'>('full');
  const [showStatusChip, setShowStatusChip] = useState(false);
  const [showQuickPills, setShowQuickPills] = useState(true);
  const [armPoseMode, setArmPoseMode] = useState<'auto' | 'relaxed' | 'crossed'>('auto');
  const armPoseModeRef = useRef<'auto' | 'relaxed' | 'crossed'>('auto');
  armPoseModeRef.current = armPoseMode;
  const [alwaysOnTop, setAlwaysOnTop] = useState(true);
  const [clickThroughLocked, setClickThroughLocked] = useState(false);
  const [muted, setMuted] = useState(false);
  const [volume, setVolume] = useState(0.88);
  const [bubbleOpacity, setBubbleOpacity] = useState(0.82);
  const [fpsMode, setFpsMode] = useState<60 | 30 | 15>(60);
  const [openAtLogin, setOpenAtLogin] = useState(false);
  const [autoVoiceOnExpr, setAutoVoiceOnExpr] = useState(true);
  const [colabEndpoint, setColabEndpoint] = useState('https://aadcae2b3627ebd152.gradio.live');

  // Optional Amadeus AI Brain & 3-Tier TTS state
  const [aiCfg, setAiCfg] = useState<AiBrainUiConfig>(() => normalizeAiConfig(DEFAULT_AI_UI_CFG));
  const aiCfgRef = useRef<AiBrainUiConfig>(aiCfg);
  aiCfgRef.current = aiCfg;
  const [aiChatInput, setAiChatInput] = useState('');
  const [aiBusy, setAiBusy] = useState(false);
  const [aiTesting, setAiTesting] = useState(false);
  const [aiStatusMsg, setAiStatusMsg] = useState('');
  const [aiRuntime, setAiRuntime] = useState<{ llamaRunning: boolean; localTtsRunning: boolean }>({
    llamaRunning: false,
    localTtsRunning: false,
  });
  const [telemetryPreview, setTelemetryPreview] = useState<string>('');
  const [dialogueHistory, setDialogueHistory] = useState<any[]>([]);
  const [historyStats, setHistoryStats] = useState({ total: 0, starred: 0, unvoiced: 0, observeCount: 0 });
  const [historyFilter, setHistoryFilter] = useState<'all' | 'observe' | 'starred' | 'unvoiced'>('all');
  const [editingHistoryId, setEditingHistoryId] = useState<string>('');
  const [editJpDraft, setEditJpDraft] = useState('');
  const [editCnDraft, setEditCnDraft] = useState('');
  const [customVoiceCount, setCustomVoiceCount] = useState(0);

  // Expression blending & voice library filter state
  const [secondaryExpr, setSecondaryExpr] = useState<ExpressionName | ''>('');
  const [blendWeight, setBlendWeight] = useState(0.45);
  const [voiceFilter, setVoiceFilter] = useState<string>('all');

  // Live Colab TTS input box (defaults to authentic Japanese Makise Kurisu)
  const [ttsInput, setTtsInput] = useState('仮説を立てたなら、まずは検証しなさい。話はそれからよ。');
  const [ttsSpeaker, setTtsSpeaker] = useState<'kurisu' | 'amadeus' | 'phone'>('kurisu');
  const [ttsLang, setTtsLang] = useState<'Japanese' | 'Chinese' | 'English'>('Japanese');
  const [ttsBusy, setTtsBusy] = useState(false);

  // Telemetry
  const [renderStats, setRenderStats] = useState({ fps: 60, meshCount: 0, parameterCount: 0, skinSwitchCount: 0, lastSwitchMs: 0 });
  const [bootError, setBootError] = useState('');

  // Pointer drag state (character drag + control panel top-bar drag)
  const dragRef = useRef<{ active: boolean; moved: boolean; lastX: number; lastY: number }>({
    active: false, moved: false, lastX: 0, lastY: 0,
  });
  const panelDragRef = useRef<{ active: boolean; pointerId: number }>({
    active: false, pointerId: -1,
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

  const commitScale = useCallback((nextScale: number) => {
    const clamped = Math.round(Math.max(0.55, Math.min(1.6, nextScale)) * 100) / 100;
    setScale(clamped);
    setDraftScale(clamped);
    window.christina?.setWindowScale(clamped);
  }, []);

  const persistAiCfg = useCallback((updater: (prev: AiBrainUiConfig) => AiBrainUiConfig) => {
    setAiCfg((prev) => {
      const next = updater(prev);
      aiCfgRef.current = next;
      window.christina?.saveSettings({ aiBrain: next });
      return next;
    });
  }, []);

  const patchAiCfg = useCallback(
    (patch: Partial<AiBrainUiConfig>) => {
      persistAiCfg((prev) => updateAiConfig(prev, patch));
    },
    [persistAiCfg],
  );

  const handleSelectAiProfile = useCallback(
    (profileId: string) => {
      persistAiCfg((prev) => selectAiProfile(prev, profileId));
      setAiStatusMsg('已切换当前启用的模型配置');
    },
    [persistAiCfg],
  );

  const handleAddAiProfile = useCallback(() => {
    persistAiCfg((prev) => createAiProfile(prev));
    setAiStatusMsg('已新增一套模型配置，请填写接口地址与模型名');
  }, [persistAiCfg]);

  const handleDuplicateAiProfile = useCallback(() => {
    persistAiCfg((prev) => duplicateAiProfile(prev, prev.activeProfileId));
    setAiStatusMsg('已复制当前配置（保留地址与 Key，可直接修改模型名）');
  }, [persistAiCfg]);

  const handleRenameActiveProfile = useCallback(
    (name: string) => {
      persistAiCfg((prev) => renameAiProfile(prev, prev.activeProfileId, name));
    },
    [persistAiCfg],
  );

  const handleDeleteAiProfile = useCallback(
    (profileId: string) => {
      persistAiCfg((prev) => deleteAiProfile(prev, profileId));
      setAiStatusMsg('已删除该模型配置');
    },
    [persistAiCfg],
  );

  const handleTestAiConnection = useCallback(async () => {
    if (aiTesting || aiBusy || !window.christina?.testAiConnection) return;
    setAiTesting(true);
    setAiStatusMsg('正在验证当前模型配置连接...');
    try {
      const res = await window.christina.testAiConnection(aiCfgRef.current as unknown as Record<string, unknown>);
      if (res?.ok) {
        const sec = (res.latencyMs / 1000).toFixed(1);
        const snippet = res.replyCn || res.replyJp || 'OK';
        setAiStatusMsg(`✓ 连接成功 (${sec}s) · ${res.model} · 「${snippet.slice(0, 32)}」`);
      } else {
        setAiStatusMsg(`✗ 连接失败：${res?.error || '未知错误'}`);
      }
    } catch (e: any) {
      setAiStatusMsg(`✗ 测试异常：${e?.message || String(e)}`);
    } finally {
      setAiTesting(false);
    }
  }, [aiTesting, aiBusy]);

  const refreshAiRuntime = useCallback(async () => {
    const rt = await window.christina?.getAiRuntimeStatus?.().catch(() => null);
    if (rt) setAiRuntime(rt);
  }, []);

  const refreshDialogueHistory = useCallback(async () => {
    const res = await window.christina?.listDialogueHistory?.(200).catch(() => null);
    if (res) {
      setDialogueHistory(res.entries || []);
      if (res.stats) setHistoryStats(res.stats);
    }
  }, []);

  const syncCustomVoicePack = useCallback(async (dir?: string) => {
    if (!window.christina?.loadCustomVoicePack) return null;
    const res = await window.christina.loadCustomVoicePack(dir).catch(() => null);
    if (res?.ok && Array.isArray(res.entries) && voiceRef.current) {
      voiceRef.current.registerCustomVoices(res.entries as VoiceEntry[], (vid) =>
        window.christina!.readCustomVoiceAudio(vid),
      );
      setCustomVoiceCount(res.entries.length);
      setVoices(voiceRef.current.getVoices());
    }
    return res;
  }, []);

  const handleAiInteract = useCallback(
    async (userMessage?: string, silentObserve = false) => {
      if (aiBusy || !window.christina?.runAiChat) return;
      const cfg = aiCfgRef.current;
      const trimmed = (userMessage ?? '').trim();
      if (!trimmed && !cfg.allowScreenVision && !cfg.allowSystemTelemetry) {
        setAiStatusMsg('请先输入对话内容，或至少勾选一项屏幕/电脑状态授权。');
        return;
      }
      setAiBusy(true);
      if (!silentObserve) setAiStatusMsg('牧濑红莉栖正在分析回复...');
      try {
        const res = await window.christina.runAiChat({
          userMessage: trimmed || undefined,
          requestScreen: cfg.allowScreenVision,
          requestTelemetry: cfg.allowSystemTelemetry,
          source: trimmed ? 'chat' : (silentObserve ? 'auto_observe' : 'manual_observe'),
          cfgOverride: cfg as unknown as Record<string, unknown>,
        });
        if (!res?.ok) {
          const errText = res?.error || 'AI 请求失败';
          setAiStatusMsg(`连接失败：${errText}`);
          if (!silentObserve) {
            showTimedBubble(
              'システム応答エラー。……API URL かローカルモデルの起動状態を確認しなさい。',
              'AMADEUS',
              5200,
              `连接失败：${errText}`,
            );
          }
          return;
        }
        const expr = (res.expression in EXPRESSION_MAP ? res.expression : 'Neutral') as ExpressionName;
        exprCtrlRef.current.setExpression({ primary: expr });
        if (typeof res.motion === 'string' && ALL_MOTIONS.includes(res.motion)) {
          motionCtrlRef.current.setMotion(res.motion);
        }
        if (res.audioBase64) {
          await voiceRef.current?.playBase64Audio(
            res.audioBase64,
            res.mimeType || 'audio/wav',
            res.replyJp || res.replyCn || '',
            res.replyCn || '',
            res.ttsUsed === 'local_kurisu_weights' ? 'KURISU AI' : 'AMADEUS',
          );
        } else if (res.selectedVoiceId && res.voiceMatchedExact) {
          const exactPlayed = await voiceRef.current?.playVoiceId(
            res.selectedVoiceId,
            res.replyJp || '',
            res.replyCn || '',
          );
          if (!exactPlayed) {
            const played = await voiceRef.current?.playBySituation(
              res.fallbackVoiceTag || 'curious',
              expr,
              res.replyJp || '',
              res.replyCn || '',
            );
            if (!played) {
              showTimedBubble(res.replyJp || res.replyCn || '……', 'AMADEUS', 6000, res.replyCn || '');
            }
          }
        } else {
          const played = await voiceRef.current?.playBySituation(
            res.fallbackVoiceTag || 'curious',
            expr,
            res.replyJp || '',
            res.replyCn || '',
          );
          if (!played) {
            showTimedBubble(res.replyJp || res.replyCn || '……', 'AMADEUS', 6000, res.replyCn || '');
          }
        }
        const modeTag = res.voiceMatchedExact
          ? `音字一致原声 (${res.selectedVoiceId})`
          : res.ttsUsed === 'local_kurisu_weights'
            ? '本地红莉栖AI语音'
            : res.ttsUsed === 'colab_gradio'
              ? 'Colab实时语音'
              : '新台词(已记入语料) · 情景原声';
        setAiStatusMsg(
          `已回复 [${expr}] · 语音: ${modeTag}${res.usedScreenVision ? ' · 含屏幕视觉' : ''}`,
        );
        if (trimmed) setAiChatInput('');
        refreshDialogueHistory();
      } catch (e: any) {
        setAiStatusMsg(`调用异常：${e?.message || String(e)}`);
      } finally {
        setAiBusy(false);
      }
    },
    [aiBusy, showTimedBubble, refreshDialogueHistory],
  );

  // Automatic periodic observer loop (ONLY runs when user explicitly enables auto-observe + grants screen/telemetry permission)
  useEffect(() => {
    if (!aiCfg.enabled || (!aiCfg.allowScreenVision && !aiCfg.allowSystemTelemetry)) return;
    const ms = Math.max(15, Math.min(600, Number(aiCfg.autoObserveIntervalSec) || 45)) * 1000;
    const id = window.setInterval(() => {
      handleAiInteract(undefined, true);
    }, ms);
    return () => window.clearInterval(id);
  }, [
    aiCfg.enabled,
    aiCfg.allowScreenVision,
    aiCfg.allowSystemTelemetry,
    aiCfg.autoObserveIntervalSec,
    handleAiInteract,
  ]);

  useEffect(() => {
    if (panelOpen && activeTab === 'agent') {
      refreshAiRuntime();
      refreshDialogueHistory();
    }
  }, [panelOpen, activeTab, refreshAiRuntime, refreshDialogueHistory]);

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
      if (speakReaction && autoVoiceRef.current) {
        if (skin.id.includes('LabCoat')) {
          exprCtrlRef.current.setExpression({ primary: 'Smile' });
          voiceRef.current?.playVoiceId('sg09_052'); // Official 2009: やっぱり落ち着くなー、白衣
        } else if (eff.voiceId) {
          voiceRef.current?.playVoiceId(eff.voiceId);
        }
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
        voiceRef.current?.playForExpression(primary);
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
      if (bubbleTimerRef.current) {
        window.clearTimeout(bubbleTimerRef.current);
        bubbleTimerRef.current = null;
      }
      if (vs.speaking) {
        fsmRef.current.dispatch({ type: 'SPEAK_START' });
        if (vs.subtitle) {
          setSubtitle(vs.subtitle);
          setSubtitleCn(vs.subtitleCn || '');
          setSpeakerTag((vs.speaker || 'kurisu').toUpperCase());
        }
      } else {
        // Close speech bubble simultaneously with voice playback end
        fsmRef.current.dispatch({ type: 'SPEAK_END' });
        setSubtitle('');
        setSubtitleCn('');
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
      await syncCustomVoicePack();

      let initSkin = 'Skin_08_Reboot_Default';
      if (saved) {
        if (typeof saved.skinId === 'string' && SKIN_MAP[saved.skinId]) initSkin = saved.skinId;
        if (typeof saved.scale === 'number') {
          setScale(saved.scale);
          setDraftScale(saved.scale);
        }
        if (saved.viewMode === 'full' || saved.viewMode === 'bust') {
          setViewMode(saved.viewMode);
          engine.setViewMode(saved.viewMode);
        }
        if (typeof saved.showStatusChip === 'boolean') setShowStatusChip(saved.showStatusChip);
        if (typeof saved.showQuickPills === 'boolean') setShowQuickPills(saved.showQuickPills);
        if (saved.aiBrain && typeof saved.aiBrain === 'object') {
          const mergedAi = normalizeAiConfig(saved.aiBrain as Partial<AiBrainUiConfig>);
          setAiCfg(mergedAi);
          aiCfgRef.current = mergedAi;
        }
        if (typeof saved.alwaysOnTop === 'boolean') setAlwaysOnTop(saved.alwaysOnTop);
        if (typeof saved.clickThroughLocked === 'boolean') setClickThroughLocked(saved.clickThroughLocked);
        if (typeof saved.muted === 'boolean') { setMuted(saved.muted); voice.setMuted(saved.muted); }
        if (typeof saved.volume === 'number') { setVolume(saved.volume); voice.setVolume(saved.volume); }
        if (typeof saved.bubbleOpacity === 'number' && Number.isFinite(saved.bubbleOpacity)) {
          setBubbleOpacity(Math.max(0.15, Math.min(1, saved.bubbleOpacity)));
        }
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
    const unsubQuickPills = window.christina?.onQuickPillsChanged?.((visible) => setShowQuickPills(visible));
    const unsubBubbleDismiss = window.christina?.onBubbleDismissed?.(() => {
      voiceRef.current?.stop();
      if (bubbleTimerRef.current) {
        window.clearTimeout(bubbleTimerRef.current);
        bubbleTimerRef.current = null;
      }
      setSubtitle('');
      setSubtitleCn('');
    });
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
          voiceRef.current?.playVoiceId(payload.voiceId, payload.text, '', String(payload.title || 'AMADEUS')).then((played) => {
            if (!played) showTimedBubble(payload.text as string, String(payload.title || 'AMADEUS'), 6500);
          });
        } else {
          showTimedBubble(payload.text, String(payload.title || 'AMADEUS'), 6500);
        }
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
      setShowQuickPills: (visible: boolean) => setShowQuickPills(visible),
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
      unsubQuickPills?.();
      unsubBubbleDismiss?.();
      unsubAgent?.();
      window.christina?.updateBubble?.({ visible: false, text: '' });
      voice.stop();
      engine.dispose();
    };
  }, [switchSkin, triggerExpression, triggerMotion, toggleProp, handleSpeak, showTimedBubble, syncCustomVoicePack]);

  // Sync detached Electron floating speech bubble window (floats snugly ABOVE/BESIDE Kurisu's head — never covers her face!)
  useEffect(() => {
    const text = bootError || subtitle;
    window.christina?.updateBubble?.({
      visible: Boolean(text && !panelOpen),
      text,
      textCn: bootError ? '' : subtitleCn,
      tag: bootError ? 'ERROR' : speakerTag,
      isError: Boolean(bootError),
      viewMode,
      bgOpacity: bubbleOpacity,
    });
  }, [subtitle, subtitleCn, speakerTag, bootError, panelOpen, viewMode, bubbleOpacity]);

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
    if (eff.motion) motionCtrlRef.current.setMotion(eff.motion);
    if (autoVoiceOnExpr) {
      if (eff.voiceId === 'evt_poke_spam') {
        if (eff.expression) exprCtrlRef.current.setExpression(eff.expression);
        voiceRef.current?.playVoiceId('evt_poke_spam');
      } else {
        const cats = hit === 'head' ? ['nickname', 'tsundere', 'shy'] : ['daily', 'tsundere', 'science', 'iconic'];
        voiceRef.current?.playRandomOfficial(cats).then((played) => {
          if (played && played.expression in EXPRESSION_MAP) {
            exprCtrlRef.current.setExpression({ primary: played.expression as ExpressionName });
          } else if (eff.expression) {
            exprCtrlRef.current.setExpression(eff.expression);
          }
        });
      }
    } else if (eff.expression) {
      exprCtrlRef.current.setExpression(eff.expression);
    }
  };

  const handlePanelHeaderPointerDown = (e: React.PointerEvent<HTMLDivElement>) => {
    if (e.button !== 0) return;
    const target = e.target as HTMLElement;
    if (target.closest('button, input, select, textarea, a')) return;
    e.stopPropagation();
    panelDragRef.current = { active: true, pointerId: e.pointerId };
    window.christina?.setIgnoreMouseEvents(false);
    window.christina?.startDrag?.();
    try {
      e.currentTarget.setPointerCapture(e.pointerId);
    } catch {}
  };

  const handlePanelHeaderPointerMove = (e: React.PointerEvent<HTMLDivElement>) => {
    if (!panelDragRef.current.active) return;
    e.stopPropagation();
    window.christina?.moveDrag?.();
  };

  const handlePanelHeaderPointerEnd = (e: React.PointerEvent<HTMLDivElement>) => {
    if (!panelDragRef.current.active) return;
    e.stopPropagation();
    panelDragRef.current.active = false;
    panelDragRef.current.pointerId = -1;
    window.christina?.endDrag?.();
    try {
      e.currentTarget.releasePointerCapture(e.pointerId);
    } catch {}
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

      {/* In-window Speech Bubble (only used in browser fallback when detached Electron bubble window is unavailable; anchored at bottom so it never covers Kurisu's head) */}
      {!window.christina?.updateBubble && (subtitle || bootError) && !panelOpen && (
        <div
          className="speech-bubble"
          style={{ background: `rgba(16, 17, 24, ${bubbleOpacity.toFixed(2)})` }}
          onClick={() => {
            voiceRef.current?.stop();
            if (bubbleTimerRef.current) {
              window.clearTimeout(bubbleTimerRef.current);
              bubbleTimerRef.current = null;
            }
            setSubtitle('');
            setSubtitleCn('');
          }}
        >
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

      {showQuickPills && (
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
            title="随机播放 2009 原版今井麻美语音"
            onClick={() => {
              voiceRef.current?.playRandomOfficial().then((played) => {
                if (played && played.expression in EXPRESSION_MAP) {
                  exprCtrlRef.current.setExpression({ primary: played.expression as ExpressionName });
                }
              });
            }}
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
      )}

      {/* Main Control Panel */}
      {panelOpen && (
        <div className="control-panel" onPointerDown={(e) => e.stopPropagation()}>
          <div
            className="panel-header"
            title="按住顶部标题栏可拖动窗口"
            onPointerDown={handlePanelHeaderPointerDown}
            onPointerMove={handlePanelHeaderPointerMove}
            onPointerUp={handlePanelHeaderPointerEnd}
            onPointerCancel={handlePanelHeaderPointerEnd}
            onLostPointerCapture={handlePanelHeaderPointerEnd}
          >
            <div className="panel-title">
              <span className="panel-drag-grip" aria-hidden="true">⋮⋮</span>
              <span>Project CHRISTINA</span>
              <span className="nixie-tag">1.048596</span>
            </div>
            <button
              className="close-btn"
              onPointerDown={(e) => e.stopPropagation()}
              onClick={() => setPanelOpen(false)}
            >
              ×
            </button>
          </div>

          <div className="panel-tabs">
            {(
              [
                ['skins', `换装(${SKIN_CATALOG.length})`],
                ['expressions', '表情&语音'],
                ['motions', '动作&道具'],
                ['agent', 'AI大脑&TTS'],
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

                <div className="section-label">快捷情景语音（2009原版 + AI专属）</div>
                <div className="expr-grid">
                  {[
                    ['expr_jp_classic', 'ぬるぽ→ガッ！', 'Embarrassed'],
                    ['sg09_001', '谁是克里斯蒂娜', 'Angry'],
                    ['sg09_005', '谁是傲娇啊！', 'Tsundere'],
                    ['sg09_052', '白大褂最安心', 'Smile'],
                    ['sg09_051', '欢迎回来', 'Smile'],
                    ['evt_amadeus', 'Amadeus 电子音', 'Neutral'],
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

                <div className="section-label">
                  语音库 ({voices.filter((v) => v.source === '2009_original').length} 条 2009 原版 + {voices.filter((v) => v.source !== '2009_original').length} 条 AI 专属)
                </div>
                <div className="voice-filter-row">
                  {(
                    [
                      ['all', `全部(${voices.length})`],
                      ['2009', '2009原版'],
                      ['nickname', '称呼反击'],
                      ['tsundere', '傲娇吐槽'],
                      ['shy', '害羞心动'],
                      ['daily', '日常关心'],
                      ['science', '科学名台词'],
                      ['ai', 'AI专属'],
                    ] as const
                  ).map(([fk, fl]) => (
                    <button
                      key={fk}
                      className={`chip-btn ${voiceFilter === fk ? 'active' : ''}`}
                      onClick={() => setVoiceFilter(fk)}
                    >
                      {fl}
                    </button>
                  ))}
                </div>
                <div className="voice-list">
                  {voices
                    .filter((v) => {
                      if (voiceFilter === 'all') return true;
                      if (voiceFilter === '2009') return v.source === '2009_original';
                      if (voiceFilter === 'ai') return v.source !== '2009_original';
                      if (voiceFilter === 'science') return v.category === 'science' || v.category === 'iconic' || v.category === 'expression';
                      return v.category === voiceFilter;
                    })
                    .map((v) => (
                      <button
                        key={v.id}
                        className="voice-row"
                        onClick={() => {
                          if (v.expression in EXPRESSION_MAP) {
                            triggerExpression(v.expression as ExpressionName, undefined, 0, false);
                          }
                          voiceRef.current?.playVoiceId(v.id);
                        }}
                      >
                        <div className="voice-row-top">
                          <span className={`voice-src-tag ${v.source === '2009_original' ? 'orig' : 'ai'}`}>
                            {v.sourceTag || (v.source === '2009_original' ? '2009原版' : 'AI专属')}
                          </span>
                          <span className="voice-row-jp">{v.subtitle}</span>
                        </div>
                        {v.subtitleCn && <div className="voice-row-cn">{v.subtitleCn}</div>}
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
                <div className="section-label">Amadeus AI 大脑对话与屏幕/状态感知（可选扩展）</div>
                <div className="ai-card">
                  <textarea
                    className="input-box"
                    rows={2}
                    placeholder="对牧濑红莉栖说点什么，或勾选下方授权后点击「看一眼屏幕/状态」..."
                    value={aiChatInput}
                    onChange={(e) => setAiChatInput(e.target.value)}
                  />
                  <div className="ai-btn-row">
                    <button
                      className="primary-btn"
                      style={{ marginTop: 0 }}
                      disabled={aiBusy}
                      onClick={() => handleAiInteract(aiChatInput, false)}
                    >
                      {aiBusy ? '红莉栖思考中...' : '发送给红莉栖'}
                    </button>
                    <button
                      className="chip-btn"
                      disabled={aiBusy || (!aiCfg.allowScreenVision && !aiCfg.allowSystemTelemetry)}
                      title="需先勾选下方屏幕画面或电脑状态授权"
                      onClick={() => handleAiInteract(undefined, false)}
                    >
                      看一眼屏幕/状态
                    </button>
                  </div>
                  {aiStatusMsg && <div className="ai-path-hint">{aiStatusMsg}</div>}
                </div>

                <div className="section-label">1. 大语言模型 / 本地视觉模型（已保存 {aiCfg.profiles.length} 套 · 点击切换）</div>
                <div className="ai-card">
                  <div className="ai-profile-toolbar">
                    <button className="chip-btn active" onClick={handleAddAiProfile}>
                      + 新增配置
                    </button>
                    <button className="chip-btn" onClick={handleDuplicateAiProfile} title="复制当前地址与 Key 以便切换同网关下的其他模型">
                      复制当前
                    </button>
                    <button
                      className="chip-btn"
                      disabled={aiTesting || aiBusy}
                      onClick={handleTestAiConnection}
                    >
                      {aiTesting ? '测试中...' : '测试连接'}
                    </button>
                  </div>

                  <div className="ai-profile-list">
                    {aiCfg.profiles.map((prof) => {
                      const isActive = prof.id === aiCfg.activeProfileId;
                      const meta =
                        prof.providerMode === 'local_gguf'
                          ? `本地 GGUF · ${prof.modelName || '未命名'}`
                          : `${prof.modelName || '未填模型'} · ${formatProfileHost(prof.apiBaseUrl)}`;
                      return (
                        <button
                          key={prof.id}
                          className={`ai-profile-item ${isActive ? 'active' : ''}`}
                          onClick={() => handleSelectAiProfile(prof.id)}
                        >
                          <div className="ai-profile-row">
                            <span className="ai-profile-name">
                              <span className={`ai-status-dot ${isActive ? 'on' : ''}`} />
                              {prof.name.trim() || '未命名配置'}
                            </span>
                            {isActive && <span className="ai-profile-badge">启用中</span>}
                          </div>
                          <div className="ai-profile-meta">{meta}</div>
                        </button>
                      );
                    })}
                  </div>

                  {(() => {
                    const activeProf =
                      aiCfg.profiles.find((p) => p.id === aiCfg.activeProfileId) || aiCfg.profiles[0];
                    return (
                      <div className="ai-profile-editor">
                        <div className="ai-profile-name-row">
                          <input
                            className="input-box"
                            placeholder="配置名称 (如 DeepSeek V4 Flash 1017)"
                            value={activeProf?.name ?? ''}
                            onChange={(e) => handleRenameActiveProfile(e.target.value)}
                          />
                          {aiCfg.profiles.length > 1 && activeProf && (
                            <button
                              className="chip-btn ai-delete-btn"
                              title="删除当前选中的模型配置"
                              onClick={() => handleDeleteAiProfile(activeProf.id)}
                            >
                              删除
                            </button>
                          )}
                        </div>

                        <div className="ai-btn-row" style={{ marginTop: 6, marginBottom: 6 }}>
                          <button
                            className={`chip-btn ${aiCfg.providerMode === 'openai_compat' ? 'active' : ''}`}
                            onClick={() => patchAiCfg({ providerMode: 'openai_compat' })}
                          >
                            API / Ollama / LM Studio
                          </button>
                          <button
                            className={`chip-btn ${aiCfg.providerMode === 'local_gguf' ? 'active' : ''}`}
                            onClick={() => patchAiCfg({ providerMode: 'local_gguf' })}
                          >
                            本地 GGUF 模型导入
                          </button>
                        </div>

                        {aiCfg.providerMode === 'openai_compat' ? (
                          <>
                            <div className="ai-preset-caption">快速填入当前配置预设（不影响其他已保存配置）：</div>
                            <div className="voice-filter-row">
                              {API_PRESETS.map((p) => (
                                <button
                                  key={p.label}
                                  className="chip-btn"
                                  onClick={() => patchAiCfg({ apiBaseUrl: p.url, modelName: p.model })}
                                >
                                  {p.label}
                                </button>
                              ))}
                            </div>
                            <input
                              className="input-box"
                              style={{ marginBottom: 5 }}
                              placeholder="OpenAI 兼容 Base URL (如 http://127.0.0.1:11434/v1)"
                              value={aiCfg.apiBaseUrl}
                              onChange={(e) => patchAiCfg({ apiBaseUrl: e.target.value })}
                            />
                            <div className="ai-btn-row" style={{ marginTop: 0 }}>
                              <input
                                className="input-box"
                                placeholder="模型名 (如 deepseek-v4-1-flash-261017)"
                                value={aiCfg.modelName}
                                onChange={(e) => patchAiCfg({ modelName: e.target.value })}
                              />
                              <input
                                className="input-box"
                                type="password"
                                placeholder="API Key (本地可空)"
                                value={aiCfg.apiKey}
                                onChange={(e) => patchAiCfg({ apiKey: e.target.value })}
                              />
                            </div>
                          </>
                        ) : (
                          <>
                            <div className="ai-btn-row" style={{ marginTop: 0 }}>
                              <button
                                className="chip-btn"
                                onClick={async () => {
                                  const fp = await window.christina?.pickFile({
                                    title: '选择本地 GGUF 模型文件',
                                    filters: [{ name: 'GGUF Models', extensions: ['gguf'] }],
                                  });
                                  if (fp) patchAiCfg({ localModelPath: fp });
                                }}
                              >
                                导入模型 (.gguf)
                              </button>
                              <button
                                className="chip-btn"
                                onClick={async () => {
                                  const fp = await window.christina?.pickFile({
                                    title: '选择视觉投影文件 (.mmproj.gguf，可选)',
                                    filters: [{ name: 'MMProj GGUF', extensions: ['gguf'] }],
                                  });
                                  if (fp) patchAiCfg({ localMmprojPath: fp });
                                }}
                              >
                                导入视觉 (.mmproj)
                              </button>
                            </div>
                            <div className="ai-path-hint">
                              主模型: {aiCfg.localModelPath || '未选择'}
                              <br />
                              视觉投影: {aiCfg.localMmprojPath || '未选择（可选，导入后支持看屏幕）'}
                            </div>
                            <input
                              className="input-box"
                              style={{ marginTop: 5 }}
                              placeholder="llama-server 可执行路径（留空将自动从 PATH/Homebrew 查找）"
                              value={aiCfg.llamaServerPath}
                              onChange={(e) => patchAiCfg({ llamaServerPath: e.target.value })}
                            />
                            <div className="ai-btn-row">
                              <button
                                className="chip-btn active"
                                onClick={async () => {
                                  setAiStatusMsg('正在启动本地 llama-server ...');
                                  const r = await window.christina?.startLocalLlama(aiCfg as unknown as Record<string, unknown>);
                                  await refreshAiRuntime();
                                  setAiStatusMsg(r?.ok ? `本地模型已就绪: ${r.endpoint}` : `启动失败: ${r?.error}`);
                                }}
                              >
                                <span className={`ai-status-dot ${aiRuntime.llamaRunning ? 'on' : ''}`} />
                                {aiRuntime.llamaRunning ? '本地模型运行中' : '启动本地模型'}
                              </button>
                              <button
                                className="chip-btn"
                                onClick={async () => {
                                  await window.christina?.stopLocalLlama();
                                  await refreshAiRuntime();
                                  setAiStatusMsg('已停止本地 llama-server');
                                }}
                              >
                                停止
                              </button>
                            </div>
                            <div className="ai-spec-note">
                              配置要求（可选）：本地运行 7B Q4 文本/视觉模型建议 ≥8GB NVIDIA VRAM 或 ≥16GB Apple Silicon 统一内存（M1/M2/M3/M4 Max 支持 Metal 全 GPU 加速），需安装 llama.cpp (<code>llama-server</code>)。
                            </div>
                          </>
                        )}
                      </div>
                    );
                  })()}
                </div>

                <div className="section-label">2. 隐私与感知授权（默认全部关闭）</div>
                <label className="row-control">
                  <span>授权观看我的屏幕画面 (仅本地发送给所选模型)</span>
                  <input
                    type="checkbox"
                    checked={aiCfg.allowScreenVision}
                    onChange={(e) => patchAiCfg({ allowScreenVision: e.target.checked })}
                  />
                </label>
                <label className="row-control">
                  <span>授权读取电脑状态 (前台应用/CPU/内存/空闲)</span>
                  <input
                    type="checkbox"
                    checked={aiCfg.allowSystemTelemetry}
                    onChange={(e) => patchAiCfg({ allowSystemTelemetry: e.target.checked })}
                  />
                </label>
                <label className="row-control">
                  <span>开启定时自动观察反馈 (每 {aiCfg.autoObserveIntervalSec}s)</span>
                  <input
                    type="checkbox"
                    checked={aiCfg.enabled}
                    onChange={(e) => patchAiCfg({ enabled: e.target.checked })}
                  />
                </label>
                {aiCfg.enabled && (
                  <div className="row-control">
                    <span>观察频率 ({aiCfg.autoObserveIntervalSec} 秒)</span>
                    <input
                      type="range"
                      min={15}
                      max={300}
                      step={15}
                      value={aiCfg.autoObserveIntervalSec}
                      onChange={(e) => patchAiCfg({ autoObserveIntervalSec: Number(e.target.value) })}
                    />
                  </div>
                )}
                <div className="ai-btn-row" style={{ marginTop: 2, marginBottom: 6 }}>
                  <button
                    className="chip-btn"
                    onClick={async () => {
                      const r = await window.christina?.getAiTelemetryPreview();
                      if (r?.ok && r.telemetry) {
                        const t = r.telemetry;
                        setTelemetryPreview(
                          `前台: ${t.activeApp || '未知'} | 内存: ${t.memoryUsedPct}%/${t.totalMemoryGb}GB | 空闲: ${t.idleSeconds}s | ${t.platform}/${t.arch}`,
                        );
                      } else if (r?.error) {
                        setTelemetryPreview(r.error);
                      }
                    }}
                  >
                    预览当前读取到的电脑状态
                  </button>
                </div>
                {telemetryPreview && <div className="telemetry-box" style={{ marginBottom: 6 }}>{telemetryPreview}</div>}

                <div className="section-label">3. 台词匹配策略 & 语音合成方案</div>
                <div className="ai-card">
                  <div className="ai-preset-caption">大模型选词策略（解决每次台词不同导致无法对上原声）：</div>
                  <div className="ai-btn-row" style={{ marginTop: 0, marginBottom: 7 }}>
                    <button
                      className={`chip-btn ${aiCfg.voiceSelectionMode !== 'free_create' ? 'active' : ''}`}
                      onClick={() => patchAiCfg({ voiceSelectionMode: 'prefer_voiced' })}
                    >
                      优先选已配音台词 (音字一致)
                    </button>
                    <button
                      className={`chip-btn ${aiCfg.voiceSelectionMode === 'free_create' ? 'active' : ''}`}
                      onClick={() => patchAiCfg({ voiceSelectionMode: 'free_create' })}
                    >
                      自由创作新台词 (沉淀语料)
                    </button>
                  </div>
                  <div className="ai-spec-note" style={{ marginTop: 0, marginBottom: 8 }}>
                    {aiCfg.voiceSelectionMode === 'free_create'
                      ? '当前为【自由创作模式】：每次看屏幕都会自由生成新鲜台词并自动记入下方历史，方便先攒一批好文案拿去 Colab 批量合成语音。'
                      : '当前为【优先原声模式】：看屏幕时会把最贴合场景的已配音台词库（优先您自训语音包 + 120 条原版）发给模型直接点选，命中即 100% 音字一致播原声；遇到特殊新画面仍会自由创作并记入历史。'}
                  </div>

                  <div className="expr-grid">
                    {(
                      [
                        ['offline_2009', '离线2009原版'],
                        ['local_kurisu_weights', '本地AI权重'],
                        ['colab_gradio', 'Colab云端'],
                      ] as const
                    ).map(([tm, tl]) => (
                      <button
                        key={tm}
                        className={`chip-btn ${aiCfg.ttsMode === tm ? 'active' : ''}`}
                        onClick={() => patchAiCfg({ ttsMode: tm })}
                      >
                        {tl}
                      </button>
                    ))}
                  </div>

                  {aiCfg.ttsMode === 'offline_2009' && (
                    <div className="ai-spec-note">
                      零配置・零显存占用：AI 生成红莉栖台词后，实时从内置 120 条 2009 原版今井麻美语音库中按情景（写代码/报错/熬夜/夸奖/吐槽/科学等）智能匹配真实原声 + 中日双语字幕。
                    </div>
                  )}

                  {aiCfg.ttsMode === 'local_kurisu_weights' && (
                    <>
                      <div className="ai-btn-row">
                        <button
                          className="chip-btn"
                          onClick={async () => {
                            const dir = await window.christina?.pickDirectory({
                              title: '选择本地牧濑红莉栖语音权重目录 (Qwen3-TTS / GPT-SoVITS)',
                            });
                            if (dir) patchAiCfg({ localTtsWeightDir: dir });
                          }}
                        >
                          导入语音权重目录
                        </button>
                        <button
                          className="chip-btn active"
                          onClick={async () => {
                            setAiStatusMsg('正在启动本地红莉栖语音服务 (127.0.0.1:38275)...');
                            const r = await window.christina?.startLocalTts(aiCfg as unknown as Record<string, unknown>);
                            await refreshAiRuntime();
                            setAiStatusMsg(r?.ok ? '本地红莉栖 AI 语音服务已就绪' : `启动失败: ${r?.error}`);
                          }}
                        >
                          <span className={`ai-status-dot ${aiRuntime.localTtsRunning ? 'on' : ''}`} />
                          {aiRuntime.localTtsRunning ? '语音服务运行中' : '启动语音服务'}
                        </button>
                        <button
                          className="chip-btn"
                          onClick={async () => {
                            await window.christina?.stopLocalTts();
                            await refreshAiRuntime();
                            setAiStatusMsg('已停止本地语音服务');
                          }}
                        >
                          停止
                        </button>
                      </div>
                      <div className="ai-path-hint">
                        权重目录: {aiCfg.localTtsWeightDir || '未选择 (留空将自动回退离线 2009 语音)'}
                      </div>
                      <input
                        className="input-box"
                        style={{ marginTop: 5 }}
                        placeholder="可选：外部 GPT-SoVITS / 兼容语音服务 URL (如 http://127.0.0.1:9880)"
                        value={aiCfg.localTtsGptSovitsUrl}
                        onChange={(e) => patchAiCfg({ localTtsGptSovitsUrl: e.target.value })}
                      />
                      <div className="ai-spec-note">
                        配置要求（可选）：实时合成任意台词需下载 <code>starrydark/Makise_Kurisu_Qwen3_TTS</code> 或自备 GPT-SoVITS 权重，推荐 Python 3.10+ + PyTorch、NVIDIA RTX ≥8GB VRAM (CUDA) 或 Mac M1/M2/M3/M4 Max ≥16GB (MPS)。未启动时自动回退 2009 离线原版语音。
                      </div>
                    </>
                  )}

                  {aiCfg.ttsMode === 'colab_gradio' && (
                    <>
                      <input
                        className="input-box"
                        style={{ marginTop: 6 }}
                        placeholder="Colab Gradio URL"
                        value={colabEndpoint}
                        onChange={(e) => {
                          setColabEndpoint(e.target.value);
                          window.christina?.saveSettings({ colabGradioUrl: e.target.value });
                        }}
                      />
                      <textarea
                        className="input-box"
                        style={{ marginTop: 6 }}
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
                </div>

                <div className="section-label">
                  4. 台词历史留存 & 语音语料库（已存 {historyStats.total} 条 · ⭐ {historyStats.starred} · 自训原声 {customVoiceCount}）
                </div>
                <div className="ai-card">
                  <div className="voice-filter-row">
                    {(
                      [
                        ['all', `全部(${historyStats.total})`],
                        ['observe', `看屏幕(${historyStats.observeCount})`],
                        ['starred', `⭐待配音(${historyStats.starred})`],
                        ['unvoiced', `未配音(${historyStats.unvoiced})`],
                      ] as const
                    ).map(([fk, fl]) => (
                      <button
                        key={fk}
                        className={`chip-btn ${historyFilter === fk ? 'active' : ''}`}
                        onClick={() => setHistoryFilter(fk)}
                      >
                        {fl}
                      </button>
                    ))}
                  </div>

                  <div className="ai-btn-row" style={{ marginTop: 4 }}>
                    <button
                      className="chip-btn active"
                      onClick={async () => {
                        const onlyStarred = historyStats.starred > 0;
                        const r = await window.christina?.exportTtsCorpus({
                          onlyStarred,
                          excludeAlreadyVoiced: true,
                        });
                        if (r?.ok) {
                          setAiStatusMsg(`已导出 ${r.count} 条待配音语料至 ${r.filePath}`);
                        } else if (!r?.canceled) {
                          setAiStatusMsg(r?.error || '导出失败');
                        }
                      }}
                    >
                      {historyStats.starred > 0 ? `导出 ⭐ 收藏(${historyStats.starred})` : '导出未配音语料'}
                    </button>
                    <button
                      className="chip-btn"
                      onClick={async () => {
                        const dir = await window.christina?.pickDirectory({
                          title: '选择批量合成好的红莉栖语音包目录 (含 custom_voices_manifest.json)',
                        });
                        if (!dir) return;
                        const r = await syncCustomVoicePack(dir);
                        if (r?.ok) {
                          patchAiCfg({ customVoicePackDir: dir });
                          setAiStatusMsg(`已导入自定义语音包：${r.count} 条原声，已自动加入大模型优先台词库！`);
                        } else {
                          setAiStatusMsg(r?.error || '语音包导入失败');
                        }
                      }}
                    >
                      导入已合成语音包
                    </button>
                  </div>
                  <div className="ai-btn-row" style={{ marginTop: 5, marginBottom: 6 }}>
                    <button
                      className="chip-btn"
                      onClick={() => window.christina?.openHistoryFolder?.()}
                    >
                      打开历史目录
                    </button>
                    <button
                      className="chip-btn"
                      onClick={async () => {
                        const r = await window.christina?.clearDialogueHistory?.(true);
                        await refreshDialogueHistory();
                        setAiStatusMsg(`已清理 ${r?.removed ?? 0} 条未收藏记录（⭐ 收藏已保留）`);
                      }}
                    >
                      清空未收藏
                    </button>
                  </div>

                  {aiCfg.customVoicePackDir && (
                    <div className="ai-path-hint" style={{ marginBottom: 6 }}>
                      已载入语音包 ({customVoiceCount} 条): {aiCfg.customVoicePackDir}
                    </div>
                  )}

                  <div className="history-list">
                    {(() => {
                      const visible = dialogueHistory.filter((item) => {
                        if (historyFilter === 'observe') return item.source !== 'chat';
                        if (historyFilter === 'starred') return !!item.starred;
                        if (historyFilter === 'unvoiced') return !item.voiced;
                        return true;
                      });
                      if (visible.length === 0) {
                        return (
                          <div className="ai-path-hint" style={{ textAlign: 'center', padding: '10px 4px' }}>
                            暂无记录。和红莉栖对话或开启看屏幕观察后，台词会自动按去重次数留存在这里。
                          </div>
                        );
                      }
                      return visible.map((item) => {
                        const isEditing = editingHistoryId === item.id;
                        return (
                          <div key={item.id} className={`history-item ${item.starred ? 'starred' : ''}`}>
                            <div className="history-meta-row">
                              <span className="history-tags">
                                <span className={`voice-src-tag ${item.voiced ? 'orig' : 'ai'}`}>
                                  {item.voiced ? '已配音' : '待配音'}
                                </span>
                                <span>{item.source === 'chat' ? '对话' : '看屏幕'}</span>
                                <span>{item.expression}</span>
                                {item.hitCount > 1 && <span className="history-hit">×{item.hitCount}</span>}
                                {item.activeApp && <span>· {item.activeApp.slice(0, 14)}</span>}
                              </span>
                              <span className="history-actions">
                                <button
                                  className={`hist-icon-btn ${item.starred ? 'on' : ''}`}
                                  title={item.starred ? '取消收藏' : '收藏为待配音语料'}
                                  onClick={async () => {
                                    await window.christina?.toggleHistoryStar?.(item.id);
                                    refreshDialogueHistory();
                                  }}
                                >
                                  {item.starred ? '★' : '☆'}
                                </button>
                                <button
                                  className="hist-icon-btn"
                                  title="泛化编辑（如去掉具体项目名以便复用）"
                                  onClick={() => {
                                    if (isEditing) {
                                      setEditingHistoryId('');
                                    } else {
                                      setEditingHistoryId(item.id);
                                      setEditJpDraft(item.replyJp || '');
                                      setEditCnDraft(item.replyCn || '');
                                    }
                                  }}
                                >
                                  ✎
                                </button>
                                <button
                                  className="hist-icon-btn"
                                  title="删除此条记录"
                                  onClick={async () => {
                                    await window.christina?.deleteHistoryEntry?.(item.id);
                                    refreshDialogueHistory();
                                  }}
                                >
                                  ✕
                                </button>
                              </span>
                            </div>

                            {isEditing ? (
                              <div className="history-edit-box">
                                <input
                                  className="input-box"
                                  value={editJpDraft}
                                  placeholder="日语台词（可泛化去掉具体软件名）"
                                  onChange={(e) => setEditJpDraft(e.target.value)}
                                />
                                <input
                                  className="input-box"
                                  style={{ marginTop: 4 }}
                                  value={editCnDraft}
                                  placeholder="中文翻译"
                                  onChange={(e) => setEditCnDraft(e.target.value)}
                                />
                                <div className="ai-btn-row" style={{ marginTop: 4 }}>
                                  <button
                                    className="chip-btn active"
                                    onClick={async () => {
                                      await window.christina?.updateHistoryText?.({
                                        id: item.id,
                                        replyJp: editJpDraft,
                                        replyCn: editCnDraft,
                                      });
                                      setEditingHistoryId('');
                                      refreshDialogueHistory();
                                    }}
                                  >
                                    保存修改
                                  </button>
                                  <button className="chip-btn" onClick={() => setEditingHistoryId('')}>
                                    取消
                                  </button>
                                </div>
                              </div>
                            ) : (
                              <>
                                <div className="voice-row-jp">{item.replyJp}</div>
                                {item.replyCn && <div className="voice-row-cn">{item.replyCn}</div>}
                              </>
                            )}
                          </div>
                        );
                      });
                    })()}
                  </div>
                </div>

                <div className="section-label">外部 Agent 本地控制 API (127.0.0.1)</div>
                <div className="telemetry-box">
                  HTTP: http://{apiInfo.host}:{apiInfo.port}/api/status
                  <br />
                  WS: ws://{apiInfo.host}:{apiInfo.port}/ws
                  <br />
                  Token: {apiInfo.token ? `${apiInfo.token.slice(0, 8)}...` : 'dev-mode'}
                  <br />
                  离线语音库: {voices.filter((v) => v.source === '2009_original').length} 条 2009 原版 + {voices.filter((v) => v.source !== '2009_original').length} 条 AI 专属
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
                <div className="scale-control-card">
                  <div className="scale-control-top">
                    <span>
                      桌宠缩放 ({Math.round(draftScale * 100)}%)
                      {Math.abs(draftScale - scale) > 0.001 && <span className="scale-pending-tag"> · 松手生效</span>}
                    </span>
                    <input
                      type="range"
                      min={0.55}
                      max={1.6}
                      step={0.05}
                      value={draftScale}
                      onChange={(e) => setDraftScale(Number(e.target.value))}
                      onPointerUp={(e) => commitScale(Number((e.currentTarget as HTMLInputElement).value))}
                      onKeyUp={(e) => commitScale(Number((e.currentTarget as HTMLInputElement).value))}
                      onBlur={(e) => {
                        const val = Number(e.currentTarget.value);
                        if (Math.abs(val - scale) > 0.001) commitScale(val);
                      }}
                    />
                  </div>
                  <div className="scale-presets">
                    <button
                      className="chip-btn"
                      title="缩小 10%"
                      onClick={() => commitScale(scale - 0.1)}
                    >
                      −
                    </button>
                    {([0.75, 1.0, 1.25, 1.5] as const).map((preset) => (
                      <button
                        key={preset}
                        className={`chip-btn ${Math.abs(scale - preset) < 0.03 ? 'active' : ''}`}
                        onClick={() => commitScale(preset)}
                      >
                        {Math.round(preset * 100)}%
                      </button>
                    ))}
                    <button
                      className="chip-btn"
                      title="放大 10%"
                      onClick={() => commitScale(scale + 0.1)}
                    >
                      +
                    </button>
                  </div>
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
                <div className="scale-control-card">
                  <div className="scale-control-top">
                    <span>气泡底图不透明度 ({Math.round(bubbleOpacity * 100)}%)</span>
                    <input
                      type="range"
                      min={0.15}
                      max={1}
                      step={0.05}
                      value={bubbleOpacity}
                      onChange={(e) => {
                        const a = Math.round(Number(e.target.value) * 100) / 100;
                        setBubbleOpacity(a);
                        window.christina?.saveSettings({ bubbleOpacity: a });
                      }}
                    />
                  </div>
                  <div className="bubble-opacity-preview-track">
                    <div
                      className="bubble-opacity-preview-chip"
                      style={{
                        background: `rgba(16, 17, 24, ${bubbleOpacity.toFixed(2)})`,
                        borderColor: `rgba(255, 166, 62, ${Math.min(0.65, 0.24 + bubbleOpacity * 0.36).toFixed(2)})`,
                      }}
                    >
                      气泡底图预览 · な、なにか文句ある？
                    </div>
                  </div>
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
                  <span>显示右侧快捷按钮 (5个悬浮按钮)</span>
                  <input
                    type="checkbox"
                    checked={showQuickPills}
                    onChange={(e) => {
                      setShowQuickPills(e.target.checked);
                      window.christina?.saveSettings({ showQuickPills: e.target.checked });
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

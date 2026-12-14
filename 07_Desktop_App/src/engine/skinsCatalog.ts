/**
 * Project CHRISTINA — Skin & Prop Catalog Definitions
 * All 10 skins share identical canonical 1664x2496 skeleton, head, face, hair, and Live2D parameter space.
 */

export interface SkinDefinition {
  id: string;
  name: string;
  nameCn: string;
  description: string;
  p2lrtUrl: string;
  thumbnailUrl: string;
  accentColor: string;
  sourceNote: string;
  compatibleMotions: string[];
  compatibleProps: string[];
}

export const ALL_MOTIONS = [
  'idle',
  'observe',
  'think',
  'greeting',
  'arms_crossed',
  'hair_tuck',
  'stretch',
  'yawn',
  'nod',
  'shake_head',
  'sit_edge',
  'desk_sleep',
  'laptop_work',
  'read_notes',
  'check_phone',
  'drink_dr_pepper',
  'zone_out',
  'typing',
  'look_user',
];

export const ALL_PROPS = [
  'dr_pepper',
  'phone',
  'laptop',
  'notebook',
  'headphones',
  'divergence_meter',
  'lab_flask',
] as const;

export type PropId = (typeof ALL_PROPS)[number];

export interface PropDefinition {
  id: PropId;
  nameCn: string;
  imageUrl: string;
  /** Relative position inside pet viewport (0..1) */
  x: number;
  y: number;
  widthPct: number;
  zIndex: number;
  voiceId?: string;
}

export const PROP_CATALOG: PropDefinition[] = [
  {
    id: 'dr_pepper',
    nameCn: 'Dr Pepper 易拉罐',
    imageUrl: './props/prop_dr_pepper.png',
    x: 0.72,
    y: 0.50,
    widthPct: 0.115,
    zIndex: 14,
    voiceId: 'evt_dr_pepper',
  },
  {
    id: 'phone',
    nameCn: '翻盖手机',
    imageUrl: './props/prop_phone.png',
    x: 0.26,
    y: 0.48,
    widthPct: 0.11,
    zIndex: 14,
    voiceId: 'evt_phone_call',
  },
  {
    id: 'laptop',
    nameCn: '实验室笔记本电脑',
    imageUrl: './props/prop_laptop.png',
    x: 0.50,
    y: 0.65,
    widthPct: 0.38,
    zIndex: 16,
  },
  {
    id: 'notebook',
    nameCn: '脑科学研究笔记',
    imageUrl: './props/prop_notebook.png',
    x: 0.26,
    y: 0.54,
    widthPct: 0.18,
    zIndex: 13,
  },
  {
    id: 'headphones',
    nameCn: '监听耳机',
    imageUrl: './props/prop_headphones.png',
    x: 0.50,
    y: 0.245,
    widthPct: 0.29,
    zIndex: 12,
  },
  {
    id: 'divergence_meter',
    nameCn: '世界线变动率仪 1.048596',
    imageUrl: './props/prop_divergence_meter.png',
    x: 0.50,
    y: 0.90,
    widthPct: 0.48,
    zIndex: 18,
  },
  {
    id: 'lab_flask',
    nameCn: '实验室烧瓶',
    imageUrl: './props/prop_lab_flask.png',
    x: 0.76,
    y: 0.62,
    widthPct: 0.14,
    zIndex: 13,
  },
];

export const DEFAULT_SKIN_ID = 'Skin_08_Reboot_Default';

export const SKIN_CATALOG: SkinDefinition[] = [
  {
    id: 'Skin_08_Reboot_Default',
    name: 'Re:Boot Official Casual',
    nameCn: 'Re:Boot 官方常服',
    description: 'Steins;Gate Re:Boot 官方原生拆件（huke 瞳纹・卡其外套・黑丝绿靴）',
    p2lrtUrl: './models/Skin_08_Reboot_Default.p2lrt',
    thumbnailUrl: './thumbnails/Skin_08_Reboot_Default.png',
    accentColor: '#d45a46',
    sourceNote: 'Steins;Gate Re:Boot PC native E-mote layered rig (牧瀬紅莉栖ab)',
    compatibleMotions: ALL_MOTIONS,
    compatibleProps: [...ALL_PROPS],
  },
  {
    id: 'Skin_09_Reboot_LabCoat',
    name: 'Re:Boot Official Lab Coat',
    nameCn: 'Re:Boot 官方白大褂',
    description: 'Steins;Gate Re:Boot 官方原生白大褂（未来道具研究所 Lab Member 004）',
    p2lrtUrl: './models/Skin_09_Reboot_LabCoat.p2lrt',
    thumbnailUrl: './thumbnails/Skin_09_Reboot_LabCoat.png',
    accentColor: '#9ab4dc',
    sourceNote: 'Steins;Gate Re:Boot PC native E-mote layered rig (牧瀬紅莉栖ab_白衣)',
    compatibleMotions: ALL_MOTIONS,
    compatibleProps: [...ALL_PROPS],
  },
  {
    id: 'Skin_00_Default',
    name: 'Classic Casual',
    nameCn: '经典默认服装',
    description: '白衬衫、红领带、卡其色外套、黑短裤与短靴',
    p2lrtUrl: './models/Skin_00_Default.p2lrt',
    thumbnailUrl: './thumbnails/Skin_00_Default.png',
    accentColor: '#c85a50',
    sourceNote: 'Official Re:Boot HD Head + Nano Banana 3 shoulder repair + E-mote unified rig',
    compatibleMotions: ALL_MOTIONS,
    compatibleProps: [...ALL_PROPS],
  },
  {
    id: 'Skin_01_LabCoat',
    name: 'Future Gadget Lab Coat',
    nameCn: '白色实验室大褂',
    description: '未来道具研究所标志性白色实验大褂',
    p2lrtUrl: './models/Skin_01_LabCoat.p2lrt',
    thumbnailUrl: './thumbnails/Skin_01_LabCoat.png',
    accentColor: '#8ba4c8',
    sourceNote: 'Official Re:Boot HD Head + Nano Banana 3 shoulder repair + E-mote unified rig',
    compatibleMotions: ALL_MOTIONS,
    compatibleProps: [...ALL_PROPS],
  },
  {
    id: 'Skin_02_Maid',
    name: 'MayQueen Maid',
    nameCn: '黑白女仆装',
    description: '经典黑白花边女仆装与红色领结',
    p2lrtUrl: './models/Skin_02_Maid.p2lrt',
    thumbnailUrl: './thumbnails/Skin_02_Maid.png',
    accentColor: '#d94c64',
    sourceNote: 'Official Re:Boot HD Head + Nano Banana 3 shoulder repair + E-mote unified rig',
    compatibleMotions: ALL_MOTIONS,
    compatibleProps: [...ALL_PROPS],
  },
  {
    id: 'Skin_03_Swimsuit',
    name: 'Athletic Swimsuit',
    nameCn: '黑红运动泳装',
    description: '黑红配色连体运动泳装与腕表',
    p2lrtUrl: './models/Skin_03_Swimsuit.p2lrt',
    thumbnailUrl: './thumbnails/Skin_03_Swimsuit.png',
    accentColor: '#d43d4d',
    sourceNote: 'Official Re:Boot HD Head + Nano Banana 3 shoulder repair + E-mote unified rig',
    compatibleMotions: ALL_MOTIONS,
    compatibleProps: ['dr_pepper', 'phone', 'headphones', 'divergence_meter'],
  },
  {
    id: 'Skin_04_Winter',
    name: 'Akihabara Winter',
    nameCn: '冬季外套与红围巾',
    description: '保暖卡其外套、酒红色针织围巾与冬靴',
    p2lrtUrl: './models/Skin_04_Winter.p2lrt',
    thumbnailUrl: './thumbnails/Skin_04_Winter.png',
    accentColor: '#b53a42',
    sourceNote: 'Official Re:Boot HD Head + Nano Banana 3 shoulder repair + E-mote unified rig',
    compatibleMotions: ALL_MOTIONS,
    compatibleProps: [...ALL_PROPS],
  },
  {
    id: 'Skin_05_SERN',
    name: 'SERN Sci-Fi Techwear',
    nameCn: 'SERN 未来科技装',
    description: '银白未来科技机能外套与 SERN 工牌',
    p2lrtUrl: './models/Skin_05_SERN.p2lrt',
    thumbnailUrl: './thumbnails/Skin_05_SERN.png',
    accentColor: '#e5593c',
    sourceNote: 'Official Re:Boot HD Head + Nano Banana 3 shoulder repair + E-mote unified rig',
    compatibleMotions: ALL_MOTIONS,
    compatibleProps: [...ALL_PROPS],
  },
  {
    id: 'Skin_06_Pajamas',
    name: 'Ivory Home Pajamas',
    nameCn: '米白居家睡衣',
    description: '柔软米白色酒红滚边居家睡衣',
    p2lrtUrl: './models/Skin_06_Pajamas.p2lrt',
    thumbnailUrl: './thumbnails/Skin_06_Pajamas.png',
    accentColor: '#d8b4a0',
    sourceNote: 'Official Re:Boot HD Head + Nano Banana 3 shoulder repair + E-mote unified rig',
    compatibleMotions: ALL_MOTIONS,
    compatibleProps: ['dr_pepper', 'phone', 'laptop', 'notebook', 'headphones', 'divergence_meter'],
  },
  {
    id: 'Skin_07_EveningDress',
    name: 'Burgundy Evening Gown',
    nameCn: '酒红色晚礼服',
    description: '高开叉酒红色露背礼服与暗色丝袜',
    p2lrtUrl: './models/Skin_07_EveningDress.p2lrt',
    thumbnailUrl: './thumbnails/Skin_07_EveningDress.png',
    accentColor: '#9b243c',
    sourceNote: 'Official Re:Boot HD Head + Nano Banana 3 shoulder repair + E-mote unified rig',
    compatibleMotions: ALL_MOTIONS,
    compatibleProps: ['phone', 'divergence_meter'],
  },
];

export const SKIN_MAP: Record<string, SkinDefinition> = Object.fromEntries(
  SKIN_CATALOG.map((s) => [s.id, s]),
);

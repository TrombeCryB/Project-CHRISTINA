#!/usr/bin/env python3
"""
Build Project CHRISTINA's 100-clip Official 2009 Steins;Gate Makise Kurisu (Asami Imai) Voice Pack.
- Extracts authentic 2009 voice PSBs from the user's local SGRE_Kurisu_Original_Voice_Patch_Share payload
- Decodes embedded XWMA -> -16 LUFS normalized MP3 + 30fps RMS lip-sync envelopes via FreeMote + ffmpeg
- Replaces duplicated AI expression/event slots with authentic 2009 original recordings
- Preserves unique non-duplicated AI clips (Amadeus, Agent API alerts, Desktop-pet startup/skin-change/Dr Pepper)
"""
import argparse
import concurrent.futures
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import time
import wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
APP_VOICES_DIR = ROOT / "07_Desktop_App" / "public" / "voices"
RUNTIME_VOICES_DIR = ROOT / "06_Runtime_Models" / "voices"

DEFAULT_PATCH_DIR = Path(
    os.environ.get(
        "SGRE_PATCH_DIR",
        r"D:\BaiduNetdiskDownload\SGRE_Kurisu_Original_Voice_Patch_v1.0.2\SGRE_Kurisu_Original_Voice_Patch_Share",
    )
)

# 10 unique desktop-pet / Amadeus / Agent AI clips with NO duplicate in 2009 Steins;Gate -> KEEP intact!
KEEP_AI_IDS = {
    "evt_startup",
    "evt_amadeus",
    "evt_poke_spam",
    "evt_skin_change",
    "evt_dr_pepper",
    "evt_wake_up",
    "evt_agent_working",
    "evt_agent_done",
    "evt_agent_error",
    "evt_phone_call",
}

# 100 Curated Official 2009 Asami Imai Makise Kurisu Voice Entries!
# Tuple: (voice_id, target_or_list, category, expression, subtitleCn)
# - First 22 replace duplicated AI expression/easter-egg/poke slots with authentic 2009 originals!
# - Next 78 (sg09_001 .. sg09_078) add the most iconic desktop-pet Kurisu lines across all moods!
CURATED_100 = [
    # === 22 Official 2009 Replacements for Overlapping Expression / Event Slots ===
    ("expr_neutral", "resg02_07_krs0044", "expression", "Neutral", "不断累积假说、理论得到证明之时，它才会成为真实。"),
    ("expr_thinking", "resg03_13_krs0001", "expression", "Thinking", "不是的，只是我有点事情想思考一下。"),
    ("expr_curious", "resg05_15_krs0022", "expression", "Curious", "稍微……有点兴趣。"),
    ("expr_confused", "resg04_08_krs0015", "expression", "Confused", "这、这是怎么回事啊？"),
    ("expr_surprised", "resg01_13_krs0069", "expression", "Surprised", "可是确实移动了啊……虽然难以置信……"),
    ("expr_annoyed", "resg02_18_krs0036", "expression", "Annoyed", "什么“机关”啊，这个中二病。偶尔也认真说话好吗。"),
    ("expr_angry", "resg03_10_krs0001", "expression", "Angry", "我都说了多少遍了我既不是助手也不是克里斯蒂娜！"),
    ("expr_tsundere", "resg02_13_krs0014", "expression", "Tsundere", "我才不是因为想见你才来的，别误会了。"),
    ("expr_embarrassed", "resg05_04_krs0053", "expression", "Embarrassed", "才、才不是什么开心之类的呢！"),
    ("expr_smirk", "resg05_08_krs0021", "expression", "Smirk", "我可是很擅长处世之道的，别小看我。"),
    ("expr_smile", "resg04_24_krs0018", "expression", "Smile", "不过，那样我觉得也不坏。"),
    ("expr_happy", "resg06_24s_krs0005", "expression", "Happy", "我觉得……制作时间跳跃机的时候……更开心……"),
    ("expr_laugh", "resg01_05_krs0098", "expression", "Laugh", "呵呵。"),
    ("expr_sad", "resg06_20_krs0007", "expression", "Sad", "这样啊……有点失望。"),
    ("expr_crying", "resg04_11_krs0010", "expression", "Crying", "总之我没哭，听懂了吗？别再追问了。抽泣……"),
    ("expr_tired", "resg02_14_krs0000", "expression", "Tired", "哈啊，终于到了……累死了……"),
    ("expr_sleepy", "resg03_05_krs0036", "expression", "Sleepy", "回去洗个澡就睡。"),
    ("expr_disdain", "resg07_03_krs0008", "expression", "Disdain", "自称疯狂科学家的中二病患者在胡说什么呢。"),
    ("expr_focused", "resg03_05_krs0030", "expression", "Focused", "这个电话微波炉必须再好好验证一下，得先弄清发生了什么。"),
    ("expr_determined", "resg10_04_krs0081", "expression", "Determined", "别“可是”了，我的结论不会改变。"),
    ("evt_poke_head", "resg01_04_krs0007", "event", "Angry", "什么真相啊你这个HENTAI！笨蛋吗？想死吗！？"),
    ("expr_jp_classic", ["resg05_08_krs0022", "resg05_08_krs0023"], "easter_egg", "Embarrassed", "Ga！（反射性接茬）……糟了……！"),

    # === 78 Additional Curated Iconic 2009 Kurisu Voices ===
    # --- 称呼反击 (Nickname & Tsundere Retorts) ---
    ("sg09_001", "resg01_13_krs0040", "nickname", "Angry", "谁是克里斯蒂娜啊！我可一个字都没说过！"),
    ("sg09_002", "resg02_13_krs0004", "nickname", "Angry", "不是助手！是牧濑红莉栖！"),
    ("sg09_003", "resg02_13_krs0005", "nickname", "Annoyed", "也不是克里斯蒂娜。你要让我说多少遍啊。"),
    ("sg09_004", "resg01_13_krs0002", "nickname", "Angry", "谁是丧尸啊，谁是！"),
    ("sg09_005", "resg03_09_krs0007", "nickname", "Tsundere", "谁是傲娇啊！"),
    ("sg09_006", "resg04_08_krs0037", "nickname", "Tsundere", "谁是超爱做实验的丫头啊！"),
    ("sg09_007", "resg03_10_krs0040", "nickname", "Embarrassed", "……别叫我名流十七岁。"),
    ("sg09_008", "resg03_10_krs0049", "nickname", "Sad", "求你了别再那么叫我了……至少叫助手吧。"),
    ("sg09_009", "resg02_13_krs0030", "nickname", "Tired", "嗯，算了，助手就助手吧……哈啊。"),
    ("sg09_010", "resg01_13_krs0087", "nickname", "Annoyed", "我什么时候成你的助手了？"),
    ("sg09_011", "resg01_13_krs0089", "nickname", "Angry", "都说了别擅自把我当助手啊！"),
    ("sg09_012", "resg02_07_krs0071", "nickname", "Annoyed", "别叫我克里斯蒂娜。"),
    ("sg09_013", "resg05_08_krs0013", "nickname", "Angry", "不·准·叫·那·个·名·字！"),
    ("sg09_014", "resg06_18_krs0006", "nickname", "Annoyed", "我的名字不叫助手，而且你也不叫凤凰院凶真。"),

    # --- 傲娇与吐槽 (Tsundere & 2ch / @channel Banter) ---
    ("sg09_015", "resg04_06_krs0023", "tsundere", "Disdain", "好好好，中二病中二病。"),
    ("sg09_016", "resg04_24_krs0017", "tsundere", "Disdain", "中二病全开啊，听得我直替你尴尬。"),
    ("sg09_017", "resg06_05_krs0002", "tsundere", "Annoyed", "干嘛呀，又犯中二病了？"),
    ("sg09_018", "resg05_08_krs0014", "tsundere", "Smirk", "就算在美国也能上@channel，后面的不用我说了吧？"),
    ("sg09_019", "resg05_08_krs0019", "tsundere", "Embarrassed", "唔，真痛恨能听懂这梗的我自己……！"),
    ("sg09_020", "resg06_18_krs0009", "tsundere", "Angry", "我马上到VIP版开帖用踩楼决定曝光你的个人信息！不想这样就别胡说八道！"),
    ("sg09_021", "resg05_08_krs0005", "tsundere", "Annoyed", "喂！你那副“啊好惨好好笑哦”的笑法算怎么回事啊！？"),
    ("sg09_022", "resg03_14_krs0004", "tsundere", "Angry", "真想给你开颅往海马体里插电极啊。"),
    ("sg09_023", "resg02_14_krs0003", "tsundere", "Angry", "吵死了闭嘴，小心我把你右臂的末梢神经连根拔出来！"),
    ("sg09_024", "resg04_13_krs0023", "tsundere", "Smirk", "你想变成凝胶冈伦的话，我可不拦着你哦。"),
    ("sg09_025", "resg08_06_krs0023", "tsundere", "Smirk", "哟，现充。"),
    ("sg09_026", "resg01_13_krs0032", "tsundere", "Tsundere", "你这个……笨蛋……！"),
    ("sg09_027", "resg02_07_krs0008", "tsundere", "Tsundere", "……我干什么都无所谓吧。"),
    ("sg09_028", "resg02_13_krs0021", "tsundere", "Tsundere", "吵、吵死了，我才对时间机器没兴趣呢。"),
    ("sg09_029", "resg02_17_krs0011", "tsundere", "Tsundere", "才没哭呢笨蛋！"),
    ("sg09_030", "resg04_01_krs0024", "tsundere", "Tsundere", "喜、喜欢又怎么了。"),
    ("sg09_031", "resg05_08_krs0004", "tsundere", "Tsundere", "你、你有什么意见吗？"),
    ("sg09_032", "resg05_08_krs0007", "tsundere", "Tsundere", "真失礼！我每天都有涂味道不刺鼻的香水好吗！"),
    ("sg09_033", "resg05_08_krs0018", "tsundere", "Angry", "写得出来才怪啊笨蛋！"),
    ("sg09_034", "resg02_07_krs0072", "tsundere", "Disdain", "装什么帅啊你。"),
    ("sg09_035", "resg02_07_krs0028", "tsundere", "Disdain", "冈部先生你脑子有点问题吧？"),
    ("sg09_036", "resg03_02_krs0047", "tsundere", "Disdain", "什么精神论至上主义啊，你真是无能领导的典型呢。"),
    ("sg09_037", "resg04_06_krs0013", "tsundere", "Disdain", "顺便一提这个自造词太丢人了，还是别用了吧。"),
    ("sg09_038", "resg02_07_krs0034", "tsundere", "Annoyed", "喂你这家伙，别擅自给我加心理阴影设定啊！"),

    # --- 害羞与心动 (Shy, Embarrassed & Romantic Classics) ---
    ("sg09_039", "resg10_04_krs0032", "shy", "Embarrassed", "还有别误会了，我才不是喜欢才帮你缝的呢。"),
    ("sg09_040", "resg10_04_krs0009", "shy", "Embarrassed", "呜呜，差点忘了你也是个HENTAI……"),
    ("sg09_041", "resg10_04_krs0026", "shy", "Tsundere", "既爱做实验又顾家的女孩子也没什么不行吧。"),
    ("sg09_042", "resg10_10k_krs0038", "shy", "Embarrassed", "你、你在胡说什么傻话啊……"),
    ("sg09_043", "resg10_10k_krs0046", "shy", "Embarrassed", "……把眼睛闭上。"),
    ("sg09_044", "resg10_10k_krs0047", "shy", "Tsundere", "别废话，快闭上啦！"),
    ("sg09_045", "resg10_10k_krs0063", "shy", "Embarrassed", "只能亲一下……哦……"),
    ("sg09_046", "resg02_13_krs0042", "shy", "Embarrassed", "等、等等！你们俩别误会，不是那个意思！"),
    ("sg09_047", "resg05_04_krs0034", "shy", "Embarrassed", "只、只是眼眶稍微有点湿润而已啦！"),
    ("sg09_048", "resg05_08_krs0017", "shy", "Embarrassed", "这件事……要对大家保密哦。"),
    ("sg09_049", "resg08_05_krs0030", "shy", "Curious", "喂，顺便问一下……你有喜欢的人吗？"),
    ("sg09_050", "resg09_06_krs0001", "shy", "Tsundere", "哈啊……别让我这么担心啊……笨蛋……"),

    # --- 日常与生活 (Daily, Lab Coat, Food, Greetings & Care) ---
    ("sg09_051", "resg06_17_krs0002", "daily", "Smile", "欢迎回来。"),
    ("sg09_052", "resg02_17_krs0049", "daily", "Smile", "果然还是穿白大褂最安心啊。"),
    ("sg09_053", "resg06_12_krs0090", "daily", "Neutral", "我现在最想要的东西是“专属叉子”。"),
    ("sg09_054", "resg06_12_krs0092", "daily", "Embarrassed", "专属勺子我早就有了……别对那个感兴趣啊！"),
    ("sg09_055", "resg02_17_krs0088", "daily", "Neutral", "杯面，我拿走了。"),
    ("sg09_056", "resg02_17_krs0091", "daily", "Curious", "还有，有叉子吗？"),
    ("sg09_057", "resg08_14r_krs0013", "daily", "Smile", "如果是杯面的话我可以帮你泡，还是说去买点什么回来？"),
    ("sg09_058", "resg02_17_krs0084", "daily", "Embarrassed", "吵、吵死了，我从中午起就什么都没吃嘛。"),
    ("sg09_059", "resg02_14_krs0015", "daily", "Smile", "谢谢，不过我再在这里待一会儿吧。"),
    ("sg09_060", "resg02_17_krs0015", "daily", "Embarrassed", "…………谢谢你的关心。"),
    ("sg09_061", "resg03_03_krs0000", "daily", "Smile", "你先去休息吧，我再稍微研究一会儿。"),
    ("sg09_062", "resg06_24s_krs0011", "daily", "Curious", "喂，你没事吧？"),
    ("sg09_063", "resg08_06_krs0017", "daily", "Smile", "真的没问题的，我保证，好啦好啦……"),
    ("sg09_064", "resg08_06_krs0031", "daily", "Smirk", "快认命吧，回头见。"),
    ("sg09_065", "resg09_04_krs0030", "daily", "Determined", "赶紧把事情解决掉，再见。"),
    ("sg09_066", "resg02_18_krs0063", "daily", "Focused", "我才不回去呢，在意得睡不着。"),
    ("sg09_067", "resg07_05_krs0007", "daily", "Smirk", "说什么呢？昨天我熬了一整夜才做完的吧。"),

    # --- 科学实验与名台词 (Science, Time Machine & Iconic Steins;Gate Lines) ---
    ("sg09_068", "resg01_05_krs0004", "science", "Neutral", "先说结论，所谓时间机器其实是荒唐透顶的东西。"),
    ("sg09_069", "resg01_05_krs0022", "science", "Smirk", "毕竟那就是相对论嘛。"),
    ("sg09_070", "resg01_05_krs0091", "science", "Thinking", "时间旅行的理论全都是思维实验而已。"),
    ("sg09_071", "resg02_17_krs0042", "science", "Curious", "稍微试一下吧。"),
    ("sg09_072", "resg02_17_krs0071", "science", "Focused", "不行，带着预设结论去思考是不对的。"),
    ("sg09_073", "resg03_10_krs0054", "science", "Curious", "我之前就很好奇了，你说的“命运石之门”到底是什么啊？"),
    ("sg09_074", "resg03_02_krs0058", "science", "Surprised", "还、还挺能干的嘛冈部，因为太单纯我反倒没注意到。"),
    ("sg09_075", "resg10_10k_krs0073", "iconic", "Determined", "时间并不是绝对的。"),
    ("sg09_076", "resg10_10k_krs0067", "iconic", "Sad", "不要忘记我……"),
    ("sg09_077", "resg11_08_krs0000", "iconic", "Happy", "终于……见到你了。"),
    ("sg09_078", "resg11_08_krs0005", "iconic", "Smile", "真的……非常感谢你。"),
    # === 20 Extra Situational Companion Reaction Voices (Coding / Error / Late-Night / Gaming / Praise / Idle) ===
    ("sg09_079", "resg05_09_krs0014", "daily", "Tired", "反正今天也没什么要你通宵帮忙的事，乖乖回去休息怎么样？"),
    ("sg09_080", "resg06_24s_krs0000", "daily", "Annoyed", "你看你都摇摇晃晃的了，这才第二天就累成这样怎么行啊。"),
    ("sg09_081", "resg02_14_krs0001", "daily", "Tsundere", "这句话原封不动还给你，你自己中途也说了五次要休息吧！"),
    ("sg09_082", "resg03_02_krs0041", "tsundere", "Annoyed", "喂，现在可不是在这种无聊事上浪费时间的时候吧。"),
    ("sg09_083", "resg03_10_krs0025", "tsundere", "Disdain", "冈部，你的志向也太低了。"),
    ("sg09_084", "resg05_13_krs0001", "science", "Sad", "……我不是在责怪谁，只是对包括我在内谁都没察觉到的愚蠢感到失望。"),
    ("sg09_085", "resg03_10_krs0020", "science", "Focused", "至少应该再多调查一下再下结论。"),
    ("sg09_086", "resg02_17_krs0067", "science", "Neutral", "应该定义为“没有发生任何变化”。"),
    ("sg09_087", "resg03_01_krs0045", "science", "Thinking", "那个……能给我一点阅读的时间吗？"),
    ("sg09_088", "resg03_01_krs0134", "science", "Focused", "手动根本不可能，就算用超算来算都不知道要算多少年才能出解。"),
    ("sg09_089", "resg03_02_krs0060", "science", "Determined", "别磨蹭了快点来帮忙，我这就给你发消息。"),
    ("sg09_090", "resg05_04_krs0052", "shy", "Smile", "不过，谢谢你……我真没想到你会说到这种地步……"),
    ("sg09_091", "resg04_24_krs0027", "daily", "Smile", "看得出你是真的在用心操心，这一点我认可你。"),
    ("sg09_092", "resg03_13_krs0003", "daily", "Curious", "觉得寂寞的是你才对吧？从刚才起就一直没精打采的。"),
    ("sg09_093", "resg02_18_krs0056", "shy", "Curious", "难道说……你是在担心我吗？"),
    ("sg09_094", "resg02_07_krs0065", "shy", "Sad", "……抱歉，我刚才太情绪化了。"),
    ("sg09_095", "resg00_01_krs0001", "daily", "Neutral", "能稍微过来一下吗？"),
    ("sg09_096", "resg01_05_krs0000", "daily", "Smile", "那个，非常感谢你今天愿意来听我这个后辈讲话。"),
    ("sg09_097", "resg11_08_krs0004", "iconic", "Smile", "无论如何……我都想见你一面。"),
    ("sg09_098", "resg02_07_krs0029", "tsundere", "Tired", "跟你说话真是累人啊……"),
]

# Situational fallback tags used by the Amadeus AI Brain in offline_2009 voice mode
SITUATION_TAGS = {
    "coding": ["expr_focused", "expr_thinking", "expr_neutral", "sg09_071", "sg09_072", "sg09_085", "sg09_086", "sg09_087", "sg09_088", "sg09_089"],
    "error": ["expr_confused", "expr_surprised", "sg09_084", "sg09_085", "sg09_086", "sg09_094"],
    "late_night": ["expr_tired", "expr_sleepy", "sg09_061", "sg09_066", "sg09_067", "sg09_079", "sg09_080"],
    "tired": ["expr_tired", "expr_sleepy", "sg09_057", "sg09_061", "sg09_062", "sg09_079", "sg09_080", "sg09_081", "sg09_098"],
    "praise": ["expr_smile", "expr_happy", "sg09_059", "sg09_063", "sg09_074", "sg09_078", "sg09_090", "sg09_091"],
    "scold": ["expr_annoyed", "expr_angry", "expr_disdain", "sg09_015", "sg09_016", "sg09_017", "sg09_022", "sg09_034", "sg09_082", "sg09_083"],
    "gaming": ["sg09_015", "sg09_017", "sg09_025", "sg09_034", "sg09_081", "sg09_082", "sg09_083"],
    "idle": ["sg09_053", "sg09_055", "sg09_058", "sg09_062", "sg09_082", "sg09_092", "sg09_095"],
    "curious": ["expr_curious", "sg09_049", "sg09_071", "sg09_073", "sg09_087", "sg09_093"],
    "greeting": ["sg09_051", "sg09_052", "sg09_077", "sg09_095", "sg09_096", "sg09_097"],
    "shy": ["expr_embarrassed", "expr_tsundere", "sg09_039", "sg09_042", "sg09_043", "sg09_048", "sg09_060", "sg09_090", "sg09_093"],
    "science": ["expr_neutral", "expr_focused", "sg09_068", "sg09_069", "sg09_070", "sg09_072", "sg09_073", "sg09_075", "sg09_088"],
}


def clean_jp(text: str) -> str:
    # Remove game engine markup like <tips,117,ゾンビ>, [こ], %p-1;─%p;─
    s = re.sub(r"<tips,\d+,([^>]+)>", r"\1", text)
    s = re.sub(r"\[[^\]]+\]", "", s)
    s = re.sub(r"%p[^;]*;", "", s)
    return s.replace("─", "—").strip()


def compute_rms_30fps(wav_path: Path):
    with wave.open(str(wav_path), "rb") as wf:
        sr = wf.getframerate()
        nch = wf.getnchannels()
        nframes = wf.getnframes()
        raw = wf.readframes(nframes)
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if nch > 1:
        arr = arr.reshape(-1, nch).mean(axis=1)
    dur = round(len(arr) / sr, 3) if sr > 0 else 0.0
    step = max(1, int(round(sr / 30.0)))
    rms = []
    for i in range(0, len(arr), step):
        seg = arr[i : i + step]
        if len(seg) == 0:
            break
        val = float(np.sqrt(np.mean(seg * seg)))
        rms.append(val)
    peak = max(rms) if rms else 1.0
    if peak < 1e-4:
        peak = 1.0
    norm = [round(min(1.0, (v / peak) * 1.35), 3) for v in rms]
    return dur, norm


def extract_one_voice(args):
    voice_id, targets, category, expression, subtitle_cn, jp_text, patch_dir, payload_map = args
    freemote = patch_dir / "tools" / "FreeMote"
    tlist = targets if isinstance(targets, list) else [targets]

    with tempfile.TemporaryDirectory(prefix=f"krs_{voice_id}_") as td:
        tdir = Path(td)
        wav_parts = []
        for idx, tid in enumerate(tlist):
            src_psb = payload_map.get(tid)
            if not src_psb:
                raise FileNotFoundError(f"Missing 2009 payload for {tid}")
            work_psb = tdir / f"{idx}_{tid}.psb"
            shutil.copy2(src_psb, work_psb)
            subprocess.run(
                [str(freemote / "PsbDecompile.exe"), str(work_psb)],
                check=True,
                capture_output=True,
                cwd=str(tdir),
            )
            sub_dir = tdir / f"{idx}_{tid}"
            xwmas = list(sub_dir.rglob("*.xwma"))
            if not xwmas:
                raise RuntimeError(f"No .xwma extracted from {tid}")
            part_wav = tdir / f"{idx}_{tid}.wav"
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-i", str(xwmas[0]), "-ar", "44100", "-ac", "1", str(part_wav)],
                check=True,
                capture_output=True,
            )
            wav_parts.append(part_wav)

        # Combine if multi-part (e.g. ガッ！ + 0.35s pause + しまった……っ)
        combined_wav = tdir / "combined.wav"
        if len(wav_parts) == 1:
            combined_wav = wav_parts[0]
        else:
            sil_wav = tdir / "sil.wav"
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "0.35", str(sil_wav)],
                check=True,
                capture_output=True,
            )
            concat_txt = tdir / "concat.txt"
            lines = []
            for i, wp in enumerate(wav_parts):
                lines.append(f"file '{wp.as_posix()}'")
                if i + 1 < len(wav_parts):
                    lines.append(f"file '{sil_wav.as_posix()}'")
            concat_txt.write_text("\n".join(lines), encoding="utf-8")
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(combined_wav)],
                check=True,
                capture_output=True,
            )

        # Loudness normalize (-16 LUFS) -> WAV (for exact RMS) and MP3 (96k mono, crisp & lightweight!)
        norm_wav = tdir / "norm.wav"
        out_mp3 = APP_VOICES_DIR / f"{voice_id}.mp3"
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error", "-i", str(combined_wav),
                "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                "-ar", "44100", "-ac", "1", str(norm_wav),
            ],
            check=True,
            capture_output=True,
        )
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error", "-i", str(norm_wav),
                "-codec:a", "libmp3lame", "-b:a", "96k", str(out_mp3),
            ],
            check=True,
            capture_output=True,
        )
        dur, rms_30fps = compute_rms_30fps(norm_wav)

    return {
        "id": voice_id,
        "category": category,
        "expression": expression,
        "speaker": "kurisu",
        "language": "Japanese",
        "source": "2009_original",
        "sourceTag": "2009原版",
        "gameVoiceId": "+".join(tlist),
        "text": jp_text,
        "subtitle": jp_text,
        "subtitleCn": subtitle_cn,
        "file": f"{voice_id}.mp3",
        "duration": dur,
        "rms_30fps": rms_30fps,
    }


def main():
    parser = argparse.ArgumentParser(description="Extract 100 official 2009 Kurisu voices and merge with unique AI voices.")
    parser.add_argument("--patch-dir", type=Path, default=DEFAULT_PATCH_DIR)
    args = parser.parse_args()
    patch_dir = args.patch_dir

    t0 = time.time()
    assert len(CURATED_100) == 120, f"Expected 120 curated voices, got {len(CURATED_100)}"
    ids_seen = [x[0] for x in CURATED_100]
    assert len(ids_seen) == len(set(ids_seen)), "Duplicate voice_id in CURATED_100!"

    # Load 2009 patch manifest and payload file map
    rm = json.loads((patch_dir / "replacement-manifest.json").read_text(encoding="utf-8"))
    jp_by_target = {it["target"]: clean_jp(it["japanese"]) for it in rm["items"]}
    payload_map = {p.name: p for p in (patch_dir / "payload").rglob("*") if p.is_file()}
    print(f"Loaded {len(jp_by_target)} 2009 manifest items and {len(payload_map)} payload PSB files.")

    # Verify all targets exist
    tasks = []
    for vid, tgt, cat, expr, cn in CURATED_100:
        tlist = tgt if isinstance(tgt, list) else [tgt]
        jp_parts = []
        for t in tlist:
            if t not in jp_by_target:
                raise KeyError(f"Target {t} not found in replacement-manifest.json!")
            if t not in payload_map:
                raise FileNotFoundError(f"Target {t} not found in payload/!")
            jp_parts.append(jp_by_target[t])
        jp_text = "……".join(jp_parts) if len(jp_parts) > 1 else jp_parts[0]
        tasks.append((vid, tgt, cat, expr, cn, jp_text, patch_dir, payload_map))

    # Load existing AI manifest to retain non-duplicated desktop-pet / Amadeus / Agent clips
    existing_manifest = json.loads((APP_VOICES_DIR / "voices_manifest.json").read_text(encoding="utf-8"))
    kept_ai = []
    for v in existing_manifest["voices"]:
        if v["id"] in KEEP_AI_IDS:
            v_copy = dict(v)
            v_copy["source"] = "ai_tts"
            v_copy["sourceTag"] = "AI专属"
            kept_ai.append(v_copy)

    print(f"Extracting & transcoding 100 official 2009 Asami Imai clips (keeping {len(kept_ai)} unique AI clips)...")
    official_entries = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        for res in ex.map(extract_one_voice, tasks):
            official_entries.append(res)

    # Attach situational tags onto each voice entry for offline AI-brain matching
    id_to_situations: dict[str, list[str]] = {}
    for stag, vids in SITUATION_TAGS.items():
        for vid in vids:
            id_to_situations.setdefault(vid, []).append(stag)
    for e in official_entries:
        if e["id"] in id_to_situations:
            e["situations"] = id_to_situations[e["id"]]

    # Combine: 120 official 2009 voices + 10 unique non-duplicated AI clips (130 total!)
    all_voices = official_entries + kept_ai
    total_mp3_mb = sum((APP_VOICES_DIR / v["file"]).stat().st_size for v in all_voices) / 1e6

    new_manifest = {
        "model_id": "Steins;Gate 2009 Official (Asami Imai) + Qwen3-TTS Unique Events",
        "gradio_endpoint": existing_manifest.get("gradio_endpoint", ""),
        "count": len(all_voices),
        "official_2009_count": len(official_entries),
        "ai_unique_count": len(kept_ai),
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "voices": all_voices,
    }
    manifest_text = json.dumps(new_manifest, indent=2, ensure_ascii=False)
    (APP_VOICES_DIR / "voices_manifest.json").write_text(manifest_text, encoding="utf-8")

    # Sync lightweight mirror to 06_Runtime_Models/voices/
    RUNTIME_VOICES_DIR.mkdir(parents=True, exist_ok=True)
    (RUNTIME_VOICES_DIR / "voices_manifest.json").write_text(manifest_text, encoding="utf-8")
    for v in official_entries:
        shutil.copy2(APP_VOICES_DIR / v["file"], RUNTIME_VOICES_DIR / v["file"])

    print(
        f"DONE in {time.time() - t0:.1f}s! Total={len(all_voices)} "
        f"(100 official 2009 original + {len(kept_ai)} unique AI), total MP3 size={total_mp3_mb:.2f} MB!"
    )


if __name__ == "__main__":
    main()

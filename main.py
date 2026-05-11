import os
import json
import random
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
from gtts import gTTS

# ==================== SOZLAMLAR ====================
TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
if not TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN environment variable is not set!")

POINTS_TO_ADVANCE = 140
DATA_FILE = "users.json"
AUDIO_DIR = "audio"

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ==================== 4 TA GURUH — 56 TA FE'L ====================
VERBS = {
    1: [
        ("be", "was / were", "been", "bo'lmoq"),
        ("go", "went", "gone", "bormoq"),
        ("do", "did", "done", "qilmoq"),
        ("have", "had", "had", "ega bo'lmoq"),
        ("say", "said", "said", "aytmoq"),
        ("get", "got", "got", "olmoq"),
        ("make", "made", "made", "yasamoq, qilmoq"),
        ("come", "came", "come", "kelmoq"),
        ("know", "knew", "known", "bilmoq"),
        ("see", "saw", "seen", "ko'rmoq"),
        ("give", "gave", "given", "bermoq"),
        ("take", "took", "taken", "olmoq, olib bormoq"),
        ("think", "thought", "thought", "o'ylamoq"),
        ("find", "found", "found", "topmoq"),
    ],
    2: [
        ("buy", "bought", "bought", "sotib olmoq"),
        ("bring", "brought", "brought", "olib kelmoq"),
        ("feel", "felt", "felt", "his qilmoq"),
        ("keep", "kept", "kept", "saqlamoq"),
        ("leave", "left", "left", "ketmoq, tashlab ketmoq"),
        ("meet", "met", "met", "uchrashmoq"),
        ("pay", "paid", "paid", "to'lamoq"),
        ("tell", "told", "told", "aytib bermoq"),
        ("sell", "sold", "sold", "sotmoq"),
        ("hear", "heard", "heard", "eshitmoq"),
        ("read", "read", "read", "o'qimoq"),
        ("put", "put", "put", "qo'ymoq"),
        ("sit", "sat", "sat", "o'tirmoq"),
        ("lose", "lost", "lost", "yo'qotmoq"),
    ],
    3: [
        ("begin", "began", "begun", "boshlamoq"),
        ("break", "broke", "broken", "sindirmoq"),
        ("choose", "chose", "chosen", "tanlamoq"),
        ("drink", "drank", "drunk", "ichmoq"),
        ("drive", "drove", "driven", "haydamoq"),
        ("eat", "ate", "eaten", "yemoq"),
        ("fly", "flew", "flown", "uchmoq"),
        ("forget", "forgot", "forgotten", "unutmoq"),
        ("run", "ran", "run", "yugurmoq"),
        ("speak", "spoke", "spoken", "gaplashmoq"),
        ("write", "wrote", "written", "yozmoq"),
        ("ride", "rode", "ridden", "minmoq"),
        ("swim", "swam", "swum", "suzmoq"),
        ("sing", "sang", "sung", "kuylamoq"),
    ],
    4: [
        ("cost", "cost", "cost", "turmoq (narx)"),
        ("hurt", "hurt", "hurt", "og'ritmoq"),
        ("shut", "shut", "shut", "yopmoq"),
        ("sleep", "slept", "slept", "uxlamoq"),
        ("stand", "stood", "stood", "turmoq"),
        ("teach", "taught", "taught", "o'qitmoq"),
        ("throw", "threw", "thrown", "otmoq"),
        ("understand", "understood", "understood", "tushunmoq"),
        ("wake", "woke", "woken", "uyg'onmoq"),
        ("wear", "wore", "worn", "kiymoq"),
        ("win", "won", "won", "yutmoq"),
        ("mean", "meant", "meant", "anglatmoq"),
        ("show", "showed", "shown", "ko'rsatmoq"),
        ("shine", "shone", "shone", "porlamoq"),
    ]
}

# ==================== YORDAMCHI FUNKSIYALAR ====================
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def save_data(data):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def get_user(user_id, data):
    uid = str(user_id)
    if uid not in data:
        data[uid] = {
            "name": "",
            "group": 1,
            "scores": {"1": 0, "2": 0, "3": 0, "4": 0},
            "correct": 0,
            "total": 0
        }
        save_data(data)
    return data[uid]

def get_audio(word):
    if not os.path.exists(AUDIO_DIR):
        os.makedirs(AUDIO_DIR)
    safe = word.replace('/', '_').replace(' ', '_')
    path = os.path.join(AUDIO_DIR, f"{safe}.mp3")
    if not os.path.exists(path):
        try:
            tts = gTTS(text=word.split('/')[0].strip(), lang='en')
            tts.save(path)
        except Exception:
            return None
    return path

def make_progress_bar(score, max_score=POINTS_TO_ADVANCE):
    filled = min(score // 10, max_score // 10)
    if filled < 0:
        filled = 0
    empty = (max_score // 10) - filled
    return "█" * filled + "░" * empty

def get_verb_card(group, idx):
    inf, past, part, uz = VERBS[group][idx]
    same = " ✅" if past == part else ""
    return (
        f"📘 *{inf.upper()}*{same}\n\n"
        f"1-shakl: `{inf}`\n"
        f"2-shakl: `{past}`\n"
        f"3-shakl: `{part}`\n"
        f"O'zbekcha: _{uz}_"
    )

# ==================== ASOSIY MENYU ====================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    db = load_data()
    user = get_user(user_id, db)
    if not user["name"]:
        user["name"] = update.effective_user.first_name or "Do'st"
        save_data(db)
    
    text = (
        f"👋 Salom, {user['name']}!\n\n"
        f"🎯 *Irregular Verbs* — oson va tez yodlash boti!\n"
        f"📚 Siz hozir *{user['group']}-guruh* dasiz.\n\n"
        f"Quyidagilardan birini tanlang:"
    )
    keyboard = [
        [InlineKeyboardButton("📖 Fe'llarni ko'rish", callback_data="learn"),
         InlineKeyboardButton("📝 Mashq qilish", callback_data="quiz")],
        [InlineKeyboardButton("📊 Natijam", callback_data="stats")],
    ]
    await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "📚 *Yordam*\n\n"
        "• *1-shakl* = Infinitive (asosiy shakl)\n"
        "• *2-shakl* = Past Simple (o'tgan zamon)\n"
        "• *3-shakl* = Past Participle (o'tgan zamon sifatdosh)\n\n"
        "Buyruqlar:\n"
        "/start — Bosh menyu\n"
        "/help — Bu yordam\n\n"
        "Har bir to'g'ri javob +5 ball. "
        f"*{POINTS_TO_ADVANCE} ball* to'plang va keyingi guruhga o'ting! 🎉"
    )
    await update.message.reply_text(text, parse_mode='Markdown')

# ==================== O'RGANISH (KARTA) ====================
async def learn_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    db = load_data()
    user = get_user(user_id, db)
    
    keyboard = []
    for g in range(1, 5):
        if g <= user['group']:
            keyboard.append([InlineKeyboardButton(f"🔓 {g}-guruh", callback_data=f"open_group_{g}")])
        else:
            keyboard.append([InlineKeyboardButton(f"🔒 {g}-guruh", callback_data=f"locked_group_{g}")])
    keyboard.append([InlineKeyboardButton("🏠 Bosh menyu", callback_data="home")])
    
    await query.edit_message_text(
        "📖 *Qaysi guruhni ko'rmoqchisiz?*\n\n"
        "🔓 = Ochiq\n"
        "🔒 = Qulflangan (avval oldingi guruhni yodlang)",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def locked_group(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    group = int(query.data.split("_")[-1])
    await query.edit_message_text(
        f"🔒 *{group}-guruh hali qulflangan!*\n\n"
        f"Avval *{group-1}-guruh* ni to'liq yodlab, "
        f"*{POINTS_TO_ADVANCE} ball* to'plang. "
        f"Keyin {group}-guruh ochiladi.",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("📝 Mashq qilish", callback_data="quiz")],
            [InlineKeyboardButton("🏠 Bosh menyu", callback_data="home")]
        ]),
        parse_mode='Markdown'
    )

async def show_group(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    group = int(query.data.split("_")[-1])
    
    verbs = VERBS[group]
    keyboard = []
    row = []
    for i, (inf, _, _, _) in enumerate(verbs):
        row.append(InlineKeyboardButton(inf, callback_data=f"card_{group}_{i}"))
        if len(row) == 3:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)
    keyboard.append([
        InlineKeyboardButton("🔙 Guruhlar", callback_data="learn"),
        InlineKeyboardButton("🏠 Bosh menyu", callback_data="home")
    ])
    
    await query.edit_message_text(
        f"📗 *{group}-guruh* — so'zni tanlang:\n"
        f"So'zni bosing, 3 ta shakli va talaffuzi chiqadi.",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def show_card(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    _, group, idx = query.data.split("_")
    group, idx = int(group), int(idx)
    
    text = get_verb_card(group, idx)
    inf, past, part, uz = VERBS[group][idx]
    
    # 3 ta shaklning ham talaffuzi
    for word in [inf, past.split('/')[0].strip(), part]:
        audio = get_audio(word)
        if audio and os.path.exists(audio):
            await query.message.reply_audio(audio=open(audio, 'rb'), caption=f"🔊 {word}")
    
    keyboard = [
        [InlineKeyboardButton("🔙 Ro'yxat", callback_data=f"open_group_{group}"),
         InlineKeyboardButton("🏠 Bosh menyu", callback_data="home")]
    ]
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')

# ==================== MASHQ (BIR SO'ZNI YODLATISH) ====================
async def start_quiz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    db = load_data()
    user = get_user(user_id, db)
    group = user['group']
    
    shuffled = list(range(len(VERBS[group])))
    random.shuffle(shuffled)
    
    context.user_data['quiz'] = {
        'group': group,
        'score': 0,
        'q_count': 0,
        'active': True,
        'verb_order': shuffled,
        'current_verb_idx': 0,
        'current_step': 1,
    }
    
    await query.edit_message_text(
        f"📝 *Mashq boshlandi!*\n"
        f"📌 Guruh: *{group}*\n"
        f"✅ Har to'g'ri javob: *+5 ball*\n"
        f"🎯 Keyingi guruhga o'tish: *{POINTS_TO_ADVANCE} ball*\n\n"
        f"Men bir fe'l beraman, siz 2-shaklini topasiz.\n"
        f"Ketdik! 🚀",
        parse_mode='Markdown'
    )
    await send_quiz_question(query, context, user)

async def send_quiz_question(query, context, user):
    quiz = context.user_data.get('quiz')
    if not quiz or not quiz['active']:
        return
    
    group = quiz['group']
    verb_idx = quiz['verb_order'][quiz['current_verb_idx']]
    inf, past, part, uz = VERBS[group][verb_idx]
    step = quiz['current_step']
    
    all_verbs = []
    for g in VERBS.values():
        all_verbs.extend(g)
    
    if step == 1:
        question = f"📌 *{inf.upper()}* — *2-shakli* nima?"
        correct = past
        wrong_pool = [v[1] for v in all_verbs if v[1] != past]
    elif step == 2:
        question = f"📌 *{inf.upper()}* — *3-shakli* nima?"
        correct = part
        wrong_pool = [v[2] for v in all_verbs if v[2] != part]
    else:
        question = f"📌 _{uz}_ — *1-shakli* nima?"
        correct = inf
        wrong_pool = [v[0] for v in all_verbs if v[0] != inf]
    
    wrong = random.sample(wrong_pool, min(3, len(wrong_pool)))
    options = wrong + [correct]
    random.shuffle(options)
    quiz['correct'] = options.index(correct)
    quiz['answer'] = correct
    quiz['q_count'] += 1
    
    keyboard = [[InlineKeyboardButton(opt, callback_data=f"ans_{i}")] for i, opt in enumerate(options)]
    keyboard.append([InlineKeyboardButton("🛑 Tugatish", callback_data="stop_quiz")])
    
    await query.message.reply_text(
        f"❓ *Savol {quiz['q_count']}*\n\n{question}\n\n"
        f"🏆 Joriy test: {quiz['score']} ball",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def handle_answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    quiz = context.user_data.get('quiz')
    if not quiz or not quiz['active']:
        return
    
    user_id = str(update.effective_user.id)
    db = load_data()
    user = get_user(user_id, db)
    selected = int(query.data.split("_")[1])
    correct_idx = quiz['correct']
    
    group = quiz['group']
    verb_idx = quiz['verb_order'][quiz['current_verb_idx']]
    inf, past, part, uz = VERBS[group][verb_idx]
    
    if selected == correct_idx:
        quiz['score'] += 5
        user['correct'] += 1
        user['scores'][str(group)] += 5
        result = "✅ *Ajoyib! To'g'ri!* 🎉"
        
        if quiz['current_step'] < 3:
            quiz['current_step'] += 1
            next_action = "next_step"
        else:
            quiz['current_verb_idx'] += 1
            quiz['current_step'] = 1
            if quiz['current_verb_idx'] >= len(VERBS[group]):
                random.shuffle(quiz['verb_order'])
                quiz['current_verb_idx'] = 0
            next_action = "next_verb"
    else:
        result = f"❌ *Noto'g'ri!*\nTo'g'ri javob: `{quiz['answer']}`"
        next_action = "retry"
    
    user['total'] += 1
    save_data(db)
    
    g = user['group']
    g_score = user['scores'][str(g)]
    
    advanced = False
    if g < 4 and g_score >= POINTS_TO_ADVANCE:
        user['group'] += 1
        save_data(db)
        advanced = True
    
    if advanced:
        await query.edit_message_text(
            f"{result}\n\n"
            f"🎉 *TABRIKLAYMIZ!*\n"
            f"Siz *{user['group']}-guruh* ga o'tdingiz! 🆕\n\n"
            f"Yangi fe'llarni o'rganing!",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🏠 Bosh menyu", callback_data="home")]]),
            parse_mode='Markdown'
        )
        quiz['active'] = False
        return
    
    bar = make_progress_bar(g_score)
    
    if next_action == "next_step":
        await query.edit_message_text(
            f"{result}\n\n"
            f"📊 Test balli: *{quiz['score']}*\n"
            f"🎯 {g}-guruh: *{g_score}/{POINTS_TO_ADVANCE}* {bar}\n\n"
            f"Endi shu so'zning keyingi shaklini toping! ⬇️",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("➡️ Davom etish", callback_data="next_q")]]),
            parse_mode='Markdown'
        )
    elif next_action == "next_verb":
        await query.edit_message_text(
            f"{result}\n\n"
            f"📊 Test balli: *{quiz['score']}*\n"
            f"🎯 {g}-guruh: *{g_score}/{POINTS_TO_ADVANCE}* {bar}\n\n"
            f"✅ *{inf}* so'zi tugadi!\n"
            f"Keyingi so'zga o'tamiz:",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("➡️ Keyingi so'z", callback_data="next_q")]]),
            parse_mode='Markdown'
        )
    else:
        await query.edit_message_text(
            f"{result}\n\n"
            f"📊 Test balli: *{quiz['score']}*\n"
            f"🎯 {g}-guruh: *{g_score}/{POINTS_TO_ADVANCE}* {bar}\n\n"
            f"Qayta urinib ko'ring:",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔄 Qayta", callback_data="next_q")]]),
            parse_mode='Markdown'
        )

async def next_question(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    db = load_data()
    user = get_user(user_id, db)
    await send_quiz_question(query, context, user)

async def stop_quiz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data['quiz'] = {'active': False}
    await query.edit_message_text(
        "🛑 Mashq tugatildi. Natijalar saqlandi!",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🏠 Bosh menyu", callback_data="home")]])
    )

# ==================== STATISTIKA ====================
async def show_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    db = load_data()
    user = get_user(user_id, db)
    
    text = "📊 *Sizning natijalaringiz*\n\n"
    for g in range(1, 5):
        sc = user['scores'][str(g)]
        st = "🔓" if g <= user['group'] else "🔒"
        bar = make_progress_bar(sc)
        text += f"{st} *{g}-guruh:* {sc}/{POINTS_TO_ADVANCE} {bar}\n"
    
    acc = 0
    if user['total'] > 0:
        acc = (user['correct'] / user['total']) * 100
    
    text += f"\n✅ To'g'ri: {user['correct']}\n"
    text += f"📋 Jami: {user['total']}\n"
    text += f"🎯 Aniqlik: {acc:.0f}%"
    
    await query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🏠 Bosh menyu", callback_data="home")]]),
        parse_mode='Markdown'
    )

# ==================== BOSH MENYUGA QAYTISH ====================
async def go_home(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    db = load_data()
    user = get_user(user_id, db)
    
    text = (
        f"👋 Salom, {user['name']}!\n\n"
        f"🎯 *Irregular Verbs*\n"
        f"📚 Siz hozir *{user['group']}-guruh* dasiz.\n\n"
        f"Quyidagilardan birini tanlang:"
    )
    keyboard = [
        [InlineKeyboardButton("📖 Fe'llarni ko'rish", callback_data="learn"),
         InlineKeyboardButton("📝 Mashq qilish", callback_data="quiz")],
        [InlineKeyboardButton("📊 Natijam", callback_data="stats")],
    ]
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode='Markdown')

# ==================== ASOSIY FUNKSIYA ====================
def main():
    app = Application.builder().token(TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    
    app.add_handler(CallbackQueryHandler(learn_menu, pattern="^learn$"))
    app.add_handler(CallbackQueryHandler(locked_group, pattern="^locked_group_"))
    app.add_handler(CallbackQueryHandler(show_group, pattern="^open_group_"))
    app.add_handler(CallbackQueryHandler(show_card, pattern="^card_"))
    app.add_handler(CallbackQueryHandler(start_quiz, pattern="^quiz$"))
    app.add_handler(CallbackQueryHandler(handle_answer, pattern="^ans_"))
    app.add_handler(CallbackQueryHandler(next_question, pattern="^next_q$"))
    app.add_handler(CallbackQueryHandler(stop_quiz, pattern="^stop_quiz$"))
    app.add_handler(CallbackQueryHandler(show_stats, pattern="^stats$"))
    app.add_handler(CallbackQueryHandler(go_home, pattern="^home$"))
    
    print("🤖 Bot ishga tushdi!")
    app.run_polling()

if __name__ == "__main__":
    main()

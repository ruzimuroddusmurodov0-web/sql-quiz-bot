import random
import os
from dotenv import load_dotenv

load_dotenv()
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Poll,
    Update,
    ReplyKeyboardMarkup,
    KeyboardButton,
)
from telegram.ext import (
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    PollAnswerHandler,
    filters,
)

# BotFather bergan tokenni shu yerga qo'ying (qo'shtirnoq ichiga)
TOKEN = os.getenv("BOT_TOKEN")

# Har bir savol: (savol, [4 ta variant], to'g'ri javob raqami (0 dan boshlanadi), izoh)
QUESTIONS = [
    (
        "Qatorlarni guruhlab, har guruh uchun yig'indi yoki o'rtacha hisoblash uchun nima ishlatiladi?",
        ["GROUP BY", "ORDER BY", "WHERE", "LIMIT"],
        0,
        "GROUP BY qatorlarni guruhlaydi, SUM/AVG/COUNT esa har guruh uchun hisoblaydi.",
    ),
    (
        "Guruhlangan natijani shart bo'yicha filtrlash uchun qaysi kalit so'z ishlatiladi?",
        ["WHERE", "HAVING", "LIMIT", "DISTINCT"],
        1,
        "WHERE guruhlashdan oldin, HAVING guruhlashdan keyin filtrlaydi.",
    ),
    (
        "Eng katta 5 ta balansni olish uchun qaysi yozuv to'g'ri?",
        [
            "ORDER BY balance DESC LIMIT 5",
            "ORDER BY balance ASC LIMIT 5",
            "GROUP BY balance LIMIT 5",
            "WHERE balance = MAX LIMIT 5",
        ],
        0,
        "DESC kattadan kichikka saralaydi, LIMIT 5 esa faqat birinchi 5 tasini oladi.",
    ),
    (
        "Faqat ikkala jadvalda ham mos keladigan qatorlarni qaytaradigan JOIN qaysi?",
        ["INNER JOIN", "LEFT JOIN", "CROSS JOIN", "FULL JOIN"],
        0,
        "INNER JOIN faqat mos keladigan qatorlarni qoldiradi.",
    ),
    (
        "Hech qachon kredit olmagan mijozlarni topish uchun nima qilinadi?",
        [
            "LEFT JOIN qilib, kredit jadvalidagi id IS NULL bo'lganlarni olish",
            "INNER JOIN qilib, id IS NULL bo'lganlarni olish",
            "GROUP BY qilib COUNT(*) ni olish",
            "ORDER BY id DESC qilish",
        ],
        0,
        "LEFT JOIN mijozning hamma qatorini saqlaydi, mos kredit bo'lmasa NULL chiqadi.",
    ),
    (
        "CTE qaysi kalit so'z bilan boshlanadi?",
        ["WITH", "CASE", "OVER", "VIEW"],
        0,
        "WITH nom AS (SELECT ...) ko'rinishida yoziladi.",
    ),
    (
        "Har bir guruh ichida qatorlarga o'rin (rank) berish uchun qaysi yozuv to'g'ri?",
        [
            "RANK() OVER (PARTITION BY guruh ORDER BY qiymat DESC)",
            "GROUP BY guruh RANK qiymat",
            "ORDER BY RANK() guruh",
            "HAVING RANK() > 1",
        ],
        0,
        "PARTITION BY guruhlarga bo'ladi, ORDER BY esa tartibni beradi.",
    ),
    (
        "Oldingi qatorning (masalan, o'tgan yilning) qiymatini joriy qator yonida ko'rish uchun qaysi funksiya ishlatiladi?",
        ["LAG", "LEAD", "SUM", "COUNT"],
        0,
        "LAG oldingi qatorni, LEAD keyingi qatorni ko'rsatadi.",
    ),
    (
        "CASE WHEN nima uchun ishlatiladi?",
        [
            "Shartga qarab turli qiymat qaytarish uchun",
            "Jadvallarni birlashtirish uchun",
            "Qatorlarni saralash uchun",
            "Jadvalni o'chirish uchun",
        ],
        0,
        "CASE WHEN shart bajarilsa bir qiymat, bajarilmasa boshqa qiymat beradi.",
    ),
    (
        "COUNT(*) va COUNT(ustun) farqi nima?",
        [
            "COUNT(ustun) NULL larni hisoblamaydi, COUNT(*) hamma qatorni sanaydi",
            "Farqi yo'q, ikkalasi bir xil",
            "COUNT(*) faqat NULL larni sanaydi",
            "COUNT(ustun) faqat takrorlanmaydigan qiymatlarni sanaydi",
        ],
        0,
        "COUNT(ustun) NULL qiymatlarni o'tkazib yuboradi.",
    ),
    (
        "Jadvaldagi barcha ustunlarni tanlash uchun qaysi yozuv ishlatiladi?",
        [
            "SELECT * FROM jadval",
            "SELECT ALL jadval",
            "GET * FROM jadval",
            "SHOW * FROM jadval",
        ],
        0,
        "* belgisi hamma ustunni bildiradi.",
    ),
    (
        "Ustundagi takrorlanmaydigan qiymatlarni olish uchun qaysi kalit so'z ishlatiladi?",
        ["DISTINCT", "DIFFERENT", "SINGLE", "ONLY"],
        0,
        "SELECT DISTINCT takroriy qiymatlarni olib tashlaydi.",
    ),
    (
        "Yoshi 18 dan katta bo'lgan qatorlarni olish uchun qaysi shart to'g'ri?",
        ["WHERE age > 18", "WHEN age > 18", "IF age > 18", "FILTER age > 18"],
        0,
        "Qatorlarni filtrlash uchun WHERE ishlatiladi.",
    ),
    (
        "Ismi 'A' harfi bilan boshlanadiganlarni topish uchun qaysi yozuv to'g'ri?",
        [
            "WHERE name LIKE 'A%'",
            "WHERE name = 'A%'",
            "WHERE name LIKE '%A'",
            "WHERE name STARTS 'A'",
        ],
        0,
        "% belgisi istalgan belgilar ketma-ketligini bildiradi. LIKE 'A%' A bilan boshlanadiganlarni topadi.",
    ),
    (
        "Shahri Toshkent, Samarqand yoki Buxoro bo'lganlarni olishning to'g'ri yo'li qaysi?",
        [
            "WHERE city IN ('Toshkent', 'Samarqand', 'Buxoro')",
            "WHERE city BETWEEN 'Toshkent' AND 'Buxoro'",
            "WHERE city CONTAINS ('Toshkent', 'Samarqand', 'Buxoro')",
            "WHERE city ALL ('Toshkent', 'Samarqand', 'Buxoro')",
        ],
        0,
        "IN ro'yxatdagi qiymatlardan biriga teng bo'lganlarni oladi.",
    ),
    (
        "Balansi 1000 dan 5000 gacha (chegaralar ham kiradi) bo'lganlarni olish uchun?",
        [
            "WHERE balance BETWEEN 1000 AND 5000",
            "WHERE balance BETWEEN 1000, 5000",
            "WHERE balance IN 1000 TO 5000",
            "WHERE balance FROM 1000 TO 5000",
        ],
        0,
        "BETWEEN chegaralarni ham o'z ichiga oladi.",
    ),
    (
        "Telefon raqami kiritilmagan (NULL) qatorlarni topish uchun qaysi yozuv to'g'ri?",
        [
            "WHERE phone IS NULL",
            "WHERE phone = NULL",
            "WHERE phone == NULL",
            "WHERE phone EMPTY",
        ],
        0,
        "NULL bilan = ishlamaydi. NULL ni tekshirish uchun IS NULL ishlatiladi.",
    ),
    (
        "NULL qiymat o'rniga 0 chiqarish uchun qaysi funksiya ishlatiladi?",
        ["COALESCE(balance, 0)", "NULLIF(balance, 0)", "COUNT(balance, 0)", "MAX(balance, 0)"],
        0,
        "COALESCE birinchi NULL bo'lmagan qiymatni qaytaradi.",
    ),
    (
        "ORDER BY ustun yozilsa (ASC yoki DESC yozilmasa), saralash qanday bo'ladi?",
        [
            "Kichikdan kattaga (ASC)",
            "Kattadan kichikka (DESC)",
            "Saralanmaydi",
            "Tasodifiy tartibda",
        ],
        0,
        "ASC odatiy (default) tartib: kichikdan kattaga.",
    ),
    (
        "Ustunga yangi nom (alias) berish uchun qaysi kalit so'z ishlatiladi?",
        ["AS", "NAME", "RENAME", "ALIAS"],
        0,
        "Masalan: SELECT balance AS qoldiq.",
    ),
    (
        "Hisoblardagi o'rtacha balansni topish uchun qaysi yozuv to'g'ri?",
        [
            "SELECT AVG(balance) FROM accounts",
            "SELECT MEAN(balance) FROM accounts",
            "SELECT AVERAGE(balance) FROM accounts",
            "SELECT MID(balance) FROM accounts",
        ],
        0,
        "O'rtacha qiymat uchun AVG funksiyasi ishlatiladi.",
    ),
    (
        "Kreditlar ichida eng kichik summani topish uchun qaysi funksiya ishlatiladi?",
        ["MIN(amount)", "MAX(amount)", "SUM(amount)", "COUNT(amount)"],
        0,
        "MIN eng kichik, MAX eng katta qiymatni beradi.",
    ),
    (
        "Nechta noyob (takrorlanmaydigan) mijoz borligini sanash uchun qaysi yozuv to'g'ri?",
        [
            "COUNT(DISTINCT customer_id)",
            "DISTINCT COUNT(customer_id)",
            "COUNT(customer_id) ONLY UNIQUE",
            "SUM(DISTINCT customer_id)",
        ],
        0,
        "COUNT ichida DISTINCT yozilsa, takroriy qiymatlar bir marta sanaladi.",
    ),
    (
        "SQL so'rov qismlari qaysi tartibda yoziladi?",
        [
            "SELECT, FROM, WHERE, GROUP BY, HAVING, ORDER BY",
            "SELECT, FROM, GROUP BY, WHERE, HAVING, ORDER BY",
            "FROM, SELECT, WHERE, ORDER BY, GROUP BY, HAVING",
            "SELECT, WHERE, FROM, HAVING, GROUP BY, ORDER BY",
        ],
        0,
        "To'g'ri tartib: SELECT, FROM, WHERE, GROUP BY, HAVING, ORDER BY.",
    ),
    (
        "Qaysi filialda 100 tadan ko'p mijoz borligini topish uchun qaysi yozuv to'g'ri?",
        [
            "GROUP BY branch_id HAVING COUNT(*) > 100",
            "WHERE COUNT(*) > 100",
            "GROUP BY branch_id WHERE COUNT(*) > 100",
            "ORDER BY COUNT(*) > 100",
        ],
        0,
        "Agregat funksiya (COUNT) shartini WHERE emas, HAVING da yozamiz.",
    ),
    (
        "LEFT JOIN nimani qaytaradi?",
        [
            "Chap jadvalning hamma qatorlarini, mos kelmasa o'ngdan NULL",
            "Faqat ikkala jadvalda mos keladigan qatorlarni",
            "O'ng jadvalning hamma qatorlarini",
            "Faqat mos kelmaydigan qatorlarni",
        ],
        0,
        "LEFT JOIN chap jadvaldagi hech bir qatorni yo'qotmaydi.",
    ),
    (
        "JOIN da jadvallarni bog'lash sharti qaysi kalit so'z bilan yoziladi?",
        ["ON", "WITH", "BY", "WHEN"],
        0,
        "Masalan: JOIN customers ON accounts.customer_id = customers.id.",
    ),
    (
        "Ikki so'rov natijasini birlashtirib, takroriy qatorlarni olib tashlash uchun nima ishlatiladi?",
        ["UNION", "UNION ALL", "JOIN", "GROUP"],
        0,
        "UNION takrorlarni olib tashlaydi, UNION ALL esa hammasini qoldiradi.",
    ),
    (
        "Balansi o'rtachadan katta hisoblarni topish uchun qaysi yozuv to'g'ri?",
        [
            "WHERE balance > (SELECT AVG(balance) FROM accounts)",
            "WHERE balance > AVG(balance)",
            "WHERE balance > AVG",
            "HAVING balance > AVG(balance)",
        ],
        0,
        "Ichki so'rov (subquery) o'rtachani hisoblab beradi, tashqi so'rov u bilan solishtiradi.",
    ),
    (
        "Har bir qatorga 1, 2, 3 kabi takrorlanmaydigan raqam berish uchun qaysi funksiya ishlatiladi?",
        [
            "ROW_NUMBER() OVER (ORDER BY ...)",
            "COUNT() OVER (ORDER BY ...)",
            "RANK(1, 2, 3)",
            "NUMBER(ORDER BY ...)",
        ],
        0,
        "ROW_NUMBER har qatorga noyob tartib raqamini beradi.",
    ),
    (
        "Ikkita qator 1-o'rinni bo'lishsa, RANK() keyingi qatorga qaysi o'rinni beradi?",
        ["3", "2", "1", "4"],
        0,
        "RANK o'rinni o'tkazib yuboradi: 1, 1, 3. DENSE_RANK esa 1, 1, 2 beradi.",
    ),
    (
        "O'rinlarni o'tkazib yubormasdan (1, 1, 2, 3) beradigan funksiya qaysi?",
        ["DENSE_RANK()", "RANK()", "ROW_NUMBER()", "COUNT()"],
        0,
        "DENSE_RANK o'rinlar orasida bo'shliq qoldirmaydi.",
    ),
    (
        "Window funksiyada PARTITION BY nima qiladi?",
        [
            "Qatorlarni guruhlarga bo'ladi, lekin qatorlarni birlashtirmaydi",
            "Qatorlarni guruhlab, bittaga qisqartiradi",
            "Qatorlarni kattadan kichikka saralaydi",
            "Natijani fayllarga bo'lib saqlaydi",
        ],
        0,
        "PARTITION BY har guruh ichida alohida hisoblash imkonini beradi.",
    ),
    (
        "Kumulyativ (o'sib boruvchi) yig'indini hisoblash uchun qaysi yozuv to'g'ri?",
        [
            "SUM(amount) OVER (ORDER BY date)",
            "SUM(amount) GROUP BY date",
            "COUNT(amount) OVER (date)",
            "TOTAL(amount) OVER (date)",
        ],
        0,
        "OVER ichida ORDER BY bilan yig'indi qator-qator o'sib boradi.",
    ),
    (
        "Keyingi qatorning qiymatini ko'rish uchun qaysi funksiya ishlatiladi?",
        ["LEAD", "LAG", "FIRST_VALUE", "NEXT"],
        0,
        "LEAD keyingi qatorni, LAG oldingi qatorni ko'rsatadi.",
    ),
    (
        "Oddiy VIEW (ko'rinish) nima?",
        [
            "Saqlangan so'rov, u virtual jadval kabi ishlaydi",
            "Jadvalning to'liq nusxasi",
            "Jadvalni o'chiruvchi buyruq",
            "Ustunlarni tezlashtiruvchi indeks",
        ],
        0,
        "Oddiy VIEW ma'lumotni o'zida saqlamaydi, har safar so'rovni ishlatadi.",
    ),
    (
        "VIEW yaratish uchun qaysi yozuv to'g'ri?",
        [
            "CREATE VIEW nom AS SELECT ...",
            "CREATE TABLE VIEW nom ...",
            "MAKE VIEW nom AS ...",
            "NEW VIEW nom SELECT ...",
        ],
        0,
        "CREATE VIEW nom AS SELECT ... ko'rinishida yoziladi.",
    ),
    (
        "PRIMARY KEY nimani ta'minlaydi?",
        [
            "Qiymat noyob bo'ladi va NULL bo'la olmaydi",
            "Qiymat takrorlanishi mumkin",
            "Faqat NULL bo'lishi mumkin",
            "Ustun avtomatik saralanadi",
        ],
        0,
        "PRIMARY KEY har qatorni bir qiymatli qilib aniqlaydi.",
    ),
    (
        "FOREIGN KEY nima uchun kerak?",
        [
            "Bir jadvalni boshqa jadval bilan bog'lash uchun",
            "Ustunni noyob qilish uchun",
            "Jadvalni o'chirish uchun",
            "Qatorlarni saralash uchun",
        ],
        0,
        "FOREIGN KEY boshqa jadvaldagi PRIMARY KEY ga havola qiladi.",
    ),
    (
        "Jadvalga yangi qator qo'shish uchun qaysi yozuv to'g'ri?",
        [
            "INSERT INTO customers (name, city) VALUES ('Ali', 'Toshkent')",
            "ADD INTO customers (name, city) VALUES ('Ali', 'Toshkent')",
            "PUT customers (name, city) VALUES ('Ali', 'Toshkent')",
            "INSERT customers SET name = 'Ali', city = 'Toshkent'",
        ],
        0,
        "Yangi qator INSERT INTO ... VALUES (...) bilan qo'shiladi.",
    ),
    (
        "Faqat id = 5 bo'lgan mijozning shahrini o'zgartirish uchun qaysi yozuv to'g'ri?",
        [
            "UPDATE customers SET city = 'Samarqand' WHERE id = 5",
            "UPDATE customers city = 'Samarqand' WHERE id = 5",
            "CHANGE customers SET city = 'Samarqand' WHERE id = 5",
            "UPDATE customers SET city = 'Samarqand'",
        ],
        0,
        "WHERE yozilmasa, jadvaldagi hamma qator o'zgaradi. Ehtiyot bo'ling!",
    ),
    (
        "WHERE siz yozilgan DELETE FROM customers; nima qiladi?",
        [
            "Hamma qatorlarni o'chiradi, jadval qoladi",
            "Jadvalning o'zini o'chiradi",
            "Hech narsa qilmaydi",
            "Faqat birinchi qatorni o'chiradi",
        ],
        0,
        "Jadvalning o'zini o'chirish uchun DROP TABLE ishlatiladi.",
    ),
    (
        "Sanadan yilni ajratib olish uchun (PostgreSQL) qaysi yozuv to'g'ri?",
        [
            "EXTRACT(YEAR FROM sana)",
            "GET_YEAR(sana)",
            "YEAR_OF(sana)",
            "SPLIT(sana, YEAR)",
        ],
        0,
        "EXTRACT sanadan yil, oy yoki kunni ajratib oladi.",
    ),
    (
        "CASE WHEN ... END da ELSE yozilmasa va hech bir shart bajarilmasa, natija nima bo'ladi?",
        ["NULL", "0", "Xato (error)", "Bo'sh matn ('')"],
        0,
        "ELSE bo'lmasa va shart bajarilmasa, CASE NULL qaytaradi.",
    ),
    (
        "PostgreSQL'da foiz hisoblaganda natija 0 chiqib qolsa (masalan 5/10), nima qilish kerak?",
        [
            "Sonlardan birini 100.0 yoki ::numeric ga o'tkazish",
            "ORDER BY qo'shish",
            "GROUP BY qo'shish",
            "LIMIT 1 yozish",
        ],
        0,
        "Butun sonlar bo'linsa natija ham butun son bo'ladi (5/10 = 0). 100.0 * 5 / 10 deb yozing.",
    ),
    (
        "Kreditlar ichida status = 'default' bo'lganlarning foizini hisoblash uchun qaysi yozuv to'g'ri?",
        [
            "100.0 * SUM(CASE WHEN status = 'default' THEN 1 ELSE 0 END) / COUNT(*)",
            "COUNT(status) * 100",
            "SUM(status) / 100",
            "MAX(status) / COUNT(*)",
        ],
        0,
        "CASE shartga mos qatorlarni 1 qiladi, SUM ularni sanaydi, COUNT(*) esa hammasiga bo'ladi.",
    ),
    (
        "Natijaning 11-qatoridan boshlab 10 ta qatorni olish uchun qaysi yozuv to'g'ri?",
        [
            "LIMIT 10 OFFSET 10",
            "LIMIT 11 OFFSET 10",
            "LIMIT 10 SKIP 10",
            "TOP 10 OFFSET 11",
        ],
        0,
        "OFFSET 10 dastlabki 10 qatorni o'tkazib yuboradi, LIMIT 10 keyingi 10 tasini oladi.",
    ),
    (
        "CTE ni oddiy ichki so'rovdan (subquery) afzal qiladigan asosiy sabab nima?",
        [
            "So'rov o'qishga oson bo'ladi va bir necha marta ishlatish mumkin",
            "CTE har doim tezroq ishlaydi",
            "CTE jadvalni o'zgartiradi",
            "CTE faqat bitta qator qaytaradi",
        ],
        0,
        "CTE murakkab so'rovni qismlarga bo'lib, tushunarli qiladi.",
    ),
    (
        "Sanani oy boshiga yaxlitlash uchun (PostgreSQL) qaysi funksiya ishlatiladi?",
        [
            "DATE_TRUNC('month', sana)",
            "ROUND(sana, 'month')",
            "MONTH_START(sana)",
            "TRIM(sana, 'month')",
        ],
        0,
        "DATE_TRUNC sanani oy, yil yoki kun boshiga keltiradi. Oylik hisobotlar uchun qulay.",
    ),
    (
        "GROUP BY va window funksiya (OVER) orasidagi asosiy farq nima?",
        [
            "Window funksiya qatorlarni qisqartirmaydi, GROUP BY qisqartiradi",
            "Window funksiya faqat matn bilan ishlaydi",
            "GROUP BY faqat raqam bilan ishlaydi",
            "Hech qanday farqi yo'q",
        ],
        0,
        "GROUP BY har guruhdan bitta qator qoldiradi, window funksiya esa hamma qatorni saqlaydi.",
    ),
]


START_TEXT = "🚀 Testni boshlash"
FINISH_TEXT = "🏁 Testni yakunlash"


def test_keyboard():
    return ReplyKeyboardMarkup(
        [[KeyboardButton(START_TEXT), KeyboardButton(FINISH_TEXT)]],
        resize_keyboard=True,
        one_time_keyboard=False,
        is_persistent=True,
    )


async def send_question(chat_id: int, context: ContextTypes.DEFAULT_TYPE):
    user_data = context.user_data
    if not user_data.get("test_active"):
        await context.bot.send_message(
            chat_id=chat_id,
            text="Avval 🚀 Testni boshlash tugmasini bosing.",
            reply_markup=test_keyboard(),
        )
        return

    navbat = user_data.get("navbat", [])
    if not navbat:
        await finish_test_by_chat(chat_id, context)
        return

    savol, variantlar, togri, izoh = QUESTIONS[navbat.pop()]
    user_data["navbat"] = navbat

    # Javob variantlarini aralashtiramiz va to‘g‘ri javob indeksini moslaymiz.
    juftlar = list(enumerate(variantlar))
    random.shuffle(juftlar)
    aralash = [matn for _, matn in juftlar]
    yangi_togri = next(i for i, (eski, _) in enumerate(juftlar) if eski == togri)

    tugma = InlineKeyboardMarkup(
        [[InlineKeyboardButton("Keyingi savol ➡️", callback_data="next")]]
    )
    message = await context.bot.send_poll(
        chat_id=chat_id,
        question=savol,
        options=aralash,
        type=Poll.QUIZ,
        correct_option_id=yangi_togri,
        explanation=izoh,
        is_anonymous=False,
        open_period=20,
        reply_markup=tugma,
    )

    # Poll javoblarini aynan shu foydalanuvchi va test urinishiga bog‘laymiz.
    polls = context.bot_data.setdefault("quiz_polls", {})
    polls[message.poll.id] = {
        "user_id": user_data["user_id"],
        "session_id": user_data["session_id"],
        "correct_option_id": yangi_togri,
    }


async def start_test(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    old_session = context.user_data.get("session_id", 0)
    context.user_data.clear()
    context.user_data.update({
        "user_id": user_id,
        "session_id": old_session + 1,
        "test_active": True,
        "navbat": random.sample(range(len(QUESTIONS)), len(QUESTIONS)),
        "answers": {},
    })
    await update.message.reply_text(
        f"Yangi test boshlandi! Jami {len(QUESTIONS)} ta savol bor.\n"
        "Testni istalgan payt 🏁 Testni yakunlash tugmasi bilan tugatishingiz mumkin.",
        reply_markup=test_keyboard(),
    )
    await send_question(update.effective_chat.id, context)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Salom! Bu SQL bo‘yicha test bot.\n"
        "🚀 Testni boshlash tugmasini bossangiz, yangi test boshlanadi.\n"
        "🏁 Testni yakunlash tugmasi natijangizni chiqaradi.",
        reply_markup=test_keyboard(),
    )


async def savol(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Eski /savol buyrug‘i ham ishlayveradi.
    if not context.user_data.get("test_active"):
        await start_test(update, context)
    else:
        await send_question(update.effective_chat.id, context)


async def keyingi(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not context.user_data.get("test_active"):
        await query.message.reply_text(
            "Bu test yakunlangan. Yangi test uchun 🚀 Testni boshlash tugmasini bosing.",
            reply_markup=test_keyboard(),
        )
        return
    await send_question(query.message.chat_id, context)


async def poll_answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    answer = update.poll_answer
    poll_info = context.bot_data.get("quiz_polls", {}).get(answer.poll_id)
    if not poll_info:
        return

    user = answer.user
    if not user or user.id != poll_info["user_id"]:
        return

    # Faqat hozirgi test urinishidagi javoblar hisobga olinadi.
    user_data = context.application.user_data.get(user.id)
    if not user_data or not user_data.get("test_active"):
        return
    if user_data.get("session_id") != poll_info["session_id"]:
        return

    answers = user_data.setdefault("answers", {})
    if answer.option_ids:
        answers[answer.poll_id] = answer.option_ids[0] == poll_info["correct_option_id"]
    else:
        answers.pop(answer.poll_id, None)


async def finish_test_by_chat(chat_id: int, context: ContextTypes.DEFAULT_TYPE):
    user_data = context.user_data
    if not user_data.get("test_active"):
        await context.bot.send_message(
            chat_id=chat_id,
            text="Hozir faol test yo‘q. Yangi test uchun 🚀 Testni boshlash tugmasini bosing.",
            reply_markup=test_keyboard(),
        )
        return

    answers = user_data.get("answers", {})
    attempted = len(answers)
    correct = sum(1 for is_correct in answers.values() if is_correct)
    incorrect = attempted - correct
    percent = round(correct / attempted * 100) if attempted else 0
    total = len(QUESTIONS)
    user_data["test_active"] = False

    await context.bot.send_message(
        chat_id=chat_id,
        text=(
            "📊 TEST NATIJASI\n\n"
            f"Javob berilgan savollar: {attempted}/{total}\n"
            f"To‘g‘ri javoblar: {correct}\n"
            f"Noto‘g‘ri javoblar: {incorrect}\n"
            f"Natija: {percent}%\n\n"
            "Yangi urinish uchun 🚀 Testni boshlash tugmasini bosing."
        ),
        reply_markup=test_keyboard(),
    )


async def finish_test(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await finish_test_by_chat(update.effective_chat.id, context)


class HealthCheck(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"SQL Quiz Bot is running!")

    def log_message(self, format, *args):
        pass


def main():
    if not TOKEN:
        raise ValueError("BOT_TOKEN topilmadi!")

    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(("0.0.0.0", port), HealthCheck)

    Thread(target=server.serve_forever, daemon=True).start()

    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("savol", savol))
    app.add_handler(CallbackQueryHandler(keyingi, pattern="^next$"))
    app.add_handler(PollAnswerHandler(poll_answer))
    app.add_handler(MessageHandler(filters.Regex(r"^🚀 Testni boshlash$"), start_test))
    app.add_handler(MessageHandler(filters.Regex(r"^🏁 Testni yakunlash$"), finish_test))

    print("SQL Quiz Bot ishga tushdi!")
    app.run_polling()


if __name__ == "__main__":
    main()
import logging
import os
from dotenv import load_dotenv

# .env file se variables load karne ke liye
load_dotenv()

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode # <-- BADLAV: Text formatting ke liye
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ConversationHandler,
    ContextTypes,
)

# Logging setup
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# --- API Key ---
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")

# --- Conversation States ---
SELECT_PAPER, SELECT_SUBJECT, SELECT_ACTION, QUIZ_ANSWER = range(4)

# --- YAHAN APNA CONTENT JODEIN ---

# 1. Subjects ki List
paper1_subjects = [
    "Teaching Aptitude", "Research Aptitude", "Comprehension",
    "Communication", "Mathematical Reasoning", "Logical Reasoning",
    "Data Interpretation", "ICT", "People & Environment", "Higher Education System"
]
paper2_subjects = [
    "Commerce", "History", "Political Science", "Sociology", "Hindi", "Management", "Education"
]

# 2. PDF Files ka Naam
pdf_map = {
    "Teaching Aptitude": "teaching_aptitude.pdf",
    "Higher Education System": "higher_education_system.pdf",
    # "Commerce": "commerce_notes.pdf",  <-- Aise aur PDF jodein
}

# 3. Quiz ke Sawal
quiz_data = {
    "Teaching Aptitude": [
        {
            "question": "Shikshan ka sabse mahatvapurna uddeshya kya hai?",
            "options": ["Chhatron ka vikas", "Syllabus poora karna", "Pariksha pass karana", "Notes likhwana"],
            "correct": "Chhatron ka vikas"
        },
        {
            "question": "Bloom's Taxonomy kis se sambandhit hai?",
            "options": ["Shikshan vidhiyon se", "Mulyankan taknikon se", "Sikhne ke uddeshyon se", "Pathyakram design se"],
            "correct": "Sikhne ke uddeshyon se"
        }
    ],
    "ICT": [
        {
            "question": "RAM ka poora naam kya hai?",
            "options": ["Random Access Memory", "Read Access Memory", "Realtime Access Memory", "Read Only Memory"],
            "correct": "Random Access Memory"
        }
    ]
    # "Commerce": [ ... ], <-- Aise aur Quiz jodein
}

# --- Bot ke Functions ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Bot shuru hone par Paper 1 aur Paper 2 ke button dikhata hai."""
    keyboard = [
        [InlineKeyboardButton("Paper 1", callback_data='paper1')],
        [InlineKeyboardButton("Paper 2", callback_data='paper2')],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    # --- BADLAV: Behtar UI ke liye naya message ---
    start_message = (
        "🎓✨ <b>Shodpeeth mein aapka swagat hai!</b> ✨🎓\n\n"
        "UGC NET ki taiyari ke liye hum aapke saath hain.\n\n"
        "Kripya neeche diye gaye vikalpon mein se ek paper chunein:"
    )
    
    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(
            text=start_message,
            reply_markup=reply_markup,
            parse_mode=ParseMode.HTML
        )
    else:
        await update.message.reply_text(
            text=start_message,
            reply_markup=reply_markup,
            parse_mode=ParseMode.HTML
        )
        
    return SELECT_SUBJECT

async def select_subject(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Paper ke hisaab se subjects ki list dikhata hai."""
    query = update.callback_query
    await query.answer()
    
    paper = query.data
    context.user_data['paper'] = paper
    
    subjects = paper1_subjects if paper == 'paper1' else paper2_subjects
    
    keyboard = []
    for subject in subjects:
        keyboard.append([InlineKeyboardButton(subject, callback_data=subject)])
    
    keyboard.append([InlineKeyboardButton("<< Wapas", callback_data='back_to_start')])
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(text="Kripya vishay chunein:", reply_markup=reply_markup)
    return SELECT_ACTION

async def select_action(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Subject chunne ke baad PDF aur Quiz ke button dikhata hai."""
    query = update.callback_query
    await query.answer()
    
    subject = query.data
    context.user_data['subject'] = subject
    
    keyboard = [
        [InlineKeyboardButton("📚 PDF Notes Padhna Hai", callback_data='pdf')],
        [InlineKeyboardButton("📝 Quiz Dena Hai", callback_data='quiz')],
        [InlineKeyboardButton("<< Wapas", callback_data='back_to_subjects')],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    # --- BADLAV: Behtar UI ke liye naya message ---
    message = (
        f"Aapne <b>{subject}</b> chuna hai. 📚\n\n"
        "Aap is vishay ke liye kya karna chahte hain?"
    )
    
    await query.edit_message_text(
        text=message,
        reply_markup=reply_markup,
        parse_mode=ParseMode.HTML
    )
    return QUIZ_ANSWER

async def handle_action(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """User ke action (PDF/Quiz) ko handle karta hai."""
    query = update.callback_query
    await query.answer()
    
    action = query.data
    subject = context.user_data['subject']
    
    if action == 'pdf':
        filename = pdf_map.get(subject)
        if filename and os.path.exists(filename):
            await query.message.reply_text(f"'{subject}' ke notes bheje ja rahe hain...")
            with open(filename, 'rb') as pdf_file:
                await query.message.reply_document(document=pdf_file)
        else:
            await query.message.reply_text("Maaf karein, is vishay ki PDF file abhi uplabdh nahi hai.")
        return ConversationHandler.END

    elif action == 'quiz':
        if subject in quiz_data and quiz_data[subject]:
            context.user_data['question_index'] = 0
            context.user_data['score'] = 0
            await query.edit_message_text(f"Chaliye '{subject}' ka quiz shuru karte hain!")
            await ask_question(query.message.chat_id, context)
            return QUIZ_ANSWER
        else:
            await query.edit_message_text("Maaf karein, is vishay ke liye quiz abhi uplabdh nahi hai.")
            return SELECT_ACTION

async def ask_question(chat_id, context: ContextTypes.DEFAULT_TYPE):
    """User ko agla sawal bhejta hai."""
    subject = context.user_data['subject']
    index = context.user_data['question_index']
    question_data = quiz_data[subject][index]

    keyboard = []
    for option in question_data["options"]:
        keyboard.append([InlineKeyboardButton(option, callback_data=f"answer_{option}")])

    reply_markup = InlineKeyboardMarkup(keyboard)
    await context.bot.send_message(
        chat_id=chat_id,
        text=f"Sawal {index + 1}: {question_data['question']}",
        reply_markup=reply_markup
    )

async def handle_quiz_answer(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """User ke jawab ko check karta hai."""
    query = update.callback_query
    await query.answer()

    selected_option = query.data.split('answer_')[1]
    
    subject = context.user_data['subject']
    index = context.user_data['question_index']
    correct_answer = quiz_data[subject][index]['correct']

    if selected_option == correct_answer:
        context.user_data['score'] += 1
        await query.edit_message_text("✅ Bilkul Sahi!")
    else:
        await query.edit_message_text(f"❌ Galat. Sahi jawab hai: {correct_answer}")

    context.user_data['question_index'] += 1

    if context.user_data['question_index'] < len(quiz_data[subject]):
        await ask_question(query.message.chat_id, context)
        return QUIZ_ANSWER
    else:
        score = context.user_data['score']
        total = len(quiz_data[subject])
        await context.bot.send_message(
            chat_id=query.message.chat_id,
            text=f"🎉 Quiz Samapt!\n\nAapka score: {score}/{total}"
        )
        context.user_data.clear()
        return ConversationHandler.END

def main() -> None:
    """Bot ko chalata hai."""
    if not TELEGRAM_BOT_TOKEN:
        logger.error("Kripya 'TELEGRAM_BOT_TOKEN' naam ka environment variable set karein.")
        return

    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler('start', start)],
        states={
            SELECT_SUBJECT: [
                CallbackQueryHandler(select_subject, pattern='^(paper1|paper2)$')
                ],
            SELECT_ACTION: [
                CallbackQueryHandler(start, pattern='^back_to_start$'),
                CallbackQueryHandler(select_action, pattern='^((?!back_to_start).)*$')
                ],
            QUIZ_ANSWER: [
                CallbackQueryHandler(select_subject, pattern='^back_to_subjects$'),
                CallbackQueryHandler(handle_action, pattern='^(pdf|quiz)$'),
                CallbackQueryHandler(handle_quiz_answer, pattern='^answer_')
                ],
        },
        fallbacks=[CommandHandler('start', start)],
    )

    application.add_handler(conv_handler)

    print("Simple Bot shuru ho gaya hai... Rokne ke liye CTRL+C dabayein.")
    application.run_polling()


if __name__ == '__main__':
    main()

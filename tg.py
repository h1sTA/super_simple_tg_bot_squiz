import asyncio
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

# --- КОНФИГУРАЦИЯ БОТА ---
API_TOKEN = '8216381484:AAExZtHJeyrIWQlSIj5wulalEeF1lFIh8TY'
bot = Bot(token=API_TOKEN)
dp = Dispatcher()

# --- ПАМЯТЬ ---
# Память для викторины: {user_id: {'question_index': int, 'score': int}}
user_quiz_state = {} 

# --- ВОПРОСЫ ДЛЯ ВИКТОРИНЫ (10 вопросов) ---
# Структура: (Вопрос, [Варианты ответа], Правильный ответ)
QUIZ_QUESTIONS = [
    ("Столица Франции?", ["Лондон", "Париж", "Рим"], "Париж"),
    ("Как называется самый маленький континент?", ["Африка", "Антарктида", "Австралия"], "Австралия"),
    ("Какое химическое обозначение у воды?", ["O2", "CO2", "H2O"], "H2O"),
    ("Самая высокая гора в мире?", ["Килиманджаро", "Эверест", "Монблан"], "Эверест"),
    ("Сколько планет в Солнечной системе?", ["8", "9", "10"], "8"),
    ("Кто написал 'Война и мир'?", ["Пушкин", "Толстой", "Достоевский"], "Толстой"),
    ("Назовите самый быстрый зверь на планете?", ["Лев", "Гепард", "Тигр"], "Гепард"),
    ("Какой океан самый большой?", ["Атлантический", "Индийский", "Тихий"], "Тихий"),
    ("Как называется процесс, при котором растение создает пищу?", ["Дыхание", "Фотосинтез", "Испарение"], "Фотосинтез"),
    ("В каком году был запущен первый спутник Земли?", ["1957", "1961", "1969"], "1957")
]

# --- КЛАВИАТУРЫ ---

# Основная клавиатура (только кнопка Quiz)
keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text='Начать Quiz 🧠')]
    ],
    resize_keyboard=True
)

# Функция для создания инлайн-клавиатуры с вариантами ответа
def get_quiz_keyboard(options):
    buttons = [
        [InlineKeyboardButton(text=opt, callback_data=f"quiz_answer_{opt}")] 
        for opt in options
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


# -----------------------------------------------
# --- ОСНОВНЫЕ ОБРАБОТЧИКИ ---
# -----------------------------------------------

# start: отправляет клавиатуру с единственной кнопкой
@dp.message(Command('start'))
async def start(message: types.Message):
    await message.answer('Привет, я бот-викторина! Нажмите кнопку, чтобы начать тест.', reply_markup=keyboard)


# ---------------------------------------
# --- ОБРАБОТЧИКИ ДЛЯ QUIZ ---
# ---------------------------------------

# 1. Запуск Quiz (Обработка кнопки)
@dp.message(lambda msg: msg.text == 'Начать Quiz 🧠')
async def start_quiz(message: types.Message):
    user_id = message.from_user.id
    
    # Инициализация состояния викторины для пользователя
    user_quiz_state[user_id] = {'question_index': 0, 'score': 0}
    
    await send_quiz_question(message, user_id)

# Вспомогательная функция для отправки вопроса
async def send_quiz_question(message_object, user_id):
    state = user_quiz_state.get(user_id)
    if state is None:
        return # Если состояние не найдено

    q_index = state['question_index']
    
    # Проверка на окончание викторины
    if q_index >= len(QUIZ_QUESTIONS):
        await finish_quiz(message_object, user_id)
        return
        
    # Извлекаем данные текущего вопроса
    question, options, _ = QUIZ_QUESTIONS[q_index]
    
    # Отправляем сообщение с вопросом и инлайн-клавиатурой
    await bot.send_message(
        chat_id=user_id,
        text=f"**Вопрос {q_index + 1}/{len(QUIZ_QUESTIONS)}:**\n{question}",
        reply_markup=get_quiz_keyboard(options)
    )

# 2. Обработка ответа пользователя (Callback Query от инлайн-кнопок)
@dp.callback_query(F.data.startswith('quiz_answer_'))
async def process_quiz_answer(callback_query: types.CallbackQuery):
    user_id = callback_query.from_user.id
    state = user_quiz_state.get(user_id)

    if state is None:
        await callback_query.answer("Пожалуйста, начните новую викторину через меню.")
        return
        
    selected_answer = callback_query.data.replace('quiz_answer_', '')
    
    q_index = state['question_index']
    _, _, correct_answer = QUIZ_QUESTIONS[q_index]

    # Проверка ответа и обновление счета
    if selected_answer == correct_answer:
        state['score'] += 1
        result_text = "✅ **Верно!**"
    else:
        result_text = f"❌ **Неверно.** Правильный ответ: `{correct_answer}`"

    # Редактируем сообщение, чтобы убрать кнопки и показать результат
    await bot.edit_message_text(
        chat_id=user_id,
        message_id=callback_query.message.message_id,
        text=f"{callback_query.message.text}\n\n{result_text}"
    )
    
    # Переход к следующему вопросу
    state['question_index'] += 1
    await send_quiz_question(callback_query, user_id)
    
    await callback_query.answer() # Убираем "часы" с кнопки

# 3. Завершение Quiz
async def finish_quiz(message_object, user_id):
    # Удаляем состояние викторины
    state = user_quiz_state.pop(user_id) 
    final_score = state['score']
    total_questions = len(QUIZ_QUESTIONS)
    incorrect_answers = total_questions - final_score
    
    # Определение призового места
    if final_score >= 9:
        place = "🥇 Абсолютный Победитель! (9-10 правильных)"
    elif final_score >= 7:
        place = "🥈 Отлично! Серебряный призер! (7-8 правильных)"
    elif final_score == 6:
        place = "🥉 Хорошо! Бронзовый призер. (6 правильных)"
    else:
        place = "😞 Нужно подтянуть знания. (Менее 6 правильных)"

    # Финальное сообщение
    final_message = (
        "***Викторина Завершена!***\n\n"
        f"**Правильных ответов:** {final_score} из {total_questions}\n"
        f"**Неправильных ответов:** {incorrect_answers}\n\n"
        f"Ваш результат: **{place}**"
    )

    await bot.send_message(user_id, final_message, reply_markup=keyboard)


# ---------------------------------------
# --- ЗАПУСК БОТА ---
# ---------------------------------------

async def main():
    # Обработчик, который игнорирует любой другой текст
    @dp.message()
    async def echo_message(message: types.Message):
        await message.answer("Я умею только проводить викторину. Нажмите 'Начать Quiz 🧠'")

    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
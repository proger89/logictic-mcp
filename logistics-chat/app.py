"""Streamlit Chat UI для AI-агента логистики."""

import asyncio
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from agent import LogisticsAgent

# Настройка страницы
st.set_page_config(
    page_title="🚚 Logistics AI Agent",
    page_icon="🚚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Кастомные стили - адаптированы для st.chat_message и ChatGPT-style input
st.markdown("""
<style>
    /* Основной фон */
    .stApp {
        background: #1e1e2e; /* Более плоский темный фон для чистоты */
    }
    
    /* Заголовок */
    .main-header {
        background: linear-gradient(90deg, #ff758c, #ff7eb3);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 2.2rem;
        font-weight: 700;
        text-align: center;
        padding: 0.5rem 0;
        font-family: 'Inter', sans-serif;
    }
    
    /* Глобальные стили текста для читаемости */
    .stMarkdown p, .stMarkdown li, .stMarkdown span {
        color: #cdd6f4 !important;
    }
    
    h1, h2, h3, h4, h5, h6 {
        color: #ffffff !important; /* Ярко-белые заголовки */
        font-weight: 600 !important;
    }
    
    /* Ссылки */
    a {
        color: #fab387 !important;
        text-decoration: none;
    }
    a:hover {
        text-decoration: underline;
    }
    
    /* Подзаголовок */
    .sub-header {
        color: #a6a6c0;
        text-align: center;
        font-size: 1rem;
        margin-bottom: 3rem; /* Больше воздуха до чата */
    }
    
    /* Сайдбар */
    section[data-testid="stSidebar"] {
        background-color: #181825;
        border-right: 1px solid rgba(255,255,255,0.05);
    }
    
    section[data-testid="stSidebar"] h1, 
    section[data-testid="stSidebar"] h2, 
    section[data-testid="stSidebar"] h3 {
        color: #cdd6f4 !important;
        font-size: 1rem !important;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-top: 1.5rem;
    }
    
    section[data-testid="stSidebar"] .stMarkdown {
        color: #a6adc8;
        font-size: 0.9rem;
    }
    
    /* Стилизация сообщений */
    .stChatMessage {
        background: transparent !important;
        margin: 1rem 0 !important;
    }
    
    /* Аватарки */
    .stChatMessage .stChatMessageAvatar {
        background-color: #313244 !important;
        border: 1px solid rgba(255,255,255,0.1);
    }
    
    /* Сообщения пользователя */
    .stChatMessage[data-testid="stChatMessage-user"] {
        background: rgba(255, 255, 255, 0.03) !important;
        border-radius: 12px;
        padding: 1rem;
    }
    
    /* Текст сообщений */
    .stChatMessage p, .stChatMessage span, .stChatMessage li {
        color: #cdd6f4 !important;
        line-height: 1.6;
        font-size: 1.05rem;
    }
    
    /* Таблицы */
    .stChatMessage table {
        color: #cdd6f4 !important;
        background: #1e1e2e !important;
        border-radius: 8px;
        overflow: hidden;
        border: 1px solid #313244;
    }
    
    .stChatMessage th {
        background: #313244 !important;
        color: #fab387 !important; /* Оранжевый акцент */
        font-weight: 600;
        padding: 0.75rem !important;
    }
    
    .stChatMessage td {
        background: #1e1e2e !important;
        border-bottom: 1px solid #313244;
        padding: 0.75rem !important;
    }
    
    /* Кнопки в сайдбаре */
    .stButton > button {
        background: #313244;
        color: #cdd6f4;
        border: 1px solid rgba(255,255,255,0.1);
        border-radius: 8px;
        padding: 0.5rem 1rem;
        font-weight: 500;
        width: 100%;
        transition: all 0.2s;
    }
    
    .stButton > button:hover {
        background: #45475a;
        border-color: #fab387;
        color: #fff;
    }
    
    /* --- Улучшенное поле ввода (ChatGPT Style) --- */
    
    /* Основной контейнер чата внизу (stBottom) */
    .stBottom, div[data-testid="stBottom"] {
        background-color: #1e1e2e !important; /* Цвет фона приложения */
        border-top: 1px solid #313244;
        padding-bottom: 20px !important;
        padding-top: 20px !important;
        padding-left: 2rem !important;
        padding-right: 2rem !important;
    }

    /* Убираем белый фон у всех вложенных блоков в футере */
    div[data-testid="stBottom"] > div {
        background-color: #1e1e2e !important;
    }
    
    /* Контейнер ввода */
    .stChatInput {
        padding-bottom: 0 !important;
        padding-top: 0 !important;
        background: transparent !important;
    }
    
    /* Само поле ввода */
    .stChatInput textarea {
        background-color: #313244 !important;
        color: #ffffff !important;
        caret-color: #fab387 !important;
        border: 1px solid #45475a !important;
        border-radius: 12px !important; /* Немного скруглим для красоты */
        font-size: 1.1rem !important;
        line-height: 1.5 !important;
        padding: 1rem 3rem 1rem 1.5rem !important; /* Отступ справа для кнопки */
        min-height: 60px !important;
        box-shadow: none !important;
    }
    
    /* Placeholder */
    .stChatInput textarea::placeholder {
        color: #a6adc8 !important;
        opacity: 0.8 !important;
    }
    
    /* Фокус */
    .stChatInput textarea:focus {
        border-color: #fab387 !important;
        background-color: #383a4e !important;
        box-shadow: 0 0 0 1px rgba(250, 179, 135, 0.3) !important;
    }
    
    /* Кнопка отправки */
    /* Используем точный селектор Streamlit для кнопки отправки */
    button[data-testid="stChatInputSubmitButton"] {
        color: #fab387 !important;
        background: transparent !important;
        border: none !important;
        /* Сбрасываем лишние трансформации, если они были */
        transform: none !important;
        top: 0 !important;
        bottom: 0 !important;
        right: 0 !important;
        height: 100% !important;
        width: 3rem !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        z-index: 100 !important;
    }
    
    button[data-testid="stChatInputSubmitButton"]:hover {
        color: #fff !important;
        background: transparent !important;
    }
    
    /* Скрываем стандартный хедер и футер Streamlit */
    header {visibility: hidden;}
    footer {visibility: hidden;}
    
    /* Инпут в настройках */
    .stTextInput > div > div > input {
        background: #313244 !important;
        border: 1px solid #45475a;
        color: #cdd6f4 !important;
    }
    
    /* Код блоки */
    .stChatMessage code {
        background: #313244 !important;
        color: #fab387 !important;
        border-radius: 4px;
        padding: 0.2rem 0.4rem;
    }
    
    /* Divider */
    hr {
        margin: 2rem 0 !important;
        border-color: #313244 !important;
    }
    
</style>
""", unsafe_allow_html=True)


def init_session_state():
    """Инициализация состояния сессии."""
    if "agent" not in st.session_state:
        st.session_state.agent = LogisticsAgent()
    
    if "messages" not in st.session_state:
        st.session_state.messages = []
    
    if "processing" not in st.session_state:
        st.session_state.processing = False


def render_sidebar():
    """Отрисовка боковой панели."""
    with st.sidebar:
        st.markdown("### 🎛️ Настройки")
        
        # Статус MCP-сервера
        st.markdown("**📡 Сервер**")
        mcp_url = st.text_input(
            "URL сервера",
            value="http://localhost:8000",
            help="URL вашего MCP-сервера",
            label_visibility="collapsed"
        )
        
        if st.button("🔄 Проверить подключение"):
            with st.spinner("⏳"):
                from mcp_client import MCPClient
                try:
                    # Формируем правильный URL
                    url = mcp_url.rstrip("/")
                    if not url.endswith("/mcp"):
                        url = url + "/mcp"
                    
                    client = MCPClient(url)
                    tools = asyncio.run(client.list_tools())
                    
                    if tools:
                        st.success(f"✅ ОК: {len(tools)} инструментов")
                    else:
                        st.warning("⚠️ Нет инструментов")
                except Exception as e:
                    st.error(f"❌ Ошибка")
        
        st.markdown("---")
        
        # Доступные инструменты
        st.markdown("### 🔧 Инструменты")
        
        tools_info = [
            ("📊 compare_logistics", "Сравнение цен"),
            ("📦 create_cdek_order", "Заказ СДЭК"),
            ("📮 create_pochta_order", "Почта РФ"),
            ("🚛 create_dellin_order", "Деловые Линии"),
        ]
        
        for tool_name, tool_desc in tools_info:
            st.markdown(f"`{tool_name}`\n\n<small>{tool_desc}</small>", unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Очистка чата
        if st.button("🗑️ Очистить историю"):
            st.session_state.messages = []
            st.session_state.agent.reset_conversation()
            st.rerun()
        
        st.markdown("---")
        
        # Примеры запросов
        st.markdown("### 💡 Примеры")
        
        examples = [
            "Сравни цены: Москва - Казань, 2 кг",
            "Заказ СДЭК: СПб -> Москва",
            "Дешевле всего: 5 кг в Новосибирск",
        ]
        
        for example in examples:
            if st.button(example, key=f"example_{hash(example)}"):
                st.session_state.pending_message = example
                st.rerun()


def render_chat():
    """Отрисовка чата с нативными st.chat_message."""
    
    # Отображение истории сообщений
    if not st.session_state.messages:
        # Приветственное сообщение, если чат пуст
        st.markdown("""
        <div style="text-align: center; color: #6c7086; margin-top: 5vh;">
            <h3>👋 Привет! Я помогу выбрать доставку.</h3>
            <p>Просто напиши, что и куда нужно отправить.</p>
        </div>
        """, unsafe_allow_html=True)

    for message in st.session_state.messages:
        role = message["role"]
        content = message["content"]
        
        with st.chat_message(role, avatar="👤" if role == "user" else "🤖"):
            st.markdown(content)
    
    # Обработка pending_message из sidebar
    pending = st.session_state.pop("pending_message", None)
    
    # Поле ввода через st.chat_input (нативный компонент)
    user_input = st.chat_input(
        placeholder="Сообщение Logistics AI...",
        key="chat_input"
    )
    
    # Приоритет: pending_message из sidebar
    if pending:
        user_input = pending
    
    # Обработка отправки
    if user_input and not st.session_state.processing:
        asyncio.run(process_message(user_input))


async def process_message(user_input: str):
    """Обработка сообщения пользователя со стримингом."""
    st.session_state.processing = True
    
    # Добавляем сообщение пользователя
    st.session_state.messages.append({
        "role": "user",
        "content": user_input
    })
    
    # Показываем сообщение пользователя сразу
    with st.chat_message("user", avatar="👤"):
        st.markdown(user_input)
    
    # Контейнер для ответа ассистента со стримингом
    with st.chat_message("assistant", avatar="🤖"):
        response_placeholder = st.empty()
        full_response = ""
        
        try:
            # Получаем ответ от агента с стримингом
            async for chunk in st.session_state.agent.chat(user_input):
                full_response += chunk
                # Обновляем без HTML-обёрток — чистый Markdown
                response_placeholder.markdown(full_response + "▌")
            
            # Финальный ответ без курсора
            response_placeholder.markdown(full_response)
            
            # Сохраняем ответ
            st.session_state.messages.append({
                "role": "assistant",
                "content": full_response
            })
            
        except Exception as e:
            error_msg = f"❌ Ошибка: {str(e)}"
            response_placeholder.markdown(error_msg)
            st.session_state.messages.append({
                "role": "assistant",
                "content": error_msg
            })
    
    st.session_state.processing = False
    st.rerun()


def main():
    """Главная функция приложения."""
    init_session_state()
    render_sidebar()
    
    # Заголовок только если нет сообщений или всегда (на вкус)
    # Оставим, но сделаем менее навязчивым
    if not st.session_state.messages:
        st.markdown('<p class="main-header">Logistics AI</p>', unsafe_allow_html=True)
        st.markdown('<p class="sub-header">Умный поиск лучшей цены доставки</p>', unsafe_allow_html=True)
    else:
        # Компактный хедер, если чат уже идет
        st.markdown('<div style="height: 1rem;"></div>', unsafe_allow_html=True)
    
    render_chat()


if __name__ == "__main__":
    main()


import os

import streamlit as st
import requests

CHAT_API_URL = os.getenv("CHAT_API_URL", "http://localhost:8000")
AUTH_API_URL = os.getenv("AUTH_API_URL", "http://localhost:8001")

# ==========================================================
# PAGE CONFIG
# ==========================================================

st.set_page_config(
    page_title="RAG Assistant",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==========================================================
# CSS
# ==========================================================

st.markdown("""
<style>
.stApp {
    background: linear-gradient(
        135deg, #0f172a 0%, #111827 50%, #1e293b 100%
    );
}

#MainMenu, footer {
    display: none;
}

[data-testid="collapsedControl"] {
    display: flex !important;
    visibility: visible !important;
    opacity: 1 !important;
    z-index: 999999 !important;
    position: fixed !important;
    top: 0.75rem !important;
    left: 0.75rem !important;
}

section[data-testid="stSidebar"] {
    background: #111827;
    border-right: 1px solid #334155;
}

.main-title {
    text-align: center;
    color: white;
    font-size: 3rem;
    font-weight: 700;
}

.sub-title {
    text-align: center;
    color: #94a3b8;
    margin-bottom: 30px;
}

.stButton > button {
    width: 100%;
    border-radius: 12px;
    border: none;
    background: linear-gradient(135deg, #3b82f6, #8b5cf6);
    color: white;
    font-weight: bold;
}

[data-testid="stFileUploader"] {
    background: #1e293b;
    padding: 10px;
    border-radius: 12px;
}

.login-container {
    max-width: 500px;
    margin: auto;
}
</style>
""", unsafe_allow_html=True)


# ==========================================================
# AUTHENTICATION HELPERS
# ==========================================================

def login_user(username, password):
    """Authenticate user and return JWT token."""

    try:
        response = requests.post(
            f"{AUTH_API_URL}/token",
            data={
                "username": username,
                "password": password
            },
            timeout=30
        )

        if response.status_code == 200:
            return response.json()["access_token"], None

        try:
            error = response.json().get(
                "detail", "Invalid username or password"
            )
        except ValueError:
            error = "Login failed"

        return None, error

    except requests.RequestException:
        return None, "Cannot connect to the authentication server."


def register_user(username, email, password):
    """Register a new user."""

    try:
        response = requests.post(
            f"{AUTH_API_URL}/register",
            json={
                "username": username,
                "email": email,
                "password": password
            },
            timeout=30
        )

        if response.status_code == 200:
            return True, response.json().get(
                "message", "Registration successful"
            )

        try:
            error = response.json().get("detail", "Registration failed")
        except ValueError:
            error = "Registration failed"

        return False, error

    except requests.RequestException:
        return False, "Cannot connect to the authentication server."


def get_auth_headers():
    return {
        "Authorization": f"Bearer {st.session_state.access_token}"
    }


def logout():
    """Clear authentication and chatbot session state."""

    keys_to_clear = [
        "access_token",
        "username",
        "session_id",
        "chat_history",
        "sessions",
        "web_search",
    ]

    for key in keys_to_clear:
        st.session_state.pop(key, None)

    st.rerun()


# ==========================================================
# LOGIN / REGISTER PAGE
# ==========================================================

def show_auth_page():

    st.markdown("<br><br>", unsafe_allow_html=True)

    left, center, right = st.columns([1, 1.4, 1])

    with center:

        st.markdown(
            """
            <div style="text-align:center;">
                <h1 style="color:white;">🤖 RAG Assistant</h1>
                <p style="color:#94a3b8;">
                    Your AI-powered Knowledge Assistant
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.markdown("<br>", unsafe_allow_html=True)

        login_tab, register_tab = st.tabs(["Login", "Register"])

        # ---------------- LOGIN ----------------

        with login_tab:

            with st.form("login_form"):

                st.subheader("Welcome Back")

                username = st.text_input(
                    "Username",
                    placeholder="Enter your username"
                )

                password = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Enter your password"
                )

                login_button = st.form_submit_button(
                    "Login",
                    use_container_width=True
                )

                if login_button:

                    if not username or not password:
                        st.warning("Please enter your username and password.")

                    else:
                        with st.spinner("Authenticating..."):

                            token, error = login_user(
                                username, password
                            )

                        if token:

                            st.session_state.access_token = token
                            st.session_state.username = username

                            st.success("Login successful!")
                            st.rerun()

                        else:
                            st.error(error)

        # ---------------- REGISTER ----------------

        with register_tab:

            with st.form("register_form"):

                st.subheader("Create an Account")

                new_username = st.text_input(
                    "Username",
                    placeholder="Choose a username"
                )

                email = st.text_input(
                    "Email",
                    placeholder="Enter your email"
                )

                new_password = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Create a password"
                )

                confirm_password = st.text_input(
                    "Confirm Password",
                    type="password",
                    placeholder="Re-enter your password"
                )

                register_button = st.form_submit_button(
                    "Create Account",
                    use_container_width=True
                )

                if register_button:

                    if not all([
                        new_username,
                        email,
                        new_password,
                        confirm_password
                    ]):
                        st.warning("Please fill in all fields.")

                    elif new_password != confirm_password:
                        st.error("Passwords do not match.")

                    elif len(new_password) < 8:
                        st.warning(
                            "Password must contain at least 8 characters."
                        )

                    else:
                        with st.spinner("Creating your account..."):

                            success, message = register_user(
                                new_username,
                                email,
                                new_password
                            )

                        if success:
                            st.success(
                                "Account created successfully! "
                                "Please go to the Login tab."
                            )
                        else:
                            st.error(message)


# ==========================================================
# BACKEND CHAT SESSION
# ==========================================================

def create_backend_session():

    response = requests.get(
        f"{CHAT_API_URL}/create_session",
        headers=get_auth_headers(),
        timeout=30
    )

    response.raise_for_status()

    return response.json()["session_id"]


def save_current_session():

    session_id = st.session_state.session_id
    messages = st.session_state.chat_history

    title = (
        messages[0]["question"][:45]
        if messages else "New chat"
    )

    for saved_session in st.session_state.sessions:

        if saved_session["session_id"] == session_id:

            saved_session["messages"] = messages.copy()
            saved_session["title"] = title
            return

    st.session_state.sessions.append({
        "session_id": session_id,
        "title": title,
        "messages": messages.copy()
    })


# ==========================================================
# INITIALIZE CHAT STATE AFTER LOGIN
# ==========================================================

def initialize_chat():

    if "sessions" not in st.session_state:
        st.session_state.sessions = []

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    if "session_id" not in st.session_state:
        st.session_state.session_id = create_backend_session()


# ==========================================================
# AUTHENTICATION GATE
# ==========================================================

if "access_token" not in st.session_state:

    show_auth_page()
    st.stop()


# ==========================================================
# CHATBOT APPLICATION
# ==========================================================

try:
    initialize_chat()

except requests.RequestException:
    st.error("Unable to create a chatbot session. Please try again.")
    st.stop()


# ==========================================================
# SIDEBAR
# ==========================================================

with st.sidebar:

    st.markdown("## 🤖 RAG Assistant")

    st.write(f"Welcome, **{st.session_state.username}**")

    if st.button("Logout"):
        logout()

    st.divider()

    st.caption(
        f"Session: {st.session_state.session_id[:8]}"
    )

    # ---------------- NEW CHAT ----------------

    if st.button("🆕 New Chat"):

        try:
            save_current_session()

            st.session_state.session_id = create_backend_session()
            st.session_state.chat_history = []

            save_current_session()
            st.rerun()

        except requests.RequestException:
            st.error("Unable to create a new chat session.")

    st.divider()

    # ---------------- PDF UPLOAD ----------------

    st.markdown("### 📄 Upload PDF")

    uploaded_file = st.file_uploader(
        "Upload your PDF document",
        type=["pdf"],
        label_visibility="collapsed"
    )

    if uploaded_file:

        if st.button("🚀 Process PDF"):

            files = {
                "file": (
                    uploaded_file.name,
                    uploaded_file.getvalue(),
                    "application/pdf"
                )
            }

            with st.spinner("Processing PDF..."):

                try:
                    response = requests.post(
                        f"{CHAT_API_URL}/documents/upload",
                        files=files,
                        headers=get_auth_headers(),
                        timeout=300
                    )

                    if response.status_code == 200:

                        chunks = response.json()["chunks"]

                        st.success(
                            f"{chunks} chunks processed"
                        )

                    elif response.status_code == 401:
                        st.error("Your login has expired. Please log in again.")
                        logout()

                    else:
                        st.error("Failed to process document.")

                except requests.RequestException:
                    st.error("Unable to connect to the backend.")

    st.divider()

    # ---------------- WEB SEARCH ----------------

    web_search = st.toggle(
        "🌐 Enable Web Search",
        value=False
    )

    st.divider()

    # ---------------- CHAT HISTORY ----------------

    st.markdown("### 💬 Chat History")

    for saved_session in reversed(st.session_state.sessions):

        session_id = saved_session["session_id"]
        title = saved_session["title"]

        is_active = (
            session_id == st.session_state.session_id
        )

        button_label = (
            f"▶ {title}" if is_active else title
        )

        if st.button(
            button_label,
            key=f"open_session_{session_id}",
            use_container_width=True,
            disabled=is_active
        ):

            save_current_session()

            st.session_state.session_id = session_id
            st.session_state.chat_history = (
                saved_session["messages"].copy()
            )

            st.rerun()


# ==========================================================
# MAIN PAGE
# ==========================================================

st.markdown(
    """
    <div class="main-title">
        🤖 RAG Knowledge Assistant
    </div>

    <div class="sub-title">
        Chat with PDFs • Semantic Search • Web Search
    </div>
    """,
    unsafe_allow_html=True
)


# ==========================================================
# DISPLAY CHAT HISTORY
# ==========================================================

for chat in st.session_state.chat_history:

    with st.chat_message("user"):
        st.write(chat["question"])

    with st.chat_message("assistant"):

        st.write(chat["answer"])

        if chat.get("sources"):

            with st.expander("📚 Sources"):

                for source in chat["sources"]:

                    st.markdown(
                        f"**Source {source['source_number']}**"
                    )

                    st.write(
                        source["content"][:1000]
                    )


# ==========================================================
# CHAT INPUT
# ==========================================================

question = st.chat_input(
    "Ask anything about your document..."
)


# ==========================================================
# ASK QUESTION
# ==========================================================

if question:

    with st.chat_message("user"):
        st.write(question)

    with st.chat_message("assistant"):

        placeholder = st.empty()
        placeholder.info("⚡ Thinking...")

        payload = {
            "query": question,
            "session_id": st.session_state.session_id,
            "enable_web_search": web_search
        }

        try:

            response = requests.post(
                f"{CHAT_API_URL}/ask",
                json=payload,
                headers=get_auth_headers(),
                timeout=300
            )

            placeholder.empty()

            if response.status_code == 200:

                data = response.json()

                st.session_state.chat_history.append({
                    "question": question,
                    "answer": data["answer"],
                    "sources": data.get("sources", [])
                })

                save_current_session()
                st.rerun()

            elif response.status_code == 401:

                st.error(
                    "Your login has expired. Please log in again."
                )
                logout()

            else:

                st.error(
                    f"Failed to get answer: {response.text}"
                )

        except requests.RequestException:

            placeholder.empty()
            st.error("Unable to connect to the chatbot backend.")

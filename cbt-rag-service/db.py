import sqlite3
import os
import json
import hashlib
import secrets
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "lifebuddy.db")

INITIAL_SUMMARY = "The user is starting their CBT journey. They have expressed interest in mindfulness and grounding. No historical patterns established yet."

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create Users table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        name TEXT,
        bio TEXT,
        avatar TEXT,
        streak INTEGER DEFAULT 0,
        behavioural_summary TEXT NOT NULL,
        concerns TEXT NOT NULL
    )
    """)
    
    # Create Messages table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        role TEXT NOT NULL,
        content TEXT NOT NULL,
        time TEXT NOT NULL,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )
    """)
    
    # Create Quiz History table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS quiz_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        date TEXT NOT NULL,
        type TEXT NOT NULL,
        score REAL NOT NULL,
        max_score REAL NOT NULL,
        label TEXT,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )
    """)
    
    # Create Sessions table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS sessions (
        token TEXT PRIMARY KEY,
        user_id INTEGER NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )
    """)
    
    conn.commit()
    conn.close()

def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    pwd_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        100000
    ).hex()
    return f"{salt}:{pwd_hash}"

def verify_password(password: str, password_hash: str) -> bool:
    try:
        salt, pwd_hash = password_hash.split(":")
        check_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            100000
        ).hex()
        return pwd_hash == check_hash
    except Exception:
        return False

def register_user(username: str, password: str, name: str = None) -> int:
    username = username.strip().lower()
    if not username or not password:
        raise ValueError("Username and password cannot be empty")
        
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check if username exists
    cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
    if cursor.fetchone():
        conn.close()
        raise ValueError("Username already exists")
        
    pwd_hash = hash_password(password)
    default_concerns = json.dumps(["Anxiety Relief", "Focus & Clarity"])
    
    cursor.execute(
        "INSERT INTO users (username, password_hash, name, bio, avatar, streak, behavioural_summary, concerns) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (username, pwd_hash, name or username.capitalize(), "Finding peace in the little moments. 🌿", f"https://picsum.photos/seed/{username}/200/200", 0, INITIAL_SUMMARY, default_concerns)
    )
    user_id = cursor.lastrowid
    
    # Insert a friendly welcome message for the new user
    welcome_time = datetime.now().strftime("%I:%M %p")
    cursor.execute(
        "INSERT INTO messages (user_id, role, content, time) VALUES (?, ?, ?, ?)",
        (user_id, "assistant", "Welcome to your private CBT sanctuary! I am here to help you navigate your thoughts and feelings. How are you feeling today?", welcome_time)
    )
    
    conn.commit()
    conn.close()
    return user_id

def login_user(username: str, password: str) -> int:
    username = username.strip().lower()
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT id, password_hash FROM users WHERE username = ?", (username,))
    row = cursor.fetchone()
    conn.close()
    
    if not row:
        return None
        
    user_id, pwd_hash = row["id"], row["password_hash"]
    if verify_password(password, pwd_hash):
        return user_id
    return None

def create_session(user_id: int) -> str:
    token = secrets.token_hex(32)
    created_at = datetime.now().isoformat()
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO sessions (token, user_id, created_at) VALUES (?, ?, ?)", (token, user_id, created_at))
    conn.commit()
    conn.close()
    
    return token

def get_user_id_by_token(token: str) -> int:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT user_id FROM sessions WHERE token = ?", (token,))
    row = cursor.fetchone()
    conn.close()
    return row["user_id"] if row else None

def get_user_state(user_id: int) -> dict:
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Fetch user metadata
    cursor.execute("SELECT username, name, bio, avatar, streak, behavioural_summary, concerns FROM users WHERE id = ?", (user_id,))
    user_row = cursor.fetchone()
    if not user_row:
        conn.close()
        return None
        
    username = user_row["username"]
    name = user_row["name"] or username.capitalize()
    bio = user_row["bio"] or ""
    avatar = user_row["avatar"] or f"https://picsum.photos/seed/{username}/200/200"
    streak = user_row["streak"]
    behavioural_summary = user_row["behavioural_summary"]
    concerns_str = user_row["concerns"]
    
    # Parse concerns
    try:
        concerns = json.loads(concerns_str) if concerns_str else []
    except Exception:
        concerns = []
        
    # Fetch messages
    cursor.execute("SELECT role, content, time FROM messages WHERE user_id = ? ORDER BY id ASC", (user_id,))
    messages = [{"role": r["role"], "content": r["content"], "time": r["time"]} for r in cursor.fetchall()]
    
    # Fetch quiz history
    cursor.execute("SELECT date, type, score, max_score, label FROM quiz_history WHERE user_id = ? ORDER BY date DESC", (user_id,))
    quiz_history = []
    for r in cursor.fetchall():
        quiz_history.append({
            "date": r["date"],
            "type": r["type"],
            "score": r["score"],
            "maxScore": r["max_score"],
            "label": r["label"]
        })
        
    conn.close()
    
    # Calculate badges
    unlocked_badges = []
    user_msgs_count = sum(1 for m in messages if m["role"] == "user")
    
    # Badge 1: First Steps
    if user_msgs_count > 0:
        unlocked_badges.append("1")
    # Badge 2: 7 Day Streak
    if streak >= 7:
        unlocked_badges.append("2")
    # Badge 3: Deep Dive
    if len(quiz_history) >= 5:
        unlocked_badges.append("3")
    # Badge 4: Night Owl (Completed activity between 8 PM and 4 AM)
    has_evening_activity = False
    for m in messages:
        t_str = m.get("time", "")
        if "PM" in t_str or "AM" in t_str:
            try:
                parts = t_str.split(":")
                hour = int(parts[0])
                is_pm = "PM" in parts[1]
                if is_pm and hour != 12:
                    hour_24 = hour + 12
                elif not is_pm and hour == 12:
                    hour_24 = 0
                else:
                    hour_24 = hour
                if hour_24 >= 20 or hour_24 < 4:
                    has_evening_activity = True
                    break
            except Exception:
                pass
    if has_evening_activity:
        unlocked_badges.append("4")
        
    return {
        "name": name,
        "bio": bio,
        "avatar": avatar,
        "streak": streak,
        "behaviouralSummary": behavioural_summary,
        "concerns": concerns,
        "conversationHistory": messages,
        "quizHistory": quiz_history,
        "unlockedBadges": unlocked_badges
    }

def save_message(user_id: int, role: str, content: str, time_str: str = None) -> dict:
    if not time_str:
        time_str = datetime.now().strftime("%I:%M %p")
        
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO messages (user_id, role, content, time) VALUES (?, ?, ?, ?)",
        (user_id, role, content, time_str)
    )
    conn.commit()
    conn.close()
    return {"role": role, "content": content, "time": time_str}

def save_quiz_result(user_id: int, date: str, quiz_type: str, score: float, max_score: float, label: str = None) -> dict:
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Save the quiz result
    cursor.execute(
        "INSERT INTO quiz_history (user_id, date, type, score, max_score, label) VALUES (?, ?, ?, ?, ?, ?)",
        (user_id, date, quiz_type, score, max_score, label)
    )
    
    # If daily quiz is completed, increment streak
    if quiz_type == "daily":
        cursor.execute("UPDATE users SET streak = streak + 1 WHERE id = ?", (user_id,))
        
    conn.commit()
    conn.close()
    return get_user_state(user_id)

def update_profile(user_id: int, name: str, bio: str) -> dict:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE users SET name = ?, bio = ? WHERE id = ?",
        (name, bio, user_id)
    )
    conn.commit()
    conn.close()
    return get_user_state(user_id)

def update_concerns(user_id: int, concerns: list) -> dict:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE users SET concerns = ? WHERE id = ?",
        (json.dumps(concerns), user_id)
    )
    conn.commit()
    conn.close()
    return get_user_state(user_id)

def update_behavioural_summary(user_id: int, summary: str, concerns: list) -> None:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE users SET behavioural_summary = ?, concerns = ? WHERE id = ?",
        (summary, json.dumps(concerns), user_id)
    )
    conn.commit()
    conn.close()

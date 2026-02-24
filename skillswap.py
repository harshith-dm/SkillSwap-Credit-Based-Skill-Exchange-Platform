import sqlite3
from datetime import datetime

# -------------------- DATABASE SETUP --------------------

conn = sqlite3.connect("skillswap.db")
cursor = conn.cursor()

def create_tables():
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users(
        user_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT UNIQUE,
        credit_balance INTEGER DEFAULT 10,
        avg_rating REAL DEFAULT 0
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS skills(
        skill_id INTEGER PRIMARY KEY AUTOINCREMENT,
        skill_name TEXT UNIQUE
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS user_skills(
        user_id INTEGER,
        skill_id INTEGER,
        type TEXT CHECK(type IN ('teach','learn')),
        FOREIGN KEY(user_id) REFERENCES users(user_id),
        FOREIGN KEY(skill_id) REFERENCES skills(skill_id)
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS sessions(
        session_id INTEGER PRIMARY KEY AUTOINCREMENT,
        teacher_id INTEGER,
        learner_id INTEGER,
        skill_id INTEGER,
        status TEXT DEFAULT 'Requested',
        scheduled_time TEXT,
        FOREIGN KEY(teacher_id) REFERENCES users(user_id),
        FOREIGN KEY(learner_id) REFERENCES users(user_id)
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS credit_ledger(
        transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        credit_change INTEGER,
        balance_after INTEGER,
        reason TEXT,
        timestamp TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS ratings(
        rating_id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id INTEGER,
        rated_user_id INTEGER,
        rating INTEGER CHECK(rating BETWEEN 1 AND 5),
        feedback TEXT
    )
    """)

    conn.commit()

# -------------------- USER FUNCTIONS --------------------

def register_user(name, email):
    try:
        cursor.execute("INSERT INTO users(name,email) VALUES (?,?)",(name,email))
        conn.commit()
        print("User registered successfully.")
    except:
        print("Email already exists.")

def add_skill(skill_name):
    try:
        cursor.execute("INSERT INTO skills(skill_name) VALUES (?)",(skill_name,))
        conn.commit()
    except:
        pass

def add_user_skill(user_id, skill_name, skill_type):
    cursor.execute("SELECT skill_id FROM skills WHERE skill_name=?",(skill_name,))
    skill = cursor.fetchone()
    if skill:
        cursor.execute("INSERT INTO user_skills VALUES (?,?,?)",(user_id,skill[0],skill_type))
        conn.commit()
        print("Skill added.")
    else:
        print("Skill not found.")

# -------------------- SESSION FUNCTIONS --------------------

def request_session(teacher_id, learner_id, skill_name):
    if teacher_id == learner_id:
        print("Cannot book yourself.")
        return

    cursor.execute("SELECT credit_balance FROM users WHERE user_id=?",(learner_id,))
    balance = cursor.fetchone()[0]

    if balance < 2:
        print("Insufficient credits.")
        return

    cursor.execute("SELECT skill_id FROM skills WHERE skill_name=?",(skill_name,))
    skill = cursor.fetchone()

    if not skill:
        print("Skill not found.")
        return

    cursor.execute("""
    INSERT INTO sessions(teacher_id, learner_id, skill_id, scheduled_time)
    VALUES (?,?,?,?)
    """,(teacher_id,learner_id,skill[0],str(datetime.now())))

    conn.commit()
    print("Session requested.")

def complete_session(session_id):
    cursor.execute("SELECT teacher_id, learner_id FROM sessions WHERE session_id=?",(session_id,))
    session = cursor.fetchone()

    if not session:
        print("Session not found.")
        return

    teacher_id, learner_id = session

    # Deduct from learner
    update_credits(learner_id,-2,"Session Learning")

    # Add to teacher
    update_credits(teacher_id,2,"Session Teaching")

    cursor.execute("UPDATE sessions SET status='Completed' WHERE session_id=?",(session_id,))
    conn.commit()
    print("Session completed.")

# -------------------- CREDIT LEDGER --------------------

def update_credits(user_id, change, reason):
    cursor.execute("SELECT credit_balance FROM users WHERE user_id=?",(user_id,))
    balance = cursor.fetchone()[0]
    new_balance = balance + change

    if new_balance < 0:
        print("Transaction failed: Negative balance not allowed.")
        return

    cursor.execute("UPDATE users SET credit_balance=? WHERE user_id=?",(new_balance,user_id))

    cursor.execute("""
    INSERT INTO credit_ledger(user_id,credit_change,balance_after,reason,timestamp)
    VALUES (?,?,?,?,?)
    """,(user_id,change,new_balance,reason,str(datetime.now())))

    conn.commit()

# -------------------- RATING SYSTEM --------------------

def rate_user(session_id, rated_user_id, rating, feedback):
    cursor.execute("""
    INSERT INTO ratings(session_id,rated_user_id,rating,feedback)
    VALUES (?,?,?,?)
    """,(session_id,rated_user_id,rating,feedback))

    cursor.execute("""
    SELECT AVG(rating) FROM ratings WHERE rated_user_id=?
    """,(rated_user_id,))

    avg = cursor.fetchone()[0]

    cursor.execute("UPDATE users SET avg_rating=? WHERE user_id=?",(avg,rated_user_id))
    conn.commit()
    print("Rating submitted.")

# -------------------- LEADERBOARD --------------------

def show_leaderboard():
    cursor.execute("""
    SELECT name, avg_rating, credit_balance
    FROM users
    ORDER BY avg_rating DESC, credit_balance DESC
    LIMIT 5
    """)
    results = cursor.fetchall()

    print("\n--- Leaderboard ---")
    for user in results:
        print(f"{user[0]} | Rating: {user[1]} | Credits: {user[2]}")

# -------------------- MENU --------------------

def menu():
    while True:
        print("\n1.Register User")
        print("2.Add Skill")
        print("3.Add User Skill")
        print("4.Request Session")
        print("5.Complete Session")
        print("6.Rate User")
        print("7.Show Leaderboard")
        print("8.Exit")

        choice = input("Choose: ")

        if choice == "1":
            register_user(input("Name: "),input("Email: "))
        elif choice == "2":
            add_skill(input("Skill Name: "))
        elif choice == "3":
            add_user_skill(int(input("User ID: ")),input("Skill: "),input("Type (teach/learn): "))
        elif choice == "4":
            request_session(int(input("Teacher ID: ")),int(input("Learner ID: ")),input("Skill: "))
        elif choice == "5":
            complete_session(int(input("Session ID: ")))
        elif choice == "6":
            rate_user(int(input("Session ID: ")),int(input("Rated User ID: ")),
                      int(input("Rating (1-5): ")),input("Feedback: "))
        elif choice == "7":
            show_leaderboard()
        elif choice == "8":
            break
        else:
            print("Invalid choice.")

# -------------------- MAIN --------------------

create_tables()
menu()
conn.close()
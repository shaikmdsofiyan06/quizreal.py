from flask import Flask, send_file, request, jsonify, session
import sqlite3
import json
import os
import random
from datetime import datetime, timedelta

app = Flask(__name__, static_folder='static')
app.secret_key = 'quizmaster_secret_2024'
DB_PATH = os.path.join(os.path.dirname(__file__), 'quiz.db')

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def hash_password(password):
    import hashlib
    return hashlib.sha256(password.encode()).hexdigest()

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT,
        email TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        is_admin INTEGER DEFAULT 0)''')
    c.execute('''CREATE TABLE IF NOT EXISTS achievements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        achievement_id TEXT,
        unlocked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id))''')
    c.execute('''CREATE TABLE IF NOT EXISTS questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category TEXT,
        question TEXT,
        options TEXT,
        answer TEXT,
        explanation TEXT,
        difficulty TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    c.execute('''CREATE TABLE IF NOT EXISTS quiz_attempts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER, category TEXT, score INTEGER, total INTEGER,
        percentage REAL, time_taken INTEGER, answers TEXT, mistakes TEXT,
        difficulty TEXT, points_earned REAL,
        completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id))''')
    conn.commit()
    conn.close()
    populate_questions()

def populate_questions():
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT COUNT(*) FROM questions')
    if c.fetchone()[0] > 0:
        conn.close()
        return
    
    questions_data = {
        "General Knowledge": [
            {"q": "What is the capital of France?", "o": ["Berlin", "Madrid", "Paris", "Rome"], "a": "Paris", "e": "Paris has been the capital of France since 987 AD."},
            {"q": "Which planet is known as the Red Planet?", "o": ["Venus", "Mars", "Jupiter", "Saturn"], "a": "Mars", "e": "Mars appears red due to iron oxide (rust) on its surface."},
            {"q": "Who painted the Mona Lisa?", "o": ["Michelangelo", "Raphael", "Leonardo da Vinci", "Donatello"], "a": "Leonardo da Vinci", "e": "Leonardo da Vinci painted the Mona Lisa between 1503 and 1519."},
            {"q": "What is the largest ocean on Earth?", "o": ["Atlantic", "Indian", "Arctic", "Pacific"], "a": "Pacific", "e": "The Pacific Ocean covers more than 30% of Earth's surface."},
            {"q": "How many sides does a hexagon have?", "o": ["5", "6", "7", "8"], "a": "6", "e": "Hexagon comes from Greek hex meaning six."},
            {"q": "Which element has the chemical symbol O?", "o": ["Gold", "Oxygen", "Osmium", "Oganesson"], "a": "Oxygen", "e": "Oxygen (O) is element number 8 on the periodic table."},
            {"q": "What is the smallest country in the world?", "o": ["Monaco", "San Marino", "Liechtenstein", "Vatican City"], "a": "Vatican City", "e": "Vatican City is 0.44 km, the world's smallest sovereign state."},
            {"q": "In which year did World War II end?", "o": ["1943", "1944", "1945", "1946"], "a": "1945", "e": "WWII ended in 1945 with Germany surrendering in May and Japan in September."},
            {"q": "What is the hardest natural substance?", "o": ["Gold", "Iron", "Diamond", "Platinum"], "a": "Diamond", "e": "Diamond scores 10 on the Mohs hardness scale, the maximum."},
            {"q": "Which country is home to the kangaroo?", "o": ["New Zealand", "South Africa", "India", "Australia"], "a": "Australia", "e": "Kangaroos are marsupials native to Australia."},
        ],
        "Science & Tech": [
            {"q": "What does CPU stand for?", "o": ["Central Processing Unit", "Computer Personal Unit", "Central Power Unit", "Core Processing Unit"], "a": "Central Processing Unit", "e": "CPU is the brain of the computer that executes instructions."},
            {"q": "Approximate speed of light?", "o": ["300,000 km/s", "150,000 km/s", "500,000 km/s", "1,000,000 km/s"], "a": "300,000 km/s", "e": "Light travels at approximately 299,792 km/s in a vacuum."},
            {"q": "Which gas makes up most of Earth's atmosphere?", "o": ["Oxygen", "Carbon Dioxide", "Hydrogen", "Nitrogen"], "a": "Nitrogen", "e": "Nitrogen makes up about 78% of Earth's atmosphere."},
            {"q": "Backbone programming language of the web?", "o": ["Python", "Java", "JavaScript", "C++"], "a": "JavaScript", "e": "JavaScript runs in every browser and powers interactive web pages."},
            {"q": "DNA stands for?", "o": ["Deoxyribonucleic Acid", "Dioxynucleic Acid", "Diribonucleic Acid", "Deoxyribose Nucleic Acid"], "a": "Deoxyribonucleic Acid", "e": "DNA carries genetic information for development and reproduction."},
            {"q": "Unit of electric current?", "o": ["Volt", "Watt", "Ohm", "Ampere"], "a": "Ampere", "e": "Ampere (A) measures the flow of electric charge per second."},
            {"q": "Which planet has the most moons?", "o": ["Jupiter", "Saturn", "Uranus", "Neptune"], "a": "Saturn", "e": "Saturn has 146 confirmed moons as of 2024, the most of any planet."},
            {"q": "Powerhouse of the cell?", "o": ["Nucleus", "Ribosome", "Mitochondria", "Golgi Body"], "a": "Mitochondria", "e": "Mitochondria produce ATP, the cell's energy currency."},
            {"q": "HTML stands for?", "o": ["Hyper Text Markup Language", "High Text Machine Language", "Hyper Transfer Markup Language", "None"], "a": "Hyper Text Markup Language", "e": "HTML is the standard markup language for creating web pages."},
            {"q": "Chemical formula for water?", "o": ["HO", "H2O", "H3O", "HO2"], "a": "H2O", "e": "Water consists of 2 hydrogen atoms bonded to 1 oxygen atom."},
        ],
        "Mathematics": [
            {"q": "Value of pi approximately?", "o": ["3.14", "3.41", "2.14", "3.12"], "a": "3.14", "e": "Pi is approximately 3.14159, the ratio of circumference to diameter."},
            {"q": "15% of 200?", "o": ["25", "30", "35", "20"], "a": "30", "e": "15% of 200 = (15/100) x 200 = 30."},
            {"q": "Square root of 144?", "o": ["11", "12", "13", "14"], "a": "12", "e": "12 x 12 = 144, so root 144 = 12."},
            {"q": "2 to the power 10?", "o": ["512", "1024", "2048", "256"], "a": "1024", "e": "2^10 = 1024."},
            {"q": "Degrees in a right angle?", "o": ["45", "60", "90", "180"], "a": "90", "e": "A right angle is exactly 90 degrees."},
            {"q": "Sum of angles in a triangle?", "o": ["90", "180", "270", "360"], "a": "180", "e": "Interior angles of any triangle add up to 180 degrees."},
            {"q": "7 factorial (7!)?", "o": ["2520", "5040", "720", "40320"], "a": "5040", "e": "7! = 7x6x5x4x3x2x1 = 5040."},
            {"q": "Which is a prime number?", "o": ["15", "21", "37", "49"], "a": "37", "e": "37 is only divisible by 1 and itself."},
            {"q": "Area formula for a circle?", "o": ["2pr", "pr2", "pd", "2pr2"], "a": "pr2", "e": "Area of a circle = pi x radius squared."},
            {"q": "0.5 as a fraction?", "o": ["1/4", "1/3", "1/2", "2/3"], "a": "1/2", "e": "0.5 = 5/10 = 1/2."},
        ],
        "History": [
            {"q": "In which year did World War I begin?", "o": ["1912", "1914", "1916", "1918"], "a": "1914", "e": "WWI began in 1914 after the assassination of Archduke Franz Ferdinand."},
            {"q": "Who was the first President of the USA?", "o": ["Thomas Jefferson", "George Washington", "John Adams", "Benjamin Franklin"], "a": "George Washington", "e": "George Washington served as the first president from 1789 to 1797."},
            {"q": "The Great Wall of China was primarily built to defend against?", "o": ["Japanese", "Mongols", "Koreans", "Russians"], "a": "Mongols", "e": "The wall was built to protect against Mongol invasions from the north."},
            {"q": "Which empire built the Colosseum?", "o": ["Greek", "Roman", "Byzantine", "Ottoman"], "a": "Roman", "e": "The Colosseum was built by the Roman Empire around 70-80 AD."},
            {"q": "The Renaissance began in which country?", "o": ["France", "England", "Germany", "Italy"], "a": "Italy", "e": "The Renaissance began in Italy in the 14th century."},
            {"q": "Who discovered America in 1492?", "o": ["Vasco da Gama", "Christopher Columbus", "Ferdinand Magellan", "Amerigo Vespucci"], "a": "Christopher Columbus", "e": "Columbus landed in the Americas in 1492."},
            {"q": "The French Revolution began in?", "o": ["1776", "1789", "1799", "1815"], "a": "1789", "e": "The French Revolution began in 1789 with the storming of the Bastille."},
            {"q": "Who was the first man to walk on the moon?", "o": ["Buzz Aldrin", "Neil Armstrong", "Michael Collins", "John Glenn"], "a": "Neil Armstrong", "e": "Neil Armstrong walked on the moon on July 20, 1969."},
            {"q": "The Berlin Wall fell in?", "o": ["1987", "1989", "1991", "1993"], "a": "1989", "e": "The Berlin Wall fell on November 9, 1989."},
            {"q": "Who wrote the Communist Manifesto?", "o": ["Lenin", "Stalin", "Marx and Engels", "Trotsky"], "a": "Marx and Engels", "e": "Karl Marx and Friedrich Engels wrote it in 1848."},
        ],
        "Geography": [
            {"q": "What is the longest river in the world?", "o": ["Amazon", "Nile", "Yangtze", "Mississippi"], "a": "Nile", "e": "The Nile is approximately 6,650 km long."},
            {"q": "Mount Everest is located in?", "o": ["India", "Nepal/Tibet", "Pakistan", "Bhutan"], "a": "Nepal/Tibet", "e": "Mount Everest sits on the border of Nepal and Tibet."},
            {"q": "What is the largest desert in the world?", "o": ["Sahara", "Gobi", "Arabian", "Antarctic"], "a": "Antarctic", "e": "Antarctic desert is the largest at 14 million sq km."},
            {"q": "Which country has the most islands?", "o": ["Indonesia", "Philippines", "Sweden", "Japan"], "a": "Sweden", "e": "Sweden has over 267,000 islands."},
            {"q": "The Amazon rainforest is primarily in?", "o": ["Colombia", "Peru", "Brazil", "Venezuela"], "a": "Brazil", "e": "About 60% of the Amazon is in Brazil."},
            {"q": "What is the smallest continent?", "o": ["Europe", "Antarctica", "Australia", "South America"], "a": "Australia", "e": "Australia is the smallest continent at 8.6 million sq km."},
            {"q": "Which ocean is the deepest?", "o": ["Atlantic", "Indian", "Arctic", "Pacific"], "a": "Pacific", "e": "The Mariana Trench in the Pacific is 11,034 meters deep."},
            {"q": "What is the capital of Australia?", "o": ["Sydney", "Melbourne", "Canberra", "Brisbane"], "a": "Canberra", "e": "Canberra is the capital, not Sydney."},
            {"q": "The Great Barrier Reef is off the coast of?", "o": ["New Zealand", "Indonesia", "Australia", "Fiji"], "a": "Australia", "e": "The reef stretches over 2,300 km along Australia's coast."},
            {"q": "Which country is shaped like a boot?", "o": ["Spain", "Greece", "Italy", "Portugal"], "a": "Italy", "e": "Italy is famously shaped like a boot."},
        ],
        "Sports": [
            {"q": "How many players are on a soccer team on the field?", "o": ["9", "10", "11", "12"], "a": "11", "e": "Each soccer team has 11 players on the field."},
            {"q": "In which sport would you perform a slam dunk?", "o": ["Volleyball", "Tennis", "Basketball", "Football"], "a": "Basketball", "e": "A slam dunk is a basketball move."},
            {"q": "How many Grand Slam tennis tournaments are there?", "o": ["2", "3", "4", "5"], "a": "4", "e": "Australian Open, French Open, Wimbledon, US Open."},
            {"q": "What sport is played at Wimbledon?", "o": ["Golf", "Cricket", "Tennis", "Rugby"], "a": "Tennis", "e": "Wimbledon is the oldest tennis tournament, founded in 1877."},
            {"q": "How many holes are played in a standard round of golf?", "o": ["9", "12", "15", "18"], "a": "18", "e": "A standard golf course has 18 holes."},
            {"q": "In which country did the Olympics originate?", "o": ["Italy", "Greece", "Egypt", "Turkey"], "a": "Greece", "e": "The ancient Olympics began in Greece in 776 BC."},
            {"q": "What is the national sport of Japan?", "o": ["Judo", "Karate", "Sumo", "Kendo"], "a": "Sumo", "e": "Sumo wrestling is Japan's national sport."},
            {"q": "How long is a marathon in miles?", "o": ["24.2", "25.2", "26.2", "27.2"], "a": "26.2", "e": "A marathon is 26.2 miles or 42.195 km."},
            {"q": "What sport uses a shuttlecock?", "o": ["Tennis", "Badminton", "Squash", "Table Tennis"], "a": "Badminton", "e": "Badminton uses a shuttlecock hit with rackets."},
            {"q": "How many periods are in an NHL hockey game?", "o": ["2", "3", "4", "5"], "a": "3", "e": "NHL games have three 20-minute periods."},
        ],
        "Programming": [
            {"q": "What does HTML stand for?", "o": ["Hyper Text Markup Language", "High Tech Modern Language", "Home Tool Markup Language", "Hyper Transfer Mode Language"], "a": "Hyper Text Markup Language", "e": "HTML is the standard markup language for web pages."},
            {"q": "Which programming language is known as the 'language of the web'?", "o": ["Python", "Java", "JavaScript", "C++"], "a": "JavaScript", "e": "JavaScript runs in all browsers and powers the interactive web."},
            {"q": "What is Git used for?", "o": ["Database", "Version Control", "Web Hosting", "Design"], "a": "Version Control", "e": "Git tracks changes in source code during software development."},
            {"q": "Which company created Python?", "o": ["Google", "Microsoft", "Oracle", "None (Community created)"], "a": "None (Community created)", "e": "Python was created by Guido van Rossum and the community."},
            {"q": "What is an API?", "o": ["Application Interface", "Application Programming Interface", "Advanced Program Integration", "Applied Programming Internet"], "a": "Application Programming Interface", "e": "An API allows software to communicate with other software."},
            {"q": "What does SQL stand for?", "o": ["Simple Query Language", "Structured Query Language", "System Query Logic", "Standard Question Language"], "a": "Structured Query Language", "e": "SQL is used to manage relational databases."},
            {"q": "Which data structure uses LIFO?", "o": ["Queue", "Stack", "Array", "Tree"], "a": "Stack", "e": "LIFO = Last In First Out, used by stacks."},
            {"q": "What is Docker used for?", "o": ["Code Editing", "Containerization", "Database Management", "Version Control"], "a": "Containerization", "e": "Docker packages applications in containers."},
            {"q": "What does OOP stand for?", "o": ["Object Oriented Programming", "Online Operation Protocol", "Ordered Output Processing", "Open Object Protocol"], "a": "Object Oriented Programming", "e": "OOP uses objects and classes for software design."},
            {"q": "What is Big O notation used for?", "o": ["Error handling", "Algorithm complexity", "Data storage", "Memory allocation"], "a": "Algorithm complexity", "e": "Big O describes algorithm performance/time complexity."},
        ],
        "Movies & Entertainment": [
            {"q": "Who directed Jurassic Park?", "o": ["James Cameron", "Steven Spielberg", "George Lucas", "Ridley Scott"], "a": "Steven Spielberg", "e": "Spielberg directed Jurassic Park in 1993."},
            {"q": "What year was the first Harry Potter movie released?", "o": ["1999", "2000", "2001", "2002"], "a": "2001", "e": "Harry Potter and the Sorcerer's Stone was released in 2001."},
            {"q": "Who played Iron Man in the MCU?", "o": ["Chris Evans", "Chris Hemsworth", "Robert Downey Jr.", "Mark Ruffalo"], "a": "Robert Downey Jr.", "e": "Robert Downey Jr. played Iron Man from 2008 to 2019."},
            {"q": "Which movie won Best Picture at the 2020 Oscars?", "o": ["1917", "Parasite", "Joker", "Once Upon a Time in Hollywood"], "a": "Parasite", "e": "Parasite was the first non-English language film to win."},
            {"q": "What is the highest-grossing film of all time?", "o": ["Avengers: Endgame", "Avatar", "Titanic", "Star Wars"], "a": "Avatar", "e": "Avatar earned over $2.9 billion worldwide."},
            {"q": "Who played The Joker in The Dark Knight?", "o": ["Jack Nicholson", "Jared Leto", "Heath Ledger", "Joaquin Phoenix"], "a": "Heath Ledger", "e": "Heath Ledger won a posthumous Oscar for his performance."},
            {"q": "What streaming service produces The Crown?", "o": ["Hulu", "Amazon Prime", "Netflix", "Disney+"], "a": "Netflix", "e": "Netflix created The Crown, about Queen Elizabeth II."},
            {"q": "Who composed the music for Star Wars?", "o": ["Hans Zimmer", "John Williams", "Danny Elfman", "Howard Shore"], "a": "John Williams", "e": "John Williams composed the iconic Star Wars theme."},
            {"q": "In which movie does the quote 'I'll be back' appear?", "o": ["Predator", "Terminator", "Commando", "Rambo"], "a": "Terminator", "e": "Arnold Schwarzenegger's iconic line in Terminator (1984)."},
            {"q": "What is the name of Batman's butler?", "o": ["Jarvis", "Alfred", "Winston", "Charles"], "a": "Alfred", "e": "Alfred Pennyworth is Batman's loyal butler."},
        ],
        "Music": [
            {"q": "Who is known as the 'King of Pop'?", "o": ["Elvis Presley", "Michael Jackson", "Prince", "Freddie Mercury"], "a": "Michael Jackson", "e": "Michael Jackson earned this title through his legendary performances."},
            {"q": "What band was Freddie Mercury the lead singer of?", "o": ["Led Zeppelin", "Pink Floyd", "Queen", "The Beatles"], "a": "Queen", "e": "Freddie Mercury was Queen's iconic lead singer."},
            {"q": "How many strings does a standard guitar have?", "o": ["4", "5", "6", "7"], "a": "6", "e": "A standard acoustic or electric guitar has 6 strings."},
            {"q": "What instrument has 88 keys?", "o": ["Organ", "Synthesizer", "Piano", "Harpsichord"], "a": "Piano", "e": "A standard piano has 88 keys."},
            {"q": "Who sang 'Like a Rolling Stone'?", "o": ["Neil Young", "Bob Dylan", "Bruce Springsteen", "John Lennon"], "a": "Bob Dylan", "e": "Bob Dylan released 'Like a Rolling Stone' in 1965."},
            {"q": "Which country is BTS from?", "o": ["Japan", "China", "South Korea", "Taiwan"], "a": "South Korea", "e": "BTS is a South Korean boy band."},
            {"q": "What genre is Elvis Presley associated with?", "o": ["Jazz", "Blues", "Rock and Roll", "Country"], "a": "Rock and Roll", "e": "Elvis is known as the King of Rock and Roll."},
            {"q": "Who wrote 'Imagine'?", "o": ["Paul McCartney", "John Lennon", "George Harrison", "Ringo Starr"], "a": "John Lennon", "e": "John Lennon wrote 'Imagine' in 1971."},
            {"q": "What instrument does a drummer play?", "o": ["Percussion", "String", "Wind", "Brass"], "a": "Percussion", "e": "Drums are percussion instruments."},
            {"q": "Which artist is known as 'The Material Girl'?", "o": ["Whitney Houston", "Madonna", "Cyndi Lauper", "Janet Jackson"], "a": "Madonna", "e": "Madonna earned this nickname through her pop persona."},
        ],
        "Food & Cooking": [
            {"q": "What is the main ingredient in guacamole?", "o": ["Tomato", "Avocado", "Onion", "Pepper"], "a": "Avocado", "e": "Guacamole is made from ripe avocados."},
            {"q": "What country is sushi originally from?", "o": ["China", "Japan", "Korea", "Thailand"], "a": "Japan", "e": "Sushi is a traditional Japanese dish."},
            {"q": "What is the hardest cheese?", "o": ["Brie", "Camembert", "Parmesan", "Mozzarella"], "a": "Parmesan", "e": "Parmesan (Parmigiano-Reggiano) is a hard, aged cheese."},
            {"q": "How many minutes should you boil an egg for hard-boiled?", "o": ["5", "8", "10", "12"], "a": "10", "e": "10-12 minutes produces a fully set hard-boiled egg."},
            {"q": "What is the main spice in curry?", "o": ["Cumin", "Turmeric", "Coriander", "Paprika"], "a": "Turmeric", "e": "Turmeric gives curry its yellow color."},
            {"q": "Which fruit is the main ingredient in jam?", "o": ["Apple", "Strawberry", "Orange", "Grape"], "a": "Strawberry", "e": "Strawberry jam is one of the most popular jams."},
            {"q": "What type of pasta is penne?", "o": ["Long", "Tube", "Ribbon", "Soup"], "a": "Tube", "e": "Penne is a tube-shaped pasta."},
            {"q": "What is wasabi made from?", "o": ["Horseradish", "Mustard", "Ginger", "Wasabi plant root"], "a": "Wasabi plant root", "e": "Real wasabi is from the Wasabi japonica plant."},
            {"q": "What wine is used in Beef Burgundy?", "o": ["White wine", "Red wine", "Rose", "Sparkling"], "a": "Red wine", "e": "Beef Burgundy (Boeuf Bourguignon) uses red wine."},
            {"q": "What is the main ingredient in hummus?", "o": ["Lentils", "Chickpeas", "Black beans", "Kidney beans"], "a": "Chickpeas", "e": "Hummus is made from blended chickpeas and tahini."},
        ]
    }
    
    for category, qs in questions_data.items():
        for item in qs:
            for diff in ['easy', 'medium', 'hard']:
                c.execute('''INSERT INTO questions (category, question, options, answer, explanation, difficulty)
                            VALUES (?, ?, ?, ?, ?, ?)''',
                        (category, item['q'], json.dumps(item['o']), item['a'], item['e'], diff))
    conn.commit()
    conn.close()

ACHIEVEMENTS = {
    'first_quiz': {'name': 'First Steps', 'description': 'Complete your first quiz', 'icon': '🎯'},
    'perfect_score': {'name': 'Perfect Score', 'description': 'Get 100% on any quiz', 'icon': '💯'},
    'speed_demon': {'name': 'Speed Demon', 'description': 'Complete a quiz in under 60 seconds', 'icon': '⚡'},
    'dedicated': {'name': 'Dedicated Learner', 'description': 'Complete 10 quizzes', 'icon': '📚'},
    'jack_of_all': {'name': 'Jack of All Trades', 'description': 'Try all 10 categories', 'icon': '🎭'},
    'easy_winner': {'name': 'Easy Does It', 'description': 'Complete an Easy quiz', 'icon': '⭐'},
    'medium_master': {'name': 'Medium Master', 'description': 'Complete a Medium quiz', 'icon': '🌟'},
    'hardcore': {'name': 'Hardcore', 'description': 'Complete a Hard quiz', 'icon': '🔥'},
    'history_buff': {'name': 'History Buff', 'description': 'Score 80%+ in History', 'icon': '📜'},
    'science_whiz': {'name': 'Science Whiz', 'description': 'Score 80%+ in Science & Tech', 'icon': '🔬'},
    'math_genius': {'name': 'Math Genius', 'description': 'Score 80%+ in Mathematics', 'icon': '➗'},
    'geography_expert': {'name': 'Geography Expert', 'description': 'Score 80%+ in Geography', 'icon': '🌍'},
    'sports_fan': {'name': 'Sports Fan', 'description': 'Score 80%+ in Sports', 'icon': '🏆'},
    'code_ninja': {'name': 'Code Ninja', 'description': 'Score 80%+ in Programming', 'icon': '💻'},
    'movie_buff': {'name': 'Movie Buff', 'description': 'Score 80%+ in Movies & Entertainment', 'icon': '🎬'},
    'music_lover': {'name': 'Music Lover', 'description': 'Score 80%+ in Music', 'icon': '🎵'},
    'chef': {'name': 'Master Chef', 'description': 'Score 80%+ in Food & Cooking', 'icon': '👨‍🍳'},
    'streak_3': {'name': 'On Fire', 'description': 'Get 3 perfect scores in a row', 'icon': '🔥'},
    'streak_5': {'name': 'Unstoppable', 'description': 'Get 5 perfect scores in a row', 'icon': '🚀'},
    'total_100': {'name': 'Century', 'description': 'Answer 100 questions correctly', 'icon': '💯'},
    'total_500': {'name': 'Quiz Machine', 'description': 'Answer 500 questions correctly', 'icon': '🎮'},
    'comeback': {'name': 'Comeback Kid', 'description': 'Score higher than your last attempt', 'icon': '💪'},
    'early_bird': {'name': 'Early Bird', 'description': 'Complete a quiz in the morning', 'icon': '🌅'},
}

@app.route('/')
def index():
    return send_file('index.html')

@app.route('/api/register', methods=['POST'])
def register():
    data = request.json
    username = data.get('username', '').strip()
    password = data.get('password', '')
    email = data.get('email', '').strip()
    
    if not username or not password:
        return jsonify({'error': 'Username and password required'}), 400
    
    conn = get_db()
    c = conn.cursor()
    try:
        c.execute('INSERT INTO users (username, password, email) VALUES (?, ?, ?)',
                (username, hash_password(password), email))
        conn.commit()
        c.execute('SELECT id, username, is_admin FROM users WHERE username = ?', (username,))
        user = dict(c.fetchone())
        conn.close()
        session['user_id'] = user['id']
        session['username'] = user['username']
        session['is_admin'] = user['is_admin']
        return jsonify({'success': True, 'username': username})
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({'error': 'Username already exists'}), 400

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    username = data.get('username', '').strip()
    password = data.get('password', '')
    
    conn = get_db()
    c = conn.cursor()
    if password:
        c.execute('SELECT id, username, is_admin FROM users WHERE username = ? AND password = ?',
                (username, hash_password(password)))
    else:
        c.execute('SELECT id, username, is_admin FROM users WHERE username = ?', (username,))
    user = c.fetchone()
    
    if user:
        session['user_id'] = user['id']
        session['username'] = user['username']
        session['is_admin'] = user['is_admin']
        conn.close()
        return jsonify({'success': True, 'username': user['username'], 'is_admin': user['is_admin']})
    else:
        conn.close()
        return jsonify({'error': 'Invalid credentials'}), 401

@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'success': True})

@app.route('/api/profile', methods=['GET', 'PUT'])
def profile():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Not logged in'}), 401
    
    conn = get_db()
    c = conn.cursor()
    
    if request.method == 'GET':
        c.execute('''SELECT u.username, u.email, u.created_at, COUNT(a.id) as total_attempts,
                    SUM(a.score) as total_correct FROM users u 
                    LEFT JOIN quiz_attempts a ON u.id = a.user_id WHERE u.id = ?''', (user_id,))
        user = dict(c.fetchone())
        c.execute('''SELECT achievement_id FROM achievements WHERE user_id = ?''', (user_id,))
        user['achievements'] = [dict(r)['achievement_id'] for r in c.fetchall()]
        conn.close()
        return jsonify(user)
    
    elif request.method == 'PUT':
        data = request.json
        if 'email' in data:
            c.execute('UPDATE users SET email = ? WHERE id = ?', (data['email'], user_id))
        if 'password' in data:
            c.execute('UPDATE users SET password = ? WHERE id = ?', (hash_password(data['password']), user_id))
        conn.commit()
        conn.close()
        return jsonify({'success': True})

@app.route('/api/categories')
def get_categories():
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT DISTINCT category FROM questions GROUP BY category')
    cats = [r['category'] for r in c.fetchall()]
    conn.close()
    return jsonify([{'name': c, 'count': 10} for c in cats])

@app.route('/api/questions/<category>')
def get_questions(category):
    difficulty = request.args.get('difficulty', 'easy')
    conn = get_db()
    c = conn.cursor()
    c.execute('''SELECT id, question, options, answer, explanation FROM questions 
                WHERE category = ? AND difficulty = ? ORDER BY RANDOM()''',
            (category, difficulty))
    questions = [dict(r) for r in c.fetchall()]
    conn.close()
    for q in questions:
        q['options'] = json.loads(q['options'])
        q['shuffled_options'] = random.sample(q['options'], len(q['options']))
    return jsonify({'questions': questions[:10], 'difficulty': difficulty})

@app.route('/api/submit', methods=['POST'])
def submit_quiz():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Not logged in'}), 401
    
    data = request.json
    category = data.get('category')
    answers = data.get('answers', {})
    time_taken = data.get('time_taken', 0)
    difficulty = data.get('difficulty', 'easy')
    question_times = data.get('question_times', [])
    
    multipliers = {'easy': 1, 'medium': 1.5, 'hard': 2}
    timers = {'easy': 30, 'medium': 20, 'hard': 15}
    
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT id, question, options, answer, explanation FROM questions WHERE category = ?', (category,))
    all_questions = c.fetchall()
    
    score, mistakes = 0, []
    for q in all_questions:
        qid = str(q['id'])
        user_ans = answers.get(qid)
        correct = json.loads(q['options']).index(q['answer']) if user_ans == q['answer'] else -1
        if user_ans == q['answer']:
            score += 1
        else:
            mistakes.append({
                'question_id': q['id'],
                'question': q['question'],
                'your_answer': user_ans if user_ans else 'Not answered',
                'correct_answer': q['answer'],
                'explanation': q['explanation']
            })
    
    total = len(all_questions)
    percentage = round((score / total) * 100, 2)
    points_earned = round(score * multipliers.get(difficulty, 1), 2)
    
    c.execute('''INSERT INTO quiz_attempts (user_id, category, score, total, percentage, time_taken, answers, mistakes, difficulty, points_earned)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (user_id, category, score, total, percentage, time_taken, json.dumps(answers), json.dumps(mistakes), difficulty, points_earned))
    conn.commit()
    
    check_achievements(user_id, category, percentage, difficulty, time_taken, score, total)
    
    c.execute('SELECT COUNT(*) as cnt FROM quiz_attempts WHERE category=? AND percentage>?', (category, percentage))
    rank = c.fetchone()['cnt'] + 1
    c.execute('SELECT COUNT(DISTINCT user_id) as cnt FROM quiz_attempts WHERE category=?', (category,))
    total_users = c.fetchone()['cnt']
    conn.close()
    
    grade = 'A+' if percentage >= 90 else 'A' if percentage >= 80 else 'B' if percentage >= 70 else 'C' if percentage >= 60 else 'D' if percentage >= 50 else 'F'
    return jsonify({
        'score': score, 'total': total, 'percentage': percentage, 'grade': grade,
        'rank': rank, 'total_participants': total_users, 'time_taken': time_taken,
        'mistakes': mistakes, 'points_earned': points_earned, 'difficulty': difficulty
    })

def check_achievements(user_id, category, percentage, difficulty, time_taken, score, total):
    conn = get_db()
    c = conn.cursor()
    
    c.execute('SELECT COUNT(*) FROM quiz_attempts WHERE user_id = ?', (user_id,))
    attempt_count = c.fetchone()[0]
    
    if attempt_count == 1:
        unlock_achievement(user_id, 'first_quiz')
    if percentage == 100:
        unlock_achievement(user_id, 'perfect_score')
    if time_taken < 60:
        unlock_achievement(user_id, 'speed_demon')
    if attempt_count >= 10:
        unlock_achievement(user_id, 'dedicated')
    if 'easy' == difficulty:
        unlock_achievement(user_id, 'easy_winner')
    if 'medium' == difficulty:
        unlock_achievement(user_id, 'medium_master')
    if 'hard' == difficulty:
        unlock_achievement(user_id, 'hardcore')
    
    c.execute('''SELECT COUNT(DISTINCT category) FROM quiz_attempts WHERE user_id = ? AND percentage >= 80''', (user_id,))
    if c.fetchone()[0] >= 1:
        for cat in ['History', 'Science & Tech', 'Mathematics', 'Geography', 'Sports', 'Programming', 'Movies & Entertainment', 'Music', 'Food & Cooking']:
            if category == cat and percentage >= 80:
                unlock_achievement(user_id, cat.lower().replace(' & ', '_').replace(' ', '_')[:20])
    
    c.execute('SELECT SUM(score) FROM quiz_attempts WHERE user_id = ?', (user_id,))
    total_correct = c.fetchone()[0] or 0
    if total_correct >= 100:
        unlock_achievement(user_id, 'total_100')
    if total_correct >= 500:
        unlock_achievement(user_id, 'total_500')
    
    conn.close()

def unlock_achievement(user_id, achievement_id):
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT COUNT(*) FROM achievements WHERE user_id = ? AND achievement_id = ?', (user_id, achievement_id))
    if c.fetchone()[0] == 0:
        c.execute('INSERT INTO achievements (user_id, achievement_id) VALUES (?, ?)', (user_id, achievement_id))
        conn.commit()
    conn.close()

@app.route('/api/achievements')
def get_achievements():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify([])
    
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT achievement_id FROM achievements WHERE user_id = ?', (user_id,))
    unlocked = [dict(r)['achievement_id'] for r in c.fetchall()]
    conn.close()
    
    achievements = []
    for aid, info in ACHIEVEMENTS.items():
        achievements.append({
            'id': aid,
            'name': info['name'],
            'description': info['description'],
            'icon': info['icon'],
            'unlocked': aid in unlocked
        })
    return jsonify(achievements)

@app.route('/api/leaderboard')
def get_leaderboard():
    category = request.args.get('category', 'all')
    conn = get_db()
    c = conn.cursor()
    if category == 'all':
        c.execute('''SELECT u.username, MAX(a.percentage) as best_score, SUM(a.points_earned) as points,
                    COUNT(a.id) as attempts FROM quiz_attempts a JOIN users u ON a.user_id=u.id
                    GROUP BY u.id, u.username ORDER BY points DESC LIMIT 20''')
    else:
        c.execute('''SELECT u.username, MAX(a.percentage) as best_score, SUM(a.points_earned) as points,
                    COUNT(a.id) as attempts FROM quiz_attempts a JOIN users u ON a.user_id=u.id 
                    WHERE a.category=? GROUP BY u.id, u.username ORDER BY points DESC LIMIT 20''', (category,))
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    for i, r in enumerate(rows):
        r['rank'] = i + 1
    return jsonify(rows)

@app.route('/api/history')
def get_history():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify([])
    conn = get_db()
    c = conn.cursor()
    c.execute('''SELECT id, category, score, total, percentage, time_taken, difficulty, completed_at
                 FROM quiz_attempts WHERE user_id=? ORDER BY completed_at DESC LIMIT 20''', (user_id,))
    rows = [dict(r) for r in c.fetchall()]
    conn.close()
    return jsonify(rows)

@app.route('/api/stats')
def get_stats():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({})
    conn = get_db()
    c = conn.cursor()
    c.execute('''SELECT category, difficulty, AVG(percentage) as avg, MAX(percentage) as best, 
                COUNT(*) as attempts FROM quiz_attempts WHERE user_id=? GROUP BY category, difficulty''', (user_id,))
    by_cat = [dict(r) for r in c.fetchall()]
    c.execute('''SELECT COUNT(*) as total_attempts, AVG(percentage) as overall_avg, 
                MAX(percentage) as overall_best, SUM(points_earned) as total_points
                FROM quiz_attempts WHERE user_id=?''', (user_id,))
    overall = dict(c.fetchone())
    conn.close()
    return jsonify({'by_category': by_cat, 'overall': overall})

@app.route('/api/admin/users')
def admin_users():
    if not session.get('is_admin'):
        return jsonify({'error': 'Admin only'}), 403
    conn = get_db()
    c = conn.cursor()
    c.execute('''SELECT u.id, u.username, u.email, u.is_admin, u.created_at, 
                COUNT(a.id) as attempts, MAX(a.percentage) as best FROM users u 
                LEFT JOIN quiz_attempts a ON u.id = a.user_id GROUP BY u.id''')
    users = [dict(r) for r in c.fetchall()]
    conn.close()
    return jsonify(users)

@app.route('/api/admin/users/<int:user_id>', methods=['DELETE'])
def delete_user(user_id):
    if not session.get('is_admin'):
        return jsonify({'error': 'Admin only'}), 403
    conn = get_db()
    c = conn.cursor()
    c.execute('DELETE FROM quiz_attempts WHERE user_id = ?', (user_id,))
    c.execute('DELETE FROM achievements WHERE user_id = ?', (user_id,))
    c.execute('DELETE FROM users WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/admin/questions')
def admin_questions():
    if not session.get('is_admin'):
        return jsonify({'error': 'Admin only'}), 403
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT * FROM questions ORDER BY category, difficulty')
    questions = [dict(r) for r in c.fetchall()]
    conn.close()
    return jsonify(questions)

@app.route('/api/admin/questions', methods=['POST'])
def add_question():
    if not session.get('is_admin'):
        return jsonify({'error': 'Admin only'}), 403
    data = request.json
    conn = get_db()
    c = conn.cursor()
    c.execute('''INSERT INTO questions (category, question, options, answer, explanation, difficulty)
                VALUES (?, ?, ?, ?, ?, ?)''',
            (data['category'], data['question'], json.dumps(data['options']), 
             data['answer'], data['explanation'], data['difficulty']))
    conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/api/admin/questions/<int:qid>', methods=['DELETE'])
def delete_question(qid):
    if not session.get('is_admin'):
        return jsonify({'error': 'Admin only'}), 403
    conn = get_db()
    c = conn.cursor()
    c.execute('DELETE FROM questions WHERE id = ?', (qid,))
    conn.commit()
    conn.close()
    return jsonify({'success': True})

if __name__ == '__main__':
    init_db()
    print('\n  QuizMaster Pro running at http://localhost:5000\n')
    app.run(debug=True, port=5000)
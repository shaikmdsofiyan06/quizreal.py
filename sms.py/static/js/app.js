const API_BASE = '';

let currentUser = null;
let currentCategory = null;
let currentDifficulty = 'easy';
let questions = [];
let currentQuestion = 0;
let userAnswers = {};
let questionTimer = null;
let questionStartTime = null;
let questionTimeLeft = 30;
let streakCount = 0;
let statsChart = null;

const TIMERS = { easy: 30, medium: 20, hard: 15 };
const MULTIPLIERS = { easy: 1, medium: 1.5, hard: 2 };

document.addEventListener('DOMContentLoaded', () => {
    loadTheme();
    setupEventListeners();
});

function loadTheme() {
    const theme = localStorage.getItem('quiz-theme') || 'light';
    if (theme === 'dark') {
        document.body.setAttribute('data-theme', 'dark');
        document.getElementById('theme-icon').textContent = '☀️';
        document.getElementById('theme-text').textContent = 'Light';
    }
}

function toggleTheme() {
    const isDark = document.body.getAttribute('data-theme') === 'dark';
    if (isDark) {
        document.body.removeAttribute('data-theme');
        localStorage.setItem('quiz-theme', 'light');
        document.getElementById('theme-icon').textContent = '🌙';
        document.getElementById('theme-text').textContent = 'Dark';
    } else {
        document.body.setAttribute('data-theme', 'dark');
        localStorage.setItem('quiz-theme', 'dark');
        document.getElementById('theme-icon').textContent = '☀️';
        document.getElementById('theme-text').textContent = 'Light';
    }
}

function setupEventListeners() {
    document.querySelectorAll('.auth-tab').forEach(tab => {
        tab.addEventListener('click', () => switchAuthTab(tab.dataset.auth));
    });

    document.getElementById('login-form').addEventListener('submit', handleLogin);
    document.getElementById('register-form').addEventListener('submit', handleRegister);
    document.getElementById('logout-btn').addEventListener('click', handleLogout);

    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', () => switchTab(btn.dataset.tab));
    });

    document.querySelectorAll('.diff-option').forEach(opt => {
        opt.addEventListener('click', () => selectDifficulty(opt.dataset.diff));
    });

    document.getElementById('leaderboard-category').addEventListener('change', loadLeaderboard);
    document.getElementById('prev-btn').addEventListener('click', prevQuestion);
    document.getElementById('next-btn').addEventListener('click', nextQuestion);
    document.getElementById('skip-btn').addEventListener('click', skipQuestion);
    document.getElementById('submit-btn').addEventListener('click', submitQuiz);
    document.getElementById('retry-btn').addEventListener('click', retryQuiz);
    document.getElementById('home-btn').addEventListener('click', goHome);

    document.getElementById('profile-form').addEventListener('submit', updateProfile);

    document.querySelectorAll('.admin-tab').forEach(tab => {
        tab.addEventListener('click', () => switchAdminTab(tab.dataset.admin));
    });

    document.getElementById('add-question-form').addEventListener('submit', addQuestion);
}

function switchAuthTab(tab) {
    document.querySelectorAll('.auth-tab').forEach(t => t.classList.toggle('active', t.dataset.auth === tab));
    document.getElementById('login-form').classList.toggle('hidden', tab !== 'login');
    document.getElementById('register-form').classList.toggle('hidden', tab !== 'register');
}

async function handleLogin(e) {
    e.preventDefault();
    const username = document.getElementById('username').value.trim();
    const password = document.getElementById('password').value;

    try {
        const res = await fetch(`${API_BASE}/api/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password })
        });
        const data = await res.json();
        if (data.success) {
            currentUser = data;
            showDashboard();
        } else {
            alert(data.error || 'Invalid credentials');
        }
    } catch (err) {
        alert('Connection error. Please try again.');
    }
}

async function handleRegister(e) {
    e.preventDefault();
    const username = document.getElementById('reg-username').value.trim();
    const email = document.getElementById('reg-email').value.trim();
    const password = document.getElementById('reg-password').value;

    try {
        const res = await fetch(`${API_BASE}/api/register`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, email, password })
        });
        const data = await res.json();
        if (data.success) {
            currentUser = { username: data.username, is_admin: 0 };
            showDashboard();
        } else {
            alert(data.error || 'Registration failed');
        }
    } catch (err) {
        alert('Connection error. Please try again.');
    }
}

function handleLogout() {
    currentUser = null;
    fetch(`${API_BASE}/api/logout`, { method: 'POST' });
    showSection('login-section');
}

function showSection(id) {
    document.querySelectorAll('.section').forEach(s => s.classList.add('hidden'));
    document.getElementById(id).classList.remove('hidden');
}

async function showDashboard() {
    showSection('dashboard-section');
    document.getElementById('welcome-user').textContent = `Welcome, ${currentUser.username}!`;
    document.getElementById('admin-btn').classList.toggle('hidden', !currentUser.is_admin);
    await loadCategories();
    await loadLeaderboard();
    await loadHistory();
    await loadStats();
}

async function loadCategories() {
    try {
        const res = await fetch(`${API_BASE}/api/categories`);
        const categories = await res.json();

        const container = document.getElementById('categories-container');
        container.innerHTML = categories.map(cat => `
            <div class="category-card" onclick="startQuiz('${cat.name}')">
                <h3>${cat.name}</h3>
                <p>Test your knowledge</p>
                <span class="count">${cat.count} Questions</span>
            </div>
        `).join('');

        const leaderboardSelect = document.getElementById('leaderboard-category');
        leaderboardSelect.innerHTML = '<option value="all">All Categories</option>' +
            categories.map(cat => `<option value="${cat.name}">${cat.name}</option>`).join('');
    } catch (err) {
        console.error('Error loading categories:', err);
    }
}

function selectDifficulty(diff) {
    currentDifficulty = diff;
    document.querySelectorAll('.diff-option').forEach(opt => {
        opt.classList.toggle('active', opt.dataset.diff === diff);
        opt.querySelector('input').checked = opt.dataset.diff === diff;
    });
}

async function startQuiz(category) {
    currentCategory = category;
    currentQuestion = 0;
    userAnswers = {};

    try {
        const res = await fetch(`${API_BASE}/api/questions/${encodeURIComponent(category)}?difficulty=${currentDifficulty}`);
        const data = await res.json();
        questions = data.questions;

        document.getElementById('quiz-category').textContent = category;
        document.getElementById('total-q').textContent = questions.length;
        document.getElementById('quiz-difficulty').textContent = currentDifficulty.charAt(0).toUpperCase() + currentDifficulty.slice(1);
        document.getElementById('current-points').textContent = MULTIPLIERS[currentDifficulty];

        showSection('quiz-section');
        showQuestion(0);
    } catch (err) {
        alert('Error loading quiz. Please try again.');
    }
}

function showQuestion(index) {
    const q = questions[index];
    document.getElementById('current-q').textContent = index + 1;
    document.getElementById('question-text').textContent = q.question;

    const progress = ((index + 1) / questions.length) * 100;
    document.getElementById('progress').style.width = `${progress}%`;

    const container = document.getElementById('options-container');
    container.innerHTML = (q.shuffled_options || q.options).map((opt, i) => `
        <button class="option-btn ${userAnswers[q.id] === opt ? 'selected' : ''}"
                onclick="selectOption('${q.id}', '${opt.replace(/'/g, "\\'")}')">
            ${opt}
        </button>
    `).join('');

    document.getElementById('prev-btn').disabled = index === 0;
    document.getElementById('next-btn').classList.toggle('hidden', index === questions.length - 1);
    document.getElementById('submit-btn').classList.toggle('hidden', index !== questions.length - 1);

    startQuestionTimer();
}

function selectOption(questionId, option) {
    userAnswers[questionId] = option;
    document.querySelectorAll('.option-btn').forEach(btn => {
        btn.classList.toggle('selected', btn.textContent.trim() === option);
    });
}

function startQuestionTimer() {
    clearInterval(questionTimer);
    questionTimeLeft = TIMERS[currentDifficulty];
    updateTimerDisplay();

    questionTimer = setInterval(() => {
        questionTimeLeft--;
        updateTimerDisplay();

        if (questionTimeLeft <= 0) {
            clearInterval(questionTimer);
            autoSubmitQuestion();
        }
    }, 1000);
}

function updateTimerDisplay() {
    const timerEl = document.getElementById('question-timer');
    const timerText = document.getElementById('timer');
    timerText.textContent = questionTimeLeft;

    timerEl.classList.remove('warning', 'danger');
    if (questionTimeLeft <= 5) {
        timerEl.classList.add('danger');
    } else if (questionTimeLeft <= 10) {
        timerEl.classList.add('warning');
    }
}

function autoSubmitQuestion() {
    if (currentQuestion < questions.length - 1) {
        nextQuestion();
    } else {
        submitQuiz();
    }
}

function skipQuestion() {
    clearInterval(questionTimer);
    const q = questions[currentQuestion];
    if (!userAnswers[q.id]) {
        userAnswers[q.id] = null;
    }
    if (currentQuestion < questions.length - 1) {
        nextQuestion();
    } else {
        submitQuiz();
    }
}

function prevQuestion() {
    if (currentQuestion > 0) {
        currentQuestion--;
        showQuestion(currentQuestion);
    }
}

function nextQuestion() {
    clearInterval(questionTimer);
    const q = questions[currentQuestion];
    if (!userAnswers[q.id]) {
        userAnswers[q.id] = null;
    }
    if (currentQuestion < questions.length - 1) {
        currentQuestion++;
        showQuestion(currentQuestion);
    }
}

async function submitQuiz() {
    clearInterval(questionTimer);

    const q = questions[currentQuestion];
    if (q && !userAnswers[q.id]) {
        userAnswers[q.id] = null;
    }

    const timeTaken = Math.floor(questions.length * TIMERS[currentDifficulty] / 2);

    try {
        const res = await fetch(`${API_BASE}/api/submit`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                category: currentCategory,
                answers: userAnswers,
                time_taken: timeTaken,
                difficulty: currentDifficulty
            })
        });
        const data = await res.json();
        showResults(data);
    } catch (err) {
        alert('Error submitting quiz. Please try again.');
    }
}

function showResults(data) {
    showSection('results-section');

    document.getElementById('final-score').textContent = `${data.percentage}%`;
    document.getElementById('grade').textContent = `Grade: ${data.grade}`;
    document.getElementById('correct-count').textContent = `${data.score}/${data.total}`;
    document.getElementById('time-taken').textContent = formatTime(data.time_taken);
    document.getElementById('rank-info').textContent = `#${data.rank} of ${data.total_participants}`;
    document.getElementById('points-earned').textContent = data.points_earned;

    const mistakesSection = document.getElementById('mistakes-section');
    const mistakesList = document.getElementById('mistakes-list');

    if (data.mistakes && data.mistakes.length > 0) {
        mistakesSection.classList.remove('hidden');
        mistakesList.innerHTML = data.mistakes.map(m => `
            <div class="mistake-item">
                <h4>${m.question}</h4>
                <p class="your-answer">Your answer: ${m.your_answer}</p>
                <p class="correct-answer">Correct: ${m.correct_answer}</p>
                <p>${m.explanation}</p>
            </div>
        `).join('');
    } else {
        mistakesSection.classList.add('hidden');
    }

    const scoreCircle = document.getElementById('score-circle');
    if (data.percentage >= 80) {
        scoreCircle.style.background = 'linear-gradient(135deg, #28a745 0%, #20c997 100%)';
    } else if (data.percentage >= 60) {
        scoreCircle.style.background = 'linear-gradient(135deg, #ffc107 0%, #fd7e14 100%)';
    } else {
        scoreCircle.style.background = 'linear-gradient(135deg, #dc3545 0%, #c82333 100%)';
    }

    if (data.percentage === 100) {
        streakCount++;
    } else {
        streakCount = 0;
    }

    checkNewAchievements();
}

function formatTime(seconds) {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return mins > 0 ? `${mins}m ${secs}s` : `${secs}s`;
}

function retryQuiz() {
    startQuiz(currentCategory);
}

function goHome() {
    clearInterval(questionTimer);
    showDashboard();
}

function switchTab(tabName) {
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.tab === tabName);
    });
    document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.toggle('hidden', content.id !== tabName);
    });

    if (tabName === 'history') loadHistory();
    if (tabName === 'stats') loadStats();
    if (tabName === 'leaderboard') loadLeaderboard();
}

async function loadLeaderboard() {
    const category = document.getElementById('leaderboard-category').value;
    try {
        const res = await fetch(`${API_BASE}/api/leaderboard?category=${category}`);
        const data = await res.json();
        const tbody = document.getElementById('leaderboard-body');

        if (data.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5" style="text-align:center;">No data yet</td></tr>';
            return;
        }

        tbody.innerHTML = data.map(r => `
            <tr>
                <td>${r.rank}</td>
                <td>${r.username}</td>
                <td>${r.best_score}%</td>
                <td>${Math.round(r.points || 0)}</td>
                <td>${r.attempts}</td>
            </tr>
        `).join('');
    } catch (err) {
        console.error('Error loading leaderboard:', err);
    }
}

async function loadHistory() {
    try {
        const res = await fetch(`${API_BASE}/api/history`);
        const data = await res.json();
        const container = document.getElementById('history-list');

        if (data.length === 0) {
            container.innerHTML = '<p>No quiz attempts yet.</p>';
            return;
        }

        container.innerHTML = data.map(h => `
            <div class="history-item">
                <div>
                    <span class="category">${h.category}</span>
                    <span class="difficulty-badge diff-${h.difficulty}">${h.difficulty}</span>
                    <small style="color:var(--text-secondary);margin-left:10px;">
                        ${new Date(h.completed_at).toLocaleDateString()}
                    </small>
                </div>
                <span class="score">${h.percentage}% (${h.score}/${h.total})</span>
            </div>
        `).join('');
    } catch (err) {
        console.error('Error loading history:', err);
    }
}

async function loadStats() {
    try {
        const res = await fetch(`${API_BASE}/api/stats`);
        const data = await res.json();
        const container = document.getElementById('stats-container');

        if (!data.overall || !data.overall.total_attempts) {
            document.getElementById('stat-attempts').textContent = '0';
            document.getElementById('stat-avg').textContent = '0%';
            document.getElementById('stat-best').textContent = '0%';
            document.getElementById('stat-points').textContent = '0';
            return;
        }

        document.getElementById('stat-attempts').textContent = data.overall.total_attempts;
        document.getElementById('stat-avg').textContent = Math.round(data.overall.overall_avg) + '%';
        document.getElementById('stat-best').textContent = data.overall.overall_best + '%';
        document.getElementById('stat-points').textContent = Math.round(data.overall.total_points || 0);

        if (data.by_category && data.by_category.length > 0) {
            renderStatsChart(data.by_category);
        }
    } catch (err) {
        console.error('Error loading stats:', err);
    }
}

function renderStatsChart(byCategory) {
    const ctx = document.getElementById('statsChart');
    if (!ctx) return;

    if (statsChart) {
        statsChart.destroy();
    }

    const categories = [...new Set(byCategory.map(c => c.category))];
    const avgScores = categories.map(cat => {
        const catData = byCategory.filter(c => c.category === cat);
        return catData.length > 0 ? Math.round(catData[0].avg) : 0;
    });

    statsChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: categories,
            datasets: [{
                label: 'Average Score %',
                data: avgScores,
                backgroundColor: 'rgba(102, 126, 234, 0.7)',
                borderColor: '#667eea',
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: { display: false }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    max: 100
                }
            }
        }
    });
}

async function checkNewAchievements() {
    try {
        const res = await fetch(`${API_BASE}/api/achievements`);
        const achievements = await res.json();

        const unlocked = achievements.filter(a => a.unlocked);
        if (unlocked.length > 0) {
            const latest = unlocked[unlocked.length - 1];
            showAchievementToast(latest);
        }
    } catch (err) {
        console.error('Error checking achievements:', err);
    }
}

function showAchievementToast(achievement) {
    const toast = document.getElementById('achievement-toast');
    toast.querySelector('.toast-icon').textContent = achievement.icon;
    toast.querySelector('.toast-text').textContent = `${achievement.name} Unlocked!`;
    toast.classList.remove('hidden');

    setTimeout(() => {
        toast.classList.add('hidden');
    }, 3000);
}

async function showAchievements() {
    try {
        const res = await fetch(`${API_BASE}/api/achievements`);
        const achievements = await res.json();

        const container = document.getElementById('achievements-list');
        container.innerHTML = achievements.map(a => `
            <div class="achievement-card ${a.unlocked ? 'unlocked' : 'locked'}">
                <span class="achievement-icon">${a.icon}</span>
                <span class="achievement-name">${a.name}</span>
                <span class="achievement-desc">${a.description}</span>
            </div>
        `).join('');

        document.getElementById('achievements-modal').classList.remove('hidden');
    } catch (err) {
        console.error('Error loading achievements:', err);
    }
}

function closeAchievements() {
    document.getElementById('achievements-modal').classList.add('hidden');
}

async function showProfile() {
    try {
        const res = await fetch(`${API_BASE}/api/profile`);
        const profile = await res.json();

        document.getElementById('profile-username').textContent = profile.username;
        document.getElementById('profile-email').textContent = profile.email || 'Not set';
        document.getElementById('profile-joined').textContent = new Date(profile.created_at).toLocaleDateString();
        document.getElementById('profile-points').textContent = profile.total_correct || 0;

        showSection('profile-section');
    } catch (err) {
        console.error('Error loading profile:', err);
    }
}

function closeProfile() {
    showDashboard();
}

async function updateProfile(e) {
    e.preventDefault();
    const email = document.getElementById('edit-email').value;
    const password = document.getElementById('edit-password').value;

    try {
        const res = await fetch(`${API_BASE}/api/profile`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password })
        });
        const data = await res.json();
        if (data.success) {
            alert('Profile updated!');
            document.getElementById('edit-email').value = '';
            document.getElementById('edit-password').value = '';
        }
    } catch (err) {
        alert('Error updating profile');
    }
}

async function showAdminPanel() {
    showSection('admin-section');
    await loadAdminUsers();
    await loadAdminQuestions();
}

async function loadAdminUsers() {
    try {
        const res = await fetch(`${API_BASE}/api/admin/users`);
        const users = await res.json();

        const tbody = document.getElementById('admin-users-body');
        tbody.innerHTML = users.map(u => `
            <tr>
                <td>${u.id}</td>
                <td>${u.username}</td>
                <td>${u.email || '-'}</td>
                <td>${u.attempts || 0}</td>
                <td>${u.best || 0}%</td>
                <td>
                    <button class="btn-secondary btn-sm" onclick="deleteUser(${u.id})">Delete</button>
                </td>
            </tr>
        `).join('');
    } catch (err) {
        console.error('Error loading admin users:', err);
    }
}

async function deleteUser(userId) {
    if (!confirm('Are you sure you want to delete this user?')) return;

    try {
        await fetch(`${API_BASE}/api/admin/users/${userId}`, { method: 'DELETE' });
        loadAdminUsers();
    } catch (err) {
        alert('Error deleting user');
    }
}

async function loadAdminQuestions() {
    try {
        const res = await fetch(`${API_BASE}/api/admin/questions`);
        const questions = await res.json();

        const container = document.getElementById('questions-list');
        container.innerHTML = questions.slice(0, 20).map(q => `
            <div class="question-item">
                <div>
                    <strong>${q.category}</strong> [${q.difficulty}]
                    <br>${q.question.substring(0, 50)}...
                </div>
                <button class="btn-secondary btn-sm" onclick="deleteQuestion(${q.id})">Delete</button>
            </div>
        `).join('');
    } catch (err) {
        console.error('Error loading admin questions:', err);
    }
}

function switchAdminTab(tab) {
    document.querySelectorAll('.admin-tab').forEach(t => {
        t.classList.toggle('active', t.dataset.admin === tab);
    });
    document.getElementById('admin-users').classList.toggle('hidden', tab !== 'users');
    document.getElementById('admin-questions').classList.toggle('hidden', tab !== 'questions');
}

async function addQuestion(e) {
    e.preventDefault();
    const data = {
        category: document.getElementById('new-q-category').value,
        question: document.getElementById('new-q-text').value,
        options: [
            document.getElementById('new-q-opt1').value,
            document.getElementById('new-q-opt2').value,
            document.getElementById('new-q-opt3').value,
            document.getElementById('new-q-opt4').value
        ],
        answer: document.getElementById('new-q-answer').value,
        explanation: document.getElementById('new-q-explanation').value,
        difficulty: document.getElementById('new-q-difficulty').value
    };

    try {
        await fetch(`${API_BASE}/api/admin/questions`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        loadAdminQuestions();
        document.getElementById('add-question-form').reset();
    } catch (err) {
        alert('Error adding question');
    }
}

async function deleteQuestion(qid) {
    if (!confirm('Delete this question?')) return;

    try {
        await fetch(`${API_BASE}/api/admin/questions/${qid}`, { method: 'DELETE' });
        loadAdminQuestions();
    } catch (err) {
        alert('Error deleting question');
    }
}
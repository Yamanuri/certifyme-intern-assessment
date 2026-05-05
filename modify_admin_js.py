import re

with open('static/js/admin.js', 'r', encoding='utf-8') as f:
    js = f.read()

# 1. Add DOMContentLoaded event for session persistence
js = """document.addEventListener('DOMContentLoaded', async () => {
    try {
        let res = await fetch('/api/user');
        if (res.ok) {
            let data = await res.json();
            showDashboard(data.email);
        }
    } catch(e){}
});
""" + js

# 2. Modify handleLogout
logout_pattern = re.compile(r'function handleLogout\(\)\s*\{([^}]+)\}', re.DOTALL)
new_logout = """async function handleLogout() {
    await fetch('/api/logout', {method: 'POST'});
    document.getElementById('dashboardWrapper').classList.remove('active');
    document.getElementById('authWrapper').style.display = 'flex';
    document.body.style.alignItems = '';
    showToast('Signed out successfully');
    showPage('loginPage');
}"""
js = logout_pattern.sub(new_logout, js)

# 3. Modify showDashboard
dashboard_pattern = re.compile(r'function showDashboard\(email\)\s*\{([^}]+)\}', re.DOTALL)
new_dashboard = """async function showDashboard(email) {
    document.getElementById('authWrapper').style.display = 'none';
    document.getElementById('dashboardWrapper').classList.add('active');
    document.body.style.alignItems = 'stretch';

    const name = email.split('@')[0];
    const displayName = name.charAt(0).toUpperCase() + name.slice(1);
    document.getElementById('dashName').textContent = displayName;
    document.getElementById('dashAvatar').textContent = displayName.substring(0, 2).toUpperCase();

    if (window.innerWidth <= 768) {
        document.getElementById('menuToggle').style.display = 'flex';
    }

    await loadOpportunities();
}"""
js = dashboard_pattern.sub(new_dashboard, js)

# 4. Modify loginForm
login_pattern = re.compile(r"document\.getElementById\('loginForm'\)\.addEventListener\('submit', function\(e\)\s*\{(.+?)showToast\('Login successful! Redirecting\.\.\.'\);.+?\}\);", re.DOTALL)
new_login = """document.getElementById('loginForm').addEventListener('submit', async function(e) {
    e.preventDefault();
    clearAllErrors('loginForm');
    let valid = true;
    const email = document.getElementById('loginEmail').value.trim();
    const password = document.getElementById('loginPassword').value.trim();
    const captchaInput = document.getElementById('loginCaptchaInput').value.trim();
    const remember = document.querySelector('#loginForm .remember-me input').checked;

    if (!email || !isValidEmail(email)) { showError('loginEmailErr'); document.getElementById('loginEmail').classList.add('error'); valid = false; }
    if (!password) { showError('loginPasswordErr','Please enter your password'); document.getElementById('loginPassword').classList.add('error'); valid = false; }
    if (!captchaInput) { showError('loginCaptchaErr','Please enter the captcha code'); valid = false; }
    else if (captchaInput !== captchas.login) { showError('loginCaptchaErr','Captcha does not match. Please try again.'); valid = false; generateCaptcha('login'); }

    if (!valid) { shakeForm('loginForm'); return; }

    try {
        let res = await fetch('/api/login', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({email, password, remember})
        });
        if(res.ok) {
            let data = await res.json();
            showToast('Login successful! Redirecting...');
            setTimeout(() => showDashboard(data.email), 1200);
            generateCaptcha('login');
        } else {
            showError('loginPasswordErr', 'Invalid email or password');
            shakeForm('loginForm');
            generateCaptcha('login');
        }
    } catch(e) {
        showError('loginPasswordErr', 'Network error');
    }
});"""
js = login_pattern.sub(new_login, js)

# 5. Modify signupForm
signup_pattern = re.compile(r"document\.getElementById\('signupForm'\)\.addEventListener\('submit', function\(e\)\s*\{(.+?)showToast\('Account created successfully!'\);.+?\}\);", re.DOTALL)
new_signup = """document.getElementById('signupForm').addEventListener('submit', async function(e) {
    e.preventDefault();
    clearAllErrors('signupForm');
    let valid = true;
    const name = document.getElementById('signupName').value.trim();
    const email = document.getElementById('signupEmail').value.trim();
    const password = document.getElementById('signupPassword').value.trim();
    const confirmPassword = document.getElementById('signupConfirmPassword').value.trim();
    const captchaInput = document.getElementById('signupCaptchaInput').value.trim();

    if (!name) { showError('signupNameErr'); document.getElementById('signupName').classList.add('error'); valid = false; }
    if (!email || !isValidEmail(email)) { showError('signupEmailErr'); document.getElementById('signupEmail').classList.add('error'); valid = false; }
    if (!password || password.length < 8) { showError('signupPasswordErr'); document.getElementById('signupPassword').classList.add('error'); valid = false; }
    if (!confirmPassword || password !== confirmPassword) { showError('signupConfirmPasswordErr'); document.getElementById('signupConfirmPassword').classList.add('error'); valid = false; }
    if (!captchaInput) { showError('signupCaptchaErr','Please enter the captcha code'); valid = false; }
    else if (captchaInput !== captchas.signup) { showError('signupCaptchaErr','Captcha does not match.'); valid = false; generateCaptcha('signup'); }

    if (!valid) { shakeForm('signupForm'); return; }

    try {
        let res = await fetch('/api/signup', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({name, email, password})
        });
        if(res.ok) {
            showToast('Account created successfully!');
            generateCaptcha('signup');
            this.reset(); checkStrength('');
            setTimeout(() => showPage('loginPage'), 1500);
        } else {
            let data = await res.json();
            showError('signupEmailErr', data.error || 'Account already exists');
            document.getElementById('signupEmail').classList.add('error');
            shakeForm('signupForm');
        }
    } catch(e) {
        showError('signupEmailErr', 'Network error');
    }
});"""
js = signup_pattern.sub(new_signup, js)

# 6. Modify forgotForm
forgot_pattern = re.compile(r"document\.getElementById\('forgotForm'\)\.addEventListener\('submit', function\(e\)\s*\{(.+?)showToast\('Reset link sent to your email!'\);.+?\}\);", re.DOTALL)
new_forgot = """document.getElementById('forgotForm').addEventListener('submit', async function(e) {
    e.preventDefault();
    clearAllErrors('forgotForm');
    let valid = true;
    const email = document.getElementById('forgotEmail').value.trim();
    const captchaInput = document.getElementById('forgotCaptchaInput').value.trim();

    if (!email || !isValidEmail(email)) { showError('forgotEmailErr'); document.getElementById('forgotEmail').classList.add('error'); valid = false; }
    if (!captchaInput) { showError('forgotCaptchaErr','Please enter the captcha code'); valid = false; }
    else if (captchaInput !== captchas.forgot) { showError('forgotCaptchaErr','Captcha does not match.'); valid = false; generateCaptcha('forgot'); }

    if (!valid) { shakeForm('forgotForm'); return; }

    try {
        await fetch('/api/forgot_password', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({email})
        });
        showToast('Reset link sent to your email!');
        generateCaptcha('forgot');
        this.reset();
    } catch(e) {}
});"""
js = forgot_pattern.sub(new_forgot, js)

# 7. Add loadOpportunities and update opportunityForm submit
opportunity_form_pattern = re.compile(r"document\.getElementById\('opportunityForm'\)\.addEventListener\('submit', function\(e\)\s*\{.+?this\.reset\(\);\s*\}\);", re.DOTALL)

new_opp_form = """let editOpportunityId = null;

async function loadOpportunities() {
    let res = await fetch('/api/opportunities');
    if(res.ok) {
        let opps = await res.json();
        renderOpportunities(opps);
    }
}

function renderOpportunities(opps) {
    const grid = document.getElementById('opportunitiesGrid');
    if (!grid) return;
    grid.innerHTML = '';
    
    if (opps.length === 0) {
        grid.innerHTML = '<div style="grid-column: 1/-1; text-align:center; padding:40px; color:var(--qf-text-light);">No opportunities created yet. Click "Add New Opportunity" to get started.</div>';
        return;
    }
    
    opps.forEach(opp => {
        const card = document.createElement('div');
        card.className = 'opportunity-card';
        card.dataset.id = opp.id;

        const headerHtml = `
            <div class="opportunity-card-header">
                <h5>${escapeHtml(opp.name)}</h5>
                <div class="opportunity-meta">
                    <span><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>${escapeHtml(opp.duration)}</span>
                    <span><svg viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="18" rx="2" ry="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>${escapeHtml(opp.start_date)}</span>
                </div>
            </div>
            <p class="opportunity-description">${escapeHtml(opp.description)}</p>
        `;

        const skillsHtml = `<div class="opportunity-skills"><div class="opportunity-skills-label">Skills You'll Gain</div><div class="skills-tags">
            ${opp.skills.map(s => `<span class="skill-tag">${escapeHtml(s)}</span>`).join('')}
        </div></div>`;

        const applicantsCount = opp.max_applicants ? `${parseInt(opp.max_applicants,10)} applicants` : '0 applicants';
        const footerHtml = `
            <div class="opportunity-footer">
                <span class="applicants-count">${escapeHtml(applicantsCount)}</span>
                <div style="display:flex; gap:8px;">
                    <button class="view-course-btn edit-btn" style="width: auto; padding: 6px 12px; background:#fff; color:var(--qf-primary); border:1px solid var(--qf-primary);">Edit</button>
                    <button class="view-course-btn del-btn" style="width: auto; padding: 6px 12px; background:#ffebeb; color:#d9534f; border:1px solid #d9534f;">Delete</button>
                    <button class="view-course-btn view-btn" style="width: auto; padding: 6px 12px;">Details</button>
                </div>
            </div>
        `;

        card.innerHTML = headerHtml + skillsHtml + footerHtml;

        card.querySelector('.view-btn').addEventListener('click', () => {
            openOpportunityDetails(opp.name, {
                duration: opp.duration,
                startDate: opp.start_date,
                description: opp.description,
                skills: opp.skills,
                applicants: opp.max_applicants ? parseInt(opp.max_applicants,10) : 0,
                futureOpportunities: opp.future_opportunities,
                prerequisites: ''
            });
        });

        card.querySelector('.edit-btn').addEventListener('click', () => {
            editOpportunityId = opp.id;
            document.getElementById('oppName').value = opp.name;
            document.getElementById('oppDuration').value = opp.duration;
            document.getElementById('oppStartDate').value = opp.start_date;
            document.getElementById('oppDescription').value = opp.description;
            document.getElementById('oppSkills').value = opp.skills.join(', ');
            document.getElementById('oppCategory').value = opp.category;
            document.getElementById('oppFuture').value = opp.future_opportunities;
            document.getElementById('oppMaxApplicants').value = opp.max_applicants || '';
            openOpportunityModal();
        });

        card.querySelector('.del-btn').addEventListener('click', async () => {
            if(confirm("Are you sure you want to delete this opportunity?")) {
                let res = await fetch('/api/opportunities/' + opp.id, {method: 'DELETE'});
                if(res.ok) {
                    card.remove();
                    showToast('Opportunity deleted successfully!');
                    if (grid.children.length === 0) loadOpportunities();
                }
            }
        });

        grid.appendChild(card);
    });
}

document.getElementById('opportunityForm').addEventListener('submit', async function(e) {
    e.preventDefault();

    const name = document.getElementById('oppName').value.trim();
    const duration = document.getElementById('oppDuration').value.trim();
    const start_date = document.getElementById('oppStartDate').value;
    const description = document.getElementById('oppDescription').value.trim();
    const skillsRaw = document.getElementById('oppSkills').value.trim();
    const category = document.getElementById('oppCategory').value;
    const future_opportunities = document.getElementById('oppFuture').value.trim();
    const max_applicants = document.getElementById('oppMaxApplicants').value.trim();

    if (!name || !duration || !start_date || !description || !skillsRaw || !category || !future_opportunities) {
        showToast('Please fill all required fields');
        return;
    }

    const payload = {
        name, duration, start_date, description, skills: skillsRaw, category, future_opportunities, max_applicants
    };

    let url = '/api/opportunities';
    let method = 'POST';
    if (editOpportunityId) {
        url = '/api/opportunities/' + editOpportunityId;
        method = 'PUT';
    }

    try {
        let res = await fetch(url, {
            method: method,
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(payload)
        });
        if(res.ok) {
            showToast(editOpportunityId ? 'Opportunity updated!' : 'Opportunity created!');
            closeOpportunityModal();
            this.reset();
            editOpportunityId = null;
            await loadOpportunities();
        } else {
            showToast('Error saving opportunity');
        }
    } catch(e) {}
});"""

js = opportunity_form_pattern.sub(new_opp_form, js)

with open('static/js/admin.js', 'w', encoding='utf-8') as f:
    f.write(js)

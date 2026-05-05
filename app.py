from flask import Flask, render_template, request, jsonify, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta, timezone
from secrets import token_urlsafe
import re

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-for-certifyme'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///certifyme.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['REMEMBER_COOKIE_DURATION'] = timedelta(days=30)

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)

# --- MODELS ---

class Admin(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    opportunities = db.relationship('Opportunity', backref='admin', lazy=True)

class Opportunity(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    admin_id = db.Column(db.Integer, db.ForeignKey('admin.id'), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    duration = db.Column(db.String(100), nullable=False)
    start_date = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text, nullable=False)
    skills = db.Column(db.Text, nullable=False) # comma-separated string
    category = db.Column(db.String(100), nullable=False)
    future_opportunities = db.Column(db.Text, nullable=False)
    max_applicants = db.Column(db.String(50), nullable=True)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'duration': self.duration,
            'start_date': self.start_date,
            'description': self.description,
            'skills': [s.strip() for s in self.skills.split(',')] if self.skills else [],
            'category': self.category,
            'future_opportunities': self.future_opportunities,
            'max_applicants': self.max_applicants
        }


class PasswordResetToken(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    admin_id = db.Column(db.Integer, db.ForeignKey('admin.id'), nullable=False)
    token = db.Column(db.String(255), unique=True, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    used_at = db.Column(db.DateTime, nullable=True)

    admin = db.relationship('Admin', backref='password_reset_tokens')

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(Admin, int(user_id))


EMAIL_REGEX = re.compile(r'^[^\s@]+@[^\s@]+\.[^\s@]+$')
ALLOWED_CATEGORIES = {'technology', 'business', 'design', 'marketing', 'data', 'other', 'data science'}


def _is_valid_email(email):
    return bool(email and EMAIL_REGEX.match(email.strip()))


def _validate_signup_payload(data):
    name = (data or {}).get('name', '').strip()
    email = (data or {}).get('email', '').strip().lower()
    password = (data or {}).get('password', '')
    confirm_password = (data or {}).get('confirm_password', password)

    if not name or not email or not password or not confirm_password:
        return None, 'All fields are required'
    if not _is_valid_email(email):
        return None, 'Invalid email format'
    if len(password) < 8:
        return None, 'Password must be at least 8 characters'
    if password != confirm_password:
        return None, 'Password and confirm password must match'

    return {'name': name, 'email': email, 'password': password}, None


def _validate_opportunity_payload(data):
    required_fields = ['name', 'duration', 'start_date', 'description', 'skills', 'category', 'future_opportunities']
    for field in required_fields:
        if not (data or {}).get(field):
            return f'Field {field} is required'

    category = str(data.get('category', '')).strip().lower()
    if category not in ALLOWED_CATEGORIES:
        return 'Invalid category'

    return None

# --- WEB ROUTES ---

@app.route('/')
def index():
    return render_template('admin.html')

# --- API ROUTES ---

@app.route('/api/signup', methods=['POST'])
def signup():
    data = request.get_json(silent=True) or {}
    parsed, error = _validate_signup_payload(data)
    if error:
        return jsonify({'error': error}), 400

    name = parsed['name']
    email = parsed['email']
    password = parsed['password']

    if Admin.query.filter_by(email=email).first():
        return jsonify({'error': 'account already exists'}), 400

    hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
    new_admin = Admin(name=name, email=email, password_hash=hashed_password)
    db.session.add(new_admin)
    db.session.commit()
    
    return jsonify({'message': 'Account created successfully!'}), 201

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get('email') or '').strip().lower()
    password = data.get('password') or ''
    remember = bool(data.get('remember', False))

    admin = Admin.query.filter_by(email=email).first()

    if not admin or not check_password_hash(admin.password_hash, password):
        return jsonify({'error': 'Invalid email or password'}), 401

    login_user(admin, remember=remember)
    # If remember is false, session ends with browser close.
    session.permanent = remember
    return jsonify({'message': 'Login successful!', 'email': admin.email}), 200

@app.route('/api/logout', methods=['POST'])
@login_required
def logout():
    logout_user()
    return jsonify({'message': 'Logged out successfully!'}), 200

@app.route('/api/forgot_password', methods=['POST'])
def forgot_password():
    data = request.get_json(silent=True) or {}
    email = (data.get('email') or '').strip().lower()
    
    # Always show the same success message.
    admin = Admin.query.filter_by(email=email).first()
    if admin:
        token = token_urlsafe(32)
        expires_at = datetime.now(timezone.utc) + timedelta(hours=1)
        db.session.add(PasswordResetToken(admin_id=admin.id, token=token, expires_at=expires_at))
        db.session.commit()
        print(f"PASSWORD RESET LINK GENERATED: /reset-password/{token} for {email} (expires in 1 hour)")
    
    return jsonify({'message': 'Reset link sent to your email!'}), 200


@app.route('/api/reset_password', methods=['POST'])
def reset_password():
    data = request.get_json(silent=True) or {}
    token = (data.get('token') or '').strip()
    new_password = data.get('new_password') or ''
    confirm_password = data.get('confirm_password') or ''

    if not token or not new_password or not confirm_password:
        return jsonify({'error': 'Token, new password, and confirm password are required'}), 400
    if len(new_password) < 8:
        return jsonify({'error': 'Password must be at least 8 characters'}), 400
    if new_password != confirm_password:
        return jsonify({'error': 'Password and confirm password must match'}), 400

    reset_entry = PasswordResetToken.query.filter_by(token=token).first()
    if not reset_entry:
        return jsonify({'error': 'Invalid reset link'}), 400
    if reset_entry.used_at is not None:
        return jsonify({'error': 'Reset link has already been used'}), 400

    now_utc = datetime.now(timezone.utc)
    expires_at = reset_entry.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < now_utc:
        return jsonify({'error': 'Reset link has expired'}), 400

    admin = db.session.get(Admin, reset_entry.admin_id)
    if admin is None:
        return jsonify({'error': 'Invalid reset link'}), 400

    admin.password_hash = generate_password_hash(new_password, method='pbkdf2:sha256')
    reset_entry.used_at = now_utc
    db.session.commit()

    return jsonify({'message': 'Password has been reset successfully'}), 200

@app.route('/api/user', methods=['GET'])
def get_user():
    if current_user.is_authenticated:
        return jsonify({'email': current_user.email})
    return jsonify({'error': 'Not logged in'}), 401

@app.route('/api/opportunities', methods=['GET'])
@login_required
def get_opportunities():
    opportunities = Opportunity.query.filter_by(admin_id=current_user.id).all()
    return jsonify([opp.to_dict() for opp in opportunities]), 200

@app.route('/api/opportunities', methods=['POST'])
@login_required
def create_opportunity():
    data = request.get_json(silent=True) or {}
    error = _validate_opportunity_payload(data)
    if error:
        return jsonify({'error': error}), 400

    new_opp = Opportunity(
        admin_id=current_user.id,
        name=data['name'].strip(),
        duration=data['duration'].strip(),
        start_date=str(data['start_date']).strip(),
        description=data['description'].strip(),
        skills=data['skills'].strip(),
        category=data['category'].strip(),
        future_opportunities=data['future_opportunities'].strip(),
        max_applicants=(data.get('max_applicants') or '').strip()
    )
    
    db.session.add(new_opp)
    db.session.commit()
    
    return jsonify({'message': 'Opportunity created successfully!', 'opportunity': new_opp.to_dict()}), 201

@app.route('/api/opportunities/<int:id>', methods=['PUT'])
@login_required
def update_opportunity(id):
    data = request.get_json(silent=True) or {}
    opp = Opportunity.query.filter_by(id=id, admin_id=current_user.id).first()
    
    if not opp:
        return jsonify({'error': 'Opportunity not found'}), 404

    error = _validate_opportunity_payload(data)
    if error:
        return jsonify({'error': error}), 400

    opp.name = data['name'].strip()
    opp.duration = data['duration'].strip()
    opp.start_date = str(data['start_date']).strip()
    opp.description = data['description'].strip()
    opp.skills = data['skills'].strip()
    opp.category = data['category'].strip()
    opp.future_opportunities = data['future_opportunities'].strip()
    opp.max_applicants = (data.get('max_applicants') or '').strip()

    db.session.commit()
    
    return jsonify({'message': 'Opportunity updated successfully!', 'opportunity': opp.to_dict()}), 200

@app.route('/api/opportunities/<int:id>', methods=['DELETE'])
@login_required
def delete_opportunity(id):
    opp = Opportunity.query.filter_by(id=id, admin_id=current_user.id).first()
    
    if not opp:
        return jsonify({'error': 'Opportunity not found'}), 404
        
    db.session.delete(opp)
    db.session.commit()
    
    return jsonify({'message': 'Opportunity deleted successfully!'}), 200

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=5000)

import os
import sys
import json
import logging
from datetime import datetime
from functools import wraps

from flask import (Flask, render_template, request, redirect, url_for,
                   flash, session, jsonify, abort)
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ─── App Configuration ────────────────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'govdoc-secret-key-2024-change-in-production')

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{os.path.join(BASE_DIR, "database", "govdoc.db")}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB max upload

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'pdf', 'tiff', 'bmp'}

os.makedirs(os.path.join(BASE_DIR, 'database'), exist_ok=True)

db = SQLAlchemy(app)

# ─── Database Models ──────────────────────────────────────────────────────────

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='citizen')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    documents = db.relationship('Document', backref='owner', lazy=True)


class Document(db.Model):
    __tablename__ = 'documents'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    filename = db.Column(db.String(256), nullable=False)
    original_filename = db.Column(db.String(256), nullable=False)
    document_type = db.Column(db.String(100))
    extracted_text = db.Column(db.Text)
    fraud_score = db.Column(db.Float, default=0)
    status = db.Column(db.String(20), default='pending')
    fraud_details = db.Column(db.Text)
    upload_date = db.Column(db.DateTime, default=datetime.utcnow)
    notifications = db.relationship('Notification', backref='document', lazy=True)


class Notification(db.Model):
    __tablename__ = 'notifications'
    id = db.Column(db.Integer, primary_key=True)
    document_id = db.Column(db.Integer, db.ForeignKey('documents.id'), nullable=False)
    user_id = db.Column(db.Integer, nullable=True)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='unread')


# ─── Auth Helpers ─────────────────────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def officer_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in.', 'warning')
            return redirect(url_for('login'))
        if session.get('role') != 'officer':
            flash('Access denied. Officers only.', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def get_current_user():
    if 'user_id' in session:
        return User.query.get(session['user_id'])
    return None


# ─── Routes: Auth ─────────────────────────────────────────────────────────────

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        if not email or not password:
            flash('Please fill in all fields.', 'danger')
            return render_template('login.html')

        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):
            session['user_id'] = user.id
            session['user_name'] = user.name
            session['role'] = user.role
            flash(f'Welcome back, {user.name}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password.', 'danger')

    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')
        role = request.form.get('role', 'citizen')

        # Validation
        errors = []
        if not name or len(name) < 2:
            errors.append('Name must be at least 2 characters.')
        if not email or '@' not in email:
            errors.append('Please enter a valid email address.')
        if not password or len(password) < 6:
            errors.append('Password must be at least 6 characters.')
        if password != confirm:
            errors.append('Passwords do not match.')
        if role not in ('citizen', 'officer'):
            errors.append('Invalid role selected.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('register.html')

        if User.query.filter_by(email=email).first():
            flash('Email already registered. Please log in.', 'warning')
            return redirect(url_for('login'))

        password_hash = generate_password_hash(password)
        user = User(name=name, email=email, password_hash=password_hash, role=role)
        db.session.add(user)
        db.session.commit()

        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))


# ─── Routes: Dashboard ────────────────────────────────────────────────────────

@app.route('/dashboard')
@login_required
def dashboard():
    user = get_current_user()
    if not user:
        return redirect(url_for('logout'))

    unread_count = Notification.query.filter_by(status='unread').count()

    if user.role == 'officer':
        total_docs = Document.query.count()
        verified_docs = Document.query.filter_by(status='verified').count()
        suspicious_docs = Document.query.filter_by(status='suspicious').count()
        pending_docs = Document.query.filter_by(status='pending').count()
        recent_docs = Document.query.order_by(Document.upload_date.desc()).limit(10).all()
        notifications = Notification.query.order_by(Notification.created_at.desc()).limit(20).all()

        # Chart data: last 7 days
        from sqlalchemy import func
        fraud_trend = db.session.query(
            func.date(Document.upload_date).label('date'),
            func.count(Document.id).label('total'),
            func.sum(db.case((Document.status == 'suspicious', 1), else_=0)).label('suspicious')
        ).group_by(func.date(Document.upload_date)).order_by('date').limit(7).all()

        trend_labels = [str(r.date) for r in fraud_trend]
        trend_total = [r.total for r in fraud_trend]
        trend_suspicious = [r.suspicious or 0 for r in fraud_trend]

        return render_template('dashboard.html',
            user=user,
            total_docs=total_docs,
            verified_docs=verified_docs,
            suspicious_docs=suspicious_docs,
            pending_docs=pending_docs,
            recent_docs=recent_docs,
            notifications=notifications,
            unread_count=unread_count,
            trend_labels=json.dumps(trend_labels),
            trend_total=json.dumps(trend_total),
            trend_suspicious=json.dumps(trend_suspicious)
        )
    else:
        # Citizen dashboard
        my_docs = Document.query.filter_by(user_id=user.id).order_by(Document.upload_date.desc()).all()
        return render_template('dashboard.html',
            user=user,
            my_docs=my_docs,
            unread_count=unread_count
        )


# ─── Routes: Upload ───────────────────────────────────────────────────────────

@app.route('/upload', methods=['GET', 'POST'])
@login_required
def upload():
    user = get_current_user()
    unread_count = Notification.query.filter_by(status='unread').count()

    if request.method == 'POST':
        if 'document' not in request.files:
            flash('No file selected.', 'danger')
            return redirect(request.url)

        file = request.files['document']
        if file.filename == '':
            flash('No file selected.', 'danger')
            return redirect(request.url)

        if not allowed_file(file.filename):
            flash('Invalid file type. Allowed: PNG, JPG, PDF, TIFF, BMP', 'danger')
            return redirect(request.url)

        original_name = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{timestamp}_{user.id}_{original_name}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        # Process document
        try:
            from utils.ocr_extractor import extract_text_from_file
            from models.document_classifier import classify_document
            from models.fraud_detection import (calculate_fraud_score,
                                                 compute_text_hash,
                                                 get_recommendation)
            from utils.notifications import create_fraud_notification

            # OCR
            extracted_text = extract_text_from_file(filepath)

            # Classify
            doc_type, confidence = classify_document(extracted_text)

            # Duplicate check
            existing_docs = Document.query.all()
            existing_hashes = set()
            for doc in existing_docs:
                if doc.extracted_text:
                    existing_hashes.add(compute_text_hash(doc.extracted_text))

            # Fraud detection
            fraud_score, fraud_details = calculate_fraud_score(
                extracted_text, doc_type, existing_hashes
            )

            status = 'suspicious' if fraud_score >= 70 else 'verified'
            recommendation = get_recommendation(fraud_score, doc_type)
            fraud_details['recommendation'] = recommendation
            fraud_details['classification_confidence'] = confidence

            # Save to DB
            document = Document(
                user_id=user.id,
                filename=filename,
                original_filename=original_name,
                document_type=doc_type,
                extracted_text=extracted_text,
                fraud_score=fraud_score,
                status=status,
                fraud_details=json.dumps(fraud_details)
            )
            db.session.add(document)
            db.session.commit()

            # Notification
            create_fraud_notification(db, Notification, document.id, fraud_score, doc_type)

            flash('Document uploaded and analyzed successfully!', 'success')
            return redirect(url_for('results', doc_id=document.id))

        except Exception as e:
            logger.error(f"Processing error: {e}", exc_info=True)
            flash(f'Error processing document: {str(e)}', 'danger')
            return redirect(request.url)

    return render_template('upload.html', user=user, unread_count=unread_count)


# ─── Routes: Results ──────────────────────────────────────────────────────────

@app.route('/results/<int:doc_id>')
@login_required
def results(doc_id):
    user = get_current_user()
    document = Document.query.get_or_404(doc_id)

    # Access control: citizens can only see their own docs
    if user.role == 'citizen' and document.user_id != user.id:
        abort(403)

    fraud_details = {}
    if document.fraud_details:
        try:
            fraud_details = json.loads(document.fraud_details)
        except json.JSONDecodeError:
            pass

    unread_count = Notification.query.filter_by(status='unread').count()

    return render_template('results.html',
        user=user,
        document=document,
        fraud_details=fraud_details,
        unread_count=unread_count
    )


# ─── Routes: API ──────────────────────────────────────────────────────────────

@app.route('/api/notifications/mark-read/<int:notif_id>', methods=['POST'])
@login_required
def mark_notification_read(notif_id):
    notif = Notification.query.get_or_404(notif_id)
    notif.status = 'read'
    db.session.commit()
    return jsonify({'success': True})


@app.route('/api/notifications/mark-all-read', methods=['POST'])
@officer_required
def mark_all_read():
    Notification.query.filter_by(status='unread').update({'status': 'read'})
    db.session.commit()
    return jsonify({'success': True})


@app.route('/api/stats')
@officer_required
def api_stats():
    total = Document.query.count()
    verified = Document.query.filter_by(status='verified').count()
    suspicious = Document.query.filter_by(status='suspicious').count()
    unread = Notification.query.filter_by(status='unread').count()
    return jsonify({
        'total': total,
        'verified': verified,
        'suspicious': suspicious,
        'unread_notifications': unread
    })


@app.route('/documents')
@login_required
def documents():
    user = get_current_user()
    unread_count = Notification.query.filter_by(status='unread').count()

    if user.role == 'officer':
        docs = Document.query.order_by(Document.upload_date.desc()).all()
    else:
        docs = Document.query.filter_by(user_id=user.id).order_by(Document.upload_date.desc()).all()

    return render_template('documents.html', user=user, docs=docs, unread_count=unread_count)


@app.errorhandler(403)
def forbidden(e):
    return render_template('error.html', error_code=403, message='Access Denied'), 403


@app.errorhandler(404)
def not_found(e):
    return render_template('error.html', error_code=404, message='Page Not Found'), 404


@app.errorhandler(413)
def too_large(e):
    flash('File too large. Maximum size is 16MB.', 'danger')
    return redirect(url_for('upload'))


# ─── Init DB ──────────────────────────────────────────────────────────────────

def init_db():
    with app.app_context():
        db.create_all()

        # Create demo accounts if they don't exist
        if not User.query.filter_by(email='officer@gov.in').first():
            officer = User(
                name='Government Officer',
                email='officer@gov.in',
                password_hash=generate_password_hash('officer123'),
                role='officer'
            )
            db.session.add(officer)

        if not User.query.filter_by(email='citizen@example.com').first():
            citizen = User(
                name='Demo Citizen',
                email='citizen@example.com',
                password_hash=generate_password_hash('citizen123'),
                role='citizen'
            )
            db.session.add(citizen)

        db.session.commit()
        logger.info("Database initialized with demo accounts.")


if __name__ == '__main__':
    init_db()
    print("\n" + "="*60)
    print("  AI-Based Fake Government Document Detection System")
    print("="*60)
    print("  Server: http://localhost:5000")
    print("  Demo Officer : officer@gov.in  / officer123")
    print("  Demo Citizen : citizen@example.com / citizen123")
    print("="*60 + "\n")
    app.run(debug=True, host='0.0.0.0', port=5000)

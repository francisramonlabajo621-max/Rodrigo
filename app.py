# -*- coding: utf-8 -*-
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import or_
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import (
    LoginManager,
    UserMixin,
    login_user,
    login_required,
    logout_user,
    current_user
)
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('VOCAL_BLOG_SECRET', 'sing-the-story')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///vocal_blog.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'warning'


class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    summary = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    image_url = db.Column(db.String(350), nullable=True)
    category = db.Column(db.String(60), nullable=True)
    date_posted = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    author = db.relationship('User', backref=db.backref('posts', lazy=True))
    comments = db.relationship('Comment', backref='post', cascade='all, delete-orphan', lazy='dynamic')

    def hero_image(self):
        return self.image_url or "https://images.unsplash.com/photo-1485579149621-3123dd979885?auto=format&fit=crop&w=1200&q=60"


class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    author = db.relationship('User', backref=db.backref('comments', lazy=True))


def seed_demo_posts():
    if Post.query.count() == 0:
        demo_user = User.query.filter_by(username='singer').first()
        if not demo_user:
            demo_user = User(username='singer')
            demo_user.set_password('vocalatlas')
            db.session.add(demo_user)
            db.session.commit()
        demo_posts = [
            Post(
                title="Sunrise Vocal Reset",
                summary="Gentle sirens + lip trills to shake off morning rasp before studio work.",
                content="""Started with steam inhalation, then 10 minutes of lip trills from A3 to E5.
Shifted into octave slides focusing on relaxed jaw and lifted soft palate. Passaggio felt smoother when I pictured the sound buzzing between my eyes.
Next time: record a quick clip to compare tone before and after warm-up.""",
                image_url="https://images.unsplash.com/photo-1487215078519-e21cc028cb29?auto=format&fit=crop&w=1200&q=60",
                category="Warm-up",
                author=demo_user
            ),
            Post(
                title="Loft Session w/ The Band",
                summary="Tracked two originals live - big lessons on breath pacing between stacked harmonies.",
                content="""Ran 'Neon Rivers' twice. Verse phrasing needed more air - switched to staggered breaths and suddenly the belts felt effortless.
For the bridge, layered airy head-voice doubles. Used SM7B for leads, Soyuz 1973 for background shimmer.
Mixing note: add slapback delay to first chorus ad-lib.""",
                image_url="https://images.unsplash.com/photo-1485579149621-3123dd979885?auto=format&fit=crop&w=1200&q=60",
                category="Live take",
                author=demo_user
            ),
            Post(
                title="Night Drive Set List",
                summary="Sequenced a moody cover run for Saturday's rooftop set - lean vibes and storytelling.",
                content="""Final order: 1) 'Gravity' stripped, 2) original 'Slow Motion', 3) mashup of 'Adore You' + 'Electric Feel'.
Practiced transitions with loop pedal swells. Key insight: drop 'Slow Motion' intro down a whole step to save the belt for the outro.
Need to print lyric cheats in case nerves kick in.""",
                image_url="https://images.unsplash.com/photo-1507878866276-a947ef722fee?auto=format&fit=crop&w=1200&q=60",
                category="Set list",
                author=demo_user
            )
        ]
        db.session.add_all(demo_posts)
        db.session.commit()
        second_user = User.query.filter_by(username='listener').first()
        if not second_user:
            second_user = User(username='listener')
            second_user.set_password('vocalatlas')
            db.session.add(second_user)
            db.session.commit()
        sample_comments = [
            Comment(body="Love the passaggio tip-going to try that 'forward' cue tomorrow.", post=demo_posts[0], author=second_user),
            Comment(body="Layering those airy doubles probably made the hook float. Can't wait to hear it.", post=demo_posts[1], author=demo_user)
        ]
        db.session.add_all(sample_comments)
        db.session.commit()

@app.route('/')
def index():
    query = request.args.get('q', '').strip()
    category = request.args.get('category', '').strip()
    base_query = Post.query.order_by(Post.date_posted.desc())
    if category:
        base_query = base_query.filter(Post.category.ilike(category))
    if query:
        like = f"%{query}%"
        posts = base_query.filter(or_(Post.title.ilike(like), Post.summary.ilike(like), Post.content.ilike(like))).all()
    else:
        posts = base_query.all()
    categories = db.session.query(Post.category).filter(Post.category.isnot(None)).distinct().all()
    return render_template('index.html', posts=posts, query=query, category=category, categories=[c[0] for c in categories])


@app.route('/post/<int:post_id>', methods=['GET', 'POST'])
def post_detail(post_id):
    post = Post.query.get_or_404(post_id)
    if request.method == 'POST':
        if not current_user.is_authenticated:
            flash('Log in to share a note.', 'warning')
            return redirect(url_for('login', next=url_for('post_detail', post_id=post.id)))
        body = request.form.get('body', '').strip()
        if not body:
            flash('Note cannot be empty.', 'danger')
            return redirect(url_for('post_detail', post_id=post.id))
        comment = Comment(body=body, post=post, author=current_user)
        db.session.add(comment)
        db.session.commit()
        flash('Note added.', 'success')
        return redirect(url_for('post_detail', post_id=post.id))
    comments = post.comments.order_by(Comment.created_at.desc()).all()
    return render_template('post.html', post=post, comments=comments)


@app.route('/add', methods=['GET', 'POST'])
@login_required
def add_post():
    if request.method == 'POST':
        title = request.form['title']
        summary = request.form['summary']
        content = request.form['content']
        image_url = request.form.get('image_url')
        category = request.form.get('category')
        new_post = Post(
            title=title,
            summary=summary,
            content=content,
            image_url=image_url,
            category=category,
            author=current_user
        )
        db.session.add(new_post)
        db.session.commit()
        flash('Session logged!', 'success')
        return redirect(url_for('index'))
    return render_template('add_post.html')


@app.route('/edit/<int:post_id>', methods=['GET', 'POST'])
@login_required
def edit_post(post_id):
    post = Post.query.get_or_404(post_id)
    if post.user_id != current_user.id:
        flash('You can only edit your own entries.', 'danger')
        return redirect(url_for('post_detail', post_id=post.id))
    if request.method == 'POST':
        post.title = request.form['title']
        post.summary = request.form['summary']
        post.content = request.form['content']
        post.image_url = request.form.get('image_url')
        post.category = request.form.get('category')
        db.session.commit()
        flash('Entry updated.', 'info')
        return redirect(url_for('post_detail', post_id=post.id))
    return render_template('edit_post.html', post=post)


@app.route('/delete/<int:post_id>', methods=['POST'])
@login_required
def delete_post(post_id):
    post = Post.query.get_or_404(post_id)
    if post.user_id != current_user.id:
        flash('You can only delete your own entries.', 'danger')
        return redirect(url_for('post_detail', post_id=post.id))
    db.session.delete(post)
    db.session.commit()
    flash('Entry deleted.', 'warning')
    return redirect(url_for('index'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        flash('You are already signed in.', 'info')
        return redirect(url_for('index'))
    if request.method == 'POST':
        username = request.form['username'].strip().lower()
        password = request.form['password']
        confirm = request.form['confirm_password']
        if not username or not password:
            flash('Username and password are required.', 'danger')
            return redirect(url_for('register'))
        if password != confirm:
            flash('Passwords do not match.', 'danger')
            return redirect(url_for('register'))
        if User.query.filter_by(username=username).first():
            flash('Username already exists. Try another.', 'warning')
            return redirect(url_for('register'))
        user = User(username=username)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash('Account created! Please log in.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    if request.method == 'POST':
        username = request.form['username'].strip().lower()
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            flash('Welcome back!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('index'))
        flash('Invalid username or password.', 'danger')
    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Signed out successfully.', 'info')
    return redirect(url_for('index'))


@app.context_processor
def inject_year():
    return {'current_year': datetime.utcnow().year}


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        seed_demo_posts()
    app.run(debug=True, port=5005)

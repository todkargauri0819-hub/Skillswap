from flask_socketio import SocketIO, emit, join_room, leave_room
from flask import Flask, render_template, request,redirect, url_for, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import os
from werkzeug.utils import secure_filename
from sqlalchemy import or_

app = Flask(__name__)
app.config['SECRET_KEY'] = 'skillswap_secret'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['UPLOAD_FOLDER'] = os.path.join(app.root_path, 'static', 'uploads')

# Auto create uploads folder if not exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"
socketio = SocketIO(app, cors_allowed_origins="*")
online_users = set()
# -------------------
# DATABASE MODEL
# -------------------

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)

    first_name = db.Column(db.String(100))
    last_name = db.Column(db.String(100))
    email = db.Column(db.String(120), unique=True)
    username = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(200))

    skills_offer = db.Column(db.String(300))
    skills_want = db.Column(db.String(300))

    about = db.Column(db.String(500))
    category = db.Column(db.String(100))

    # ✅ Education Fields
    college_name = db.Column(db.String(200))
    degree = db.Column(db.String(200))
    education_start = db.Column(db.String(100))
    education_end = db.Column(db.String(100))
    education_description = db.Column(db.String(500))
    profile_image = db.Column(db.String(200), default="default.png")
class SwapRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    receiver_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    status = db.Column(db.String(20), default="Pending")
    sender = db.relationship("User", foreign_keys=[sender_id])
    receiver = db.relationship("User", foreign_keys=[receiver_id])
def get_incoming_count():
    if current_user.is_authenticated:
        return SwapRequest.query.filter_by(
            receiver_id=current_user.id,
            status="Pending"
        ).count()
    return 0
class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    request_id = db.Column(db.Integer, db.ForeignKey('swap_request.id'))
    sender_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    receiver_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=db.func.now())

    sender = db.relationship("User", foreign_keys=[sender_id])
    receiver = db.relationship("User", foreign_keys=[receiver_id])
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# -------------------
# ROUTES
# -------------------

@app.route('/')
def index():
    users = User.query.all()
    count = get_incoming_count()
    return render_template(
        "index.html",
        users=users,
        incoming_requests_count=count
    )
    
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':

        first_name = request.form['first_name']
        last_name = request.form['last_name']
        email = request.form['email']
        password = generate_password_hash(request.form['password'])

        skills_offer = request.form.get('skills_offer', "")
        skills_want = request.form.get('skills_want', "")

        # ✅ Education fields
        college_name = request.form.get('college_name')
        degree = request.form.get('degree')
        education_start = request.form.get('education_start')
        education_end = request.form.get('education_end')
        education_description = request.form.get('education_description')

        if User.query.filter_by(email=email).first():
            return "Email already exists"

        new_user = User(
            first_name=first_name,
            last_name=last_name,
            email=email,
            password=password,
            skills_offer=skills_offer,
            skills_want=skills_want,
            username=email.split("@")[0],

            # ✅ SAVE EDUCATION
            college_name=college_name,
            degree=degree,
            education_start=education_start,
            education_end=education_end,
            education_description=education_description
        )

        db.session.add(new_user)
        db.session.commit()

        return redirect(url_for('login'))

    return render_template("register.html")


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('index'))
        else:
            return "Invalid Credentials"

    return render_template("login.html")


@app.route('/explore')
@login_required
def explore():

    search_query = request.args.get("search", "")
    category = request.args.get("category", "")

    query = User.query.filter(User.id != current_user.id)

    # Search filter
    if search_query:
        query = query.filter(
            or_(
                User.skills_offer.ilike(f"%{search_query}%"),
                User.skills_want.ilike(f"%{search_query}%"),
                User.first_name.ilike(f"%{search_query}%"),
                User.last_name.ilike(f"%{search_query}%")
            )
        )

    # Category filter using skills_offer instead of category column
    if category and category != "All":
        query = query.filter(
            User.skills_offer.ilike(f"%{category}%")
        )

    users = query.all()

    count = get_incoming_count()

    return render_template(
        "explore.html",
        users=users,
        incoming_requests_count=count,
        search_query=search_query,
        selected_category=category
    )

from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
import os

@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():

    edit_mode = request.args.get("edit") == "true"
    user = current_user

    if request.method == "POST":

        user.username = request.form.get("username")
        user.skills_offer = request.form.get("skills_offer")
        user.skills_want = request.form.get("skills_want")
        user.about = request.form.get("about")

        user.college_name = request.form.get("college_name")
        user.degree = request.form.get("degree")
        user.education_start = request.form.get("education_start")
        user.education_end = request.form.get("education_end")
        user.education_description = request.form.get("education_description")

        # ✅ IMAGE SAVE
        if "profile_image" in request.files:
            file = request.files["profile_image"]

            if file and file.filename != "":
                filename = secure_filename(file.filename)
                upload_folder = os.path.join("static", "uploads")

                if not os.path.exists(upload_folder):
                    os.makedirs(upload_folder)

                file.save(os.path.join(upload_folder, filename))
                user.profile_image = filename

        db.session.commit()
        return redirect(url_for("profile"))

    return render_template("profile.html", user=user, edit_mode=edit_mode)
@app.route('/send_request/<int:user_id>')
@login_required
def send_request(user_id):

    if user_id == current_user.id:
        return redirect(url_for('explore'))

    # Check if request already exists in ANY direction
    existing = SwapRequest.query.filter(
        ((SwapRequest.sender_id == current_user.id) &
         (SwapRequest.receiver_id == user_id)) |
        ((SwapRequest.sender_id == user_id) &
         (SwapRequest.receiver_id == current_user.id))
    ).first()

    if existing:
        return redirect(url_for('explore'))

    new_request = SwapRequest(
        sender_id=current_user.id,
        receiver_id=user_id
    )

    db.session.add(new_request)
    db.session.commit()

    return redirect(url_for('explore'))

@app.context_processor
def inject_request_count():
    if current_user.is_authenticated:
        count = SwapRequest.query.filter_by(
            receiver_id=current_user.id,
            status="Pending"
        ).count()
    else:
        count = 0

    return dict(incoming_requests_count=count)

@app.route("/view_user/<int:user_id>")
@login_required
def view_user(user_id):

    user = User.query.get_or_404(user_id)

    swap = SwapRequest.query.filter(
        ((SwapRequest.sender_id == current_user.id) &
         (SwapRequest.receiver_id == user_id)) |
        ((SwapRequest.sender_id == user_id) &
         (SwapRequest.receiver_id == current_user.id))
    ).first()

    return render_template("view_user.html", user=user, swap=swap)
@app.route("/requests")
@login_required
def requests():

    # Requests others sent to you
    incoming_requests = SwapRequest.query.filter_by(
        receiver_id=current_user.id
    ).all()

    # Requests you sent to others
    sent_requests = SwapRequest.query.filter_by(
        sender_id=current_user.id
    ).all()

    return render_template(
        "requests.html",
        incoming_requests=incoming_requests,
        sent_requests=sent_requests
    )
@app.route("/accept_request/<int:request_id>")
@login_required
def accept_request(request_id):
    request = SwapRequest.query.get_or_404(request_id)

    if request.receiver_id != current_user.id:
        return "Unauthorized"

    request.status = "Accepted"
    db.session.commit()

    return redirect(url_for("requests"))


@app.route("/decline_request/<int:request_id>")
@login_required
def decline_request(request_id):
    request = SwapRequest.query.get_or_404(request_id)

    if request.receiver_id != current_user.id:
        return "Unauthorized"

    request.status = "Declined"
    db.session.commit()

    return redirect(url_for("requests"))
@app.route('/chat/<int:user_id>')
@login_required
def chat(user_id):

    if user_id == current_user.id:
        return "You cannot chat with yourself"

    other_user = User.query.get_or_404(user_id)

    messages = Message.query.filter(
        ((Message.sender_id == current_user.id) & (Message.receiver_id == user_id)) |
        ((Message.sender_id == user_id) & (Message.receiver_id == current_user.id))
    ).order_by(Message.timestamp.asc()).all()

    return render_template(
        "chat.html",
        other_user=other_user,
        messages=messages
    )

@app.route('/send_message/<int:request_id>', methods=['POST'])
@login_required
def send_message(request_id):

    swap = SwapRequest.query.get_or_404(request_id)

    if swap.status != "Accepted":
        return jsonify({"error": "Not allowed"})

    if current_user.id == swap.sender_id:
        receiver_id = swap.receiver_id
    else:
        receiver_id = swap.sender_id

    message = Message(
        request_id=request_id,
        sender_id=current_user.id,
        receiver_id=receiver_id,
        content=request.form.get("content")
    )

    db.session.add(message)
    db.session.commit()

    return jsonify({"success": True})
@app.route("/about")
def about():
    return render_template("about.html")

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))



# -------------------
# API ROUTES
# -------------------

@app.route('/api/register', methods=['POST'])
def api_register():
    data = request.json

    if User.query.filter_by(email=data['email']).first():
        return jsonify({"message": "Email already exists"}), 400

    hashed_password = generate_password_hash(data['password'])

    new_user = User(
    first_name=data["first_name"],
    last_name=data["last_name"],
    email=data["email"],
    password=hashed_password,
    skills_offer=data.get("skills_offer"),
    skills_want=data.get("skills_want"),

    # ✅ Education
    college_name=data.get("college_name"),
    degree=data.get("degree"),
    education_start=data.get("education_start"),
    education_end=data.get("education_end"),
    education_description=data.get("education_description")
)

    db.session.add(new_user)
    db.session.commit()

    login_user(new_user)

    return jsonify({"message": "Registered successfully"}), 200



@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.json
    user = User.query.filter_by(email=data['email']).first()

    if user and check_password_hash(user.password, data['password']):
        login_user(user)
        return jsonify({"message": "Login successful"}), 200

    return jsonify({"message": "Invalid credentials"}), 401

# ---------------- SOCKET EVENTS ---------------- #

@socketio.on("connect")
def handle_connect():
    if current_user.is_authenticated:
        room = f"user_{current_user.id}"
        join_room(room)
        print(f"User {current_user.id} connected and joined {room}")
    else:
        print("Unauthenticated user tried to connect")

@socketio.on("send_message")
def handle_send_message(data):

    if not current_user.is_authenticated:
        return

    sender_id = current_user.id
    receiver_id = data["receiver_id"]
    message_text = data["message"]

    new_msg = Message(
        sender_id=sender_id,
        receiver_id=receiver_id,
        content=message_text
    )

    db.session.add(new_msg)
    db.session.commit()

    message_data = {
        "message": message_text,
        "sender_id": sender_id,
        "receiver_id": receiver_id
    }

    # Send to receiver
    socketio.emit("receive_message", message_data, room=f"user_{receiver_id}")

    # Send back to sender (so it appears instantly)
    socketio.emit("receive_message", message_data, room=f"user_{sender_id}")
    
@socketio.on("video_offer")
def handle_video_offer(data):
    # log receipt to help debugging
    print("🛎  video_offer from", current_user.id, "->", data.get("to"))
    socketio.emit("video_offer", {
        "offer": data["offer"],
        "from": current_user.id
    }, room=f"user_{data['to']}")

@socketio.on("video_answer")
def handle_video_answer(data):
    print("🔔 video_answer for", data.get("to"))
    socketio.emit("video_answer", {
        "answer": data["answer"]
    }, room=f"user_{data['to']}")

@socketio.on("ice_candidate")
def handle_ice_candidate(data):
    print("❄️ ice_candidate for", data.get("to"))
    socketio.emit("ice_candidate", {
        "candidate": data["candidate"]
    }, room=f"user_{data['to']}")

@socketio.on("end_call")
def handle_end_call(data):
    emit("end_call", room=f"user_{data['to']}")
@socketio.on("call_user")
def handle_call_user(data):
    emit("call_user", {
        "offer": data["offer"],
        "from": current_user.id
    }, room=f"user_{data['to']}")

@socketio.on("answer_call")
def handle_answer_call(data):
    emit("answer_call", {
        "answer": data["answer"]
    }, room=f"user_{data['to']}")

@socketio.on("disconnect")
def handle_disconnect(reason):
    if current_user.is_authenticated:
        online_users.discard(current_user.id)
        print(f"User {current_user.id} disconnected")
@socketio.on("typing")
def handle_typing(data):
    emit("show_typing", {"user": data["user"]}, room=data["room"])                  
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    print("🚀 Server starting...") 
    socketio.run(app, debug=True)

    
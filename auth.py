from flask import jsonify
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from models import User, db
from datetime import timedelta

jwt = JWTManager()

def init_auth(app):
    jwt.init_app(app)
    
    @jwt.unauthorized_loader
    def unauthorized_response(callback):
        return jsonify({
            'error': 'Missing or invalid token'
        }), 401

def authenticate_user(email, password):
    user = User.query.filter_by(email=email).first()
    if user and user.check_password(password):
        return user
    return None

def register_user(email, password):
    if User.query.filter_by(email=email).first():
        return None  # User already exists
    
    user = User(email=email)
    user.set_password(password)
    
    db.session.add(user)
    db.session.commit()
    
    return user
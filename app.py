from flask import Flask, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity, create_access_token
from models import db, User, Advertisement
from auth import init_auth, authenticate_user, register_user, jwt
from datetime import timedelta
import os

app = Flask(__name__)

# Configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///advertisements.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['JWT_SECRET_KEY'] = os.environ.get('JWT_SECRET', 'your-secret-key-here')
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=24)

# Initialize extensions
db.init_app(app)
init_auth(app)

# Create tables
with app.app_context():
    db.create_all()

# Error handlers
@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Resource not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

# Auth routes
@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    
    if not data or not data.get('email') or not data.get('password'):
        return jsonify({'error': 'Email and password are required'}), 400
    
    user = register_user(data['email'], data['password'])
    
    if user:
        access_token = create_access_token(identity=user.id)
        return jsonify({
            'message': 'User created successfully',
            'access_token': access_token,
            'user': user.to_dict()
        }), 201
    else:
        return jsonify({'error': 'User with this email already exists'}), 400

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    
    if not data or not data.get('email') or not data.get('password'):
        return jsonify({'error': 'Email and password are required'}), 400
    
    user = authenticate_user(data['email'], data['password'])
    
    if user:
        access_token = create_access_token(identity=user.id)
        return jsonify({
            'access_token': access_token,
            'user': user.to_dict()
        }), 200
    else:
        return jsonify({'error': 'Invalid credentials'}), 401

# Advertisement routes
@app.route('/api/advertisements', methods=['POST'])
@jwt_required()
def create_advertisement():
    data = request.get_json()
    
    if not data or not data.get('title') or not data.get('description'):
        return jsonify({'error': 'Title and description are required'}), 400
    
    current_user_id = get_jwt_identity()
    
    advertisement = Advertisement(
        title=data['title'],
        description=data['description'],
        owner_id=current_user_id
    )
    
    db.session.add(advertisement)
    db.session.commit()
    
    return jsonify({
        'message': 'Advertisement created successfully',
        'advertisement': advertisement.to_dict()
    }), 201

@app.route('/api/advertisements/<int:ad_id>', methods=['GET'])
def get_advertisement(ad_id):
    advertisement = Advertisement.query.get(ad_id)
    
    if not advertisement:
        return jsonify({'error': 'Advertisement not found'}), 404
    
    return jsonify({'advertisement': advertisement.to_dict()}), 200

@app.route('/api/advertisements/<int:ad_id>', methods=['PUT'])
@jwt_required()
def update_advertisement(ad_id):
    advertisement = Advertisement.query.get(ad_id)
    current_user_id = get_jwt_identity()
    
    if not advertisement:
        return jsonify({'error': 'Advertisement not found'}), 404
    
    if advertisement.owner_id != current_user_id:
        return jsonify({'error': 'Permission denied. You can only edit your own advertisements'}), 403
    
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    if 'title' in data:
        advertisement.title = data['title']
    if 'description' in data:
        advertisement.description = data['description']
    
    db.session.commit()
    
    return jsonify({
        'message': 'Advertisement updated successfully',
        'advertisement': advertisement.to_dict()
    }), 200

@app.route('/api/advertisements/<int:ad_id>', methods=['DELETE'])
@jwt_required()
def delete_advertisement(ad_id):
    advertisement = Advertisement.query.get(ad_id)
    current_user_id = get_jwt_identity()
    
    if not advertisement:
        return jsonify({'error': 'Advertisement not found'}), 404
    
    if advertisement.owner_id != current_user_id:
        return jsonify({'error': 'Permission denied. You can only delete your own advertisements'}), 403
    
    db.session.delete(advertisement)
    db.session.commit()
    
    return jsonify({'message': 'Advertisement deleted successfully'}), 200

@app.route('/api/advertisements', methods=['GET'])
def list_advertisements():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    
    advertisements = Advertisement.query.order_by(Advertisement.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return jsonify({
        'advertisements': [ad.to_dict() for ad in advertisements.items],
        'total': advertisements.total,
        'pages': advertisements.pages,
        'current_page': page
    }), 200

@app.route('/api/user/advertisements', methods=['GET'])
@jwt_required()
def get_user_advertisements():
    current_user_id = get_jwt_identity()
    
    advertisements = Advertisement.query.filter_by(owner_id=current_user_id).order_by(
        Advertisement.created_at.desc()
    ).all()
    
    return jsonify({
        'advertisements': [ad.to_dict() for ad in advertisements]
    }), 200

@app.route('/')
def hello():
    return 'Hello World!'

if __name__ == '__main__':
    app.run(debug=True)


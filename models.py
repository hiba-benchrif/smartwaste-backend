"""
SmartWaste - Database Models (SQLAlchemy + SQLite)
"""

from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import json

db = SQLAlchemy()

class Bin(db.Model):
    """Modèle Poubelle"""
    __tablename__ = 'bins'
    
    id = db.Column(db.Integer, primary_key=True)
    address = db.Column(db.String(200), nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    capacity_liters = db.Column(db.Integer, default=1000)
    bin_type = db.Column(db.String(50), default='Ménager')  # Ménager, Recyclable, Verre
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relations
    levels = db.relationship('BinLevel', backref='bin', lazy=True, cascade='all, delete-orphan')
    alerts = db.relationship('Alert', backref='bin', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'address': self.address,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'capacity_liters': self.capacity_liters,
            'bin_type': self.bin_type,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    @property
    def current_fill(self):
        """Retourne le dernier niveau de remplissage"""
        latest = BinLevel.query.filter_by(bin_id=self.id).order_by(BinLevel.timestamp.desc()).first()
        return latest.fill_percentage if latest else 0


class BinLevel(db.Model):
    """Historique des niveaux de remplissage (données IoT)"""
    __tablename__ = 'bin_levels'
    
    id = db.Column(db.Integer, primary_key=True)
    bin_id = db.Column(db.Integer, db.ForeignKey('bins.id'), nullable=False)
    fill_percentage = db.Column(db.Float, nullable=False)
    distance_cm = db.Column(db.Float)  # Distance mesurée par le capteur
    temperature = db.Column(db.Float)  # Optionnel
    humidity = db.Column(db.Float)     # Optionnel
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    sensor_id = db.Column(db.String(50))  # ID du capteur Raspberry Pi
    
    def to_dict(self):
        return {
            'id': self.id,
            'bin_id': self.bin_id,
            'fill_percentage': self.fill_percentage,
            'distance_cm': self.distance_cm,
            'temperature': self.temperature,
            'humidity': self.humidity,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'sensor_id': self.sensor_id
        }


class Alert(db.Model):
    """Alertes"""
    __tablename__ = 'alerts'
    
    id = db.Column(db.Integer, primary_key=True)
    bin_id = db.Column(db.Integer, db.ForeignKey('bins.id'), nullable=False)
    message = db.Column(db.String(500), nullable=False)
    alert_type = db.Column(db.String(50), default='fill_level')  # fill_level, temperature, etc.
    status = db.Column(db.String(20), default='active')  # active, resolved, dismissed
    priority = db.Column(db.String(20), default='medium')  # low, medium, high, critical
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    resolved_at = db.Column(db.DateTime)
    
    def to_dict(self):
        return {
            'id': self.id,
            'bin_id': self.bin_id,
            'bin_address': self.bin.address if self.bin else None,
            'message': self.message,
            'alert_type': self.alert_type,
            'status': self.status,
            'priority': self.priority,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'resolved_at': self.resolved_at.isoformat() if self.resolved_at else None
        }


class User(db.Model):
    """Utilisateurs"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256))  # Stocker le hash, pas le password!
    role = db.Column(db.String(20), default='driver')  # admin, driver
    name = db.Column(db.String(100))
    email = db.Column(db.String(120), unique=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'role': self.role,
            'name': self.name,
            'email': self.email,
            'is_active': self.is_active
        }


class SensorDevice(db.Model):
    """Dispositifs IoT (Raspberry Pi)"""
    __tablename__ = 'sensor_devices'
    
    id = db.Column(db.Integer, primary_key=True)
    sensor_id = db.Column(db.String(50), unique=True, nullable=False)
    bin_id = db.Column(db.Integer, db.ForeignKey('bins.id'))
    device_type = db.Column(db.String(50), default='RaspberryPi')
    firmware_version = db.Column(db.String(20))
    last_seen = db.Column(db.DateTime)
    is_online = db.Column(db.Boolean, default=False)
    config = db.Column(db.Text)  # JSON config
    
    def to_dict(self):
        return {
            'id': self.id,
            'sensor_id': self.sensor_id,
            'bin_id': self.bin_id,
            'device_type': self.device_type,
            'firmware_version': self.firmware_version,
            'last_seen': self.last_seen.isoformat() if self.last_seen else None,
            'is_online': self.is_online,
            'config': json.loads(self.config) if self.config else {}
        }


# ============================================
# FONCTIONS UTILITAIRES
# ============================================

def init_db(app):
    """Initialiser la base de données"""
    db.init_app(app)
    with app.app_context():
        db.create_all()
        print("✅ Base de données initialisée")


def seed_database():
    """Peupler la base avec des données de démonstration"""
    # Vérifier si déjà peuplée
    if Bin.query.first() is not None:
        print("📊 Base déjà peuplée")
        return
    
    # Créer des poubelles
    bins_data = [
        {"address": "Place de la République", "latitude": 48.8566, "longitude": 2.3522, "capacity_liters": 1000, "bin_type": "Ménager"},
        {"address": "Rue de Rivoli", "latitude": 48.8570, "longitude": 2.3550, "capacity_liters": 800, "bin_type": "Recyclable"},
        {"address": "Avenue des Champs-Élysées", "latitude": 48.8580, "longitude": 2.3500, "capacity_liters": 1200, "bin_type": "Ménager"},
        {"address": "Boulevard Haussmann", "latitude": 48.8550, "longitude": 2.3480, "capacity_liters": 900, "bin_type": "Verre"},
        {"address": "Rue de la Paix", "latitude": 48.8590, "longitude": 2.3530, "capacity_liters": 750, "bin_type": "Recyclable"},
        {"address": "Place de la Bastille", "latitude": 48.8540, "longitude": 2.3600, "capacity_liters": 1100, "bin_type": "Ménager"},
        {"address": "Rue de Vaugirard", "latitude": 48.8520, "longitude": 2.3400, "capacity_liters": 850, "bin_type": "Verre"},
        {"address": "Place Saint-Michel", "latitude": 48.8535, "longitude": 2.3440, "capacity_liters": 950, "bin_type": "Recyclable"},
    ]
    
    for data in bins_data:
        bin_obj = Bin(**data)
        db.session.add(bin_obj)
    
    # Créer des utilisateurs
    users_data = [
        {"username": "admin", "password_hash": "admin123", "role": "admin", "name": "Administrateur Principal", "email": "admin@smartwaste.fr"},
        {"username": "driver1", "password_hash": "driver123", "role": "driver", "name": "Jean Dupont", "email": "jean.dupont@smartwaste.fr"},
    ]
    
    for data in users_data:
        user = User(**data)
        db.session.add(user)
    
    # Créer des capteurs IoT
    for i in range(1, 5):
        sensor = SensorDevice(
            sensor_id=f"RPI-{i:03d}",
            bin_id=i,
            device_type="RaspberryPi3B",
            firmware_version="1.0.0",
            is_online=True
        )
        db.session.add(sensor)
    
    db.session.commit()
    print("📊 Base de données peuplée avec succès!")

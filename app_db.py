"""
SmartWaste - Backend API Flask/RESTful avec SQLite
Système Intelligent de Gestion des Déchets Urbains
"""

from flask import Flask, jsonify, request
from flask_restful import Api, Resource
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta
from models import db, Bin, BinLevel, Alert, User, SensorDevice, init_db, seed_database
import json
import math
import os

# ============================================
# FLASK APP CONFIGURATION
# ============================================

app = Flask(__name__)

# Configuration SQLite
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{os.path.join(BASE_DIR, "smartwaste.db")}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# CORS pour Next.js
CORS(app)

# API RESTful
api = Api(app)

# Initialiser la base de données
init_db(app)

# Peupler avec données démo (première exécution)
with app.app_context():
    seed_database()

# ============================================
# HELPER FUNCTIONS
# ============================================

def haversine_distance(lat1, lon1, lat2, lon2):
    """
    Formule de Haversine pour calculer la distance entre deux points GPS
    Retourne la distance en kilomètres
    """
    R = 6371  # Rayon de la Terre en km
    
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)
    
    a = math.sin(delta_lat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    
    return R * c


def predict_fill_time(bin_obj):
    """
    Prédiction ML du temps avant remplissage
    (Basée sur l'historique des niveaux)
    """
    # Récupérer les dernières mesures
    levels = BinLevel.query.filter_by(bin_id=bin_obj.id).order_by(BinLevel.timestamp.desc()).limit(10).all()
    
    if len(levels) < 2:
        # Pas assez de données, utiliser une estimation
        remaining = 100 - (bin_obj.current_fill if hasattr(bin_obj, 'current_fill') else 50)
        return remaining * 2  # 2 heures par % restant
    
    # Calculer le taux de remplissage moyen par heure
    time_diffs = []
    for i in range(len(levels) - 1):
        time_diff = (levels[i].timestamp - levels[i+1].timestamp).total_seconds() / 3600
        fill_diff = levels[i].fill_percentage - levels[i+1].fill_percentage
        if time_diff > 0 and fill_diff > 0:
            time_diffs.append(fill_diff / time_diff)
    
    if not time_diffs:
        return 48  # Défaut: 48h
    
    avg_rate = sum(time_diffs) / len(time_diffs)
    remaining = 100 - levels[0].fill_percentage
    
    if avg_rate <= 0:
        return 999
    
    hours = remaining / avg_rate
    return round(hours, 1)


# ============================================
# API RESOURCES
# ============================================

class BinListResource(Resource):
    """GET /api/bins - Liste toutes les poubelles"""
    def get(self):
        bins = Bin.query.filter_by(is_active=True).all()
        
        result = []
        for b in bins:
            latest = BinLevel.query.filter_by(bin_id=b.id).order_by(BinLevel.timestamp.desc()).first()
            result.append({
                **b.to_dict(),
                'fill_percentage': latest.fill_percentage if latest else 0,
                'last_updated': latest.timestamp.isoformat() if latest else None
            })
        
        return jsonify({
            "success": True,
            "count": len(result),
            "data": result
        })


class BinResource(Resource):
    """GET /api/bins/<id> - Détails d'une poubelle"""
    def get(self, bin_id):
        bin_obj = Bin.query.get(bin_id)
        
        if not bin_obj:
            return jsonify({"success": False, "error": "Poubelle non trouvée"}), 404
        
        latest = BinLevel.query.filter_by(bin_id=bin_id).order_by(BinLevel.timestamp.desc()).first()
        
        return jsonify({
            "success": True,
            "data": {
                **bin_obj.to_dict(),
                'fill_percentage': latest.fill_percentage if latest else 0,
                'last_updated': latest.timestamp.isoformat() if latest else None
            }
        })


class NearbyBinsResource(Resource):
    """GET /api/nearby-bins - Poubelles à proximité (Haversine)"""
    def get(self):
        try:
            lat = float(request.args.get('lat', 48.8566))
            lng = float(request.args.get('lng', 2.3522))
            radius = float(request.args.get('radius', 2))
        except ValueError:
            return jsonify({"success": False, "error": "Paramètres invalides"}), 400
        
        bins = Bin.query.filter_by(is_active=True).all()
        nearby = []
        
        for b in bins:
            distance = haversine_distance(lat, lng, b.latitude, b.longitude)
            if distance <= radius:
                latest = BinLevel.query.filter_by(bin_id=b.id).order_by(BinLevel.timestamp.desc()).first()
                nearby.append({
                    **b.to_dict(),
                    'fill_percentage': latest.fill_percentage if latest else 0,
                    'last_updated': latest.timestamp.isoformat() if latest else None,
                    'distance_km': round(distance, 3)
                })
        
        nearby.sort(key=lambda x: x['distance_km'])
        
        return jsonify({
            "success": True,
            "search_params": {"latitude": lat, "longitude": lng, "radius_km": radius},
            "count": len(nearby),
            "data": nearby
        })


class SensorDataResource(Resource):
    """POST /api/sensor-data - Recevoir les données des capteurs IoT (Raspberry Pi)"""
    def post(self):
        data = request.get_json()
        
        if not data:
            return jsonify({"success": False, "error": "Données JSON requises"}), 400
        
        bin_id = data.get('bin_id')
        fill_percentage = data.get('fill_percentage')
        distance_cm = data.get('distance_cm')
        sensor_id = data.get('sensor_id')
        temperature = data.get('temperature')
        humidity = data.get('humidity')
        
        if bin_id is None or fill_percentage is None:
            return jsonify({"success": False, "error": "bin_id et fill_percentage requis"}), 400
        
        # Vérifier que la poubelle existe
        bin_obj = Bin.query.get(bin_id)
        if not bin_obj:
            return jsonify({"success": False, "error": "Poubelle non trouvée"}), 404
        
        # Créer l'enregistrement de niveau
        level = BinLevel(
            bin_id=bin_id,
            fill_percentage=fill_percentage,
            distance_cm=distance_cm,
            sensor_id=sensor_id,
            temperature=temperature,
            humidity=humidity
        )
        db.session.add(level)
        
        # Mettre à jour le capteur
        if sensor_id:
            sensor = SensorDevice.query.filter_by(sensor_id=sensor_id).first()
            if sensor:
                sensor.last_seen = datetime.utcnow()
                sensor.is_online = True
        
        # Créer une alerte si nécessaire
        if fill_percentage >= 80:
            alert = Alert(
                bin_id=bin_id,
                message=f"Poubelle quasi pleine ({fill_percentage}%)",
                alert_type='fill_level',
                priority='high' if fill_percentage >= 90 else 'medium'
            )
            db.session.add(alert)
        
        db.session.commit()
        
        return jsonify({
            "success": True,
            "message": "Données enregistrées",
            "data": {
                "bin_id": bin_id,
                "fill_percentage": fill_percentage,
                "timestamp": datetime.utcnow().isoformat()
            }
        })


class AlertsResource(Resource):
    """GET /api/alerts - Liste des alertes"""
    def get(self):
        status = request.args.get('status', 'active')
        
        query = Alert.query
        if status != 'all':
            query = query.filter_by(status=status)
        
        alerts = query.order_by(Alert.created_at.desc()).limit(50).all()
        
        return jsonify({
            "success": True,
            "count": len(alerts),
            "data": [a.to_dict() for a in alerts]
        })


class AlertResolveResource(Resource):
    """PUT /api/alerts/<id>/resolve - Résoudre une alerte"""
    def put(self, alert_id):
        alert = Alert.query.get(alert_id)
        if not alert:
            return jsonify({"success": False, "error": "Alerte non trouvée"}), 404
        
        alert.status = 'resolved'
        alert.resolved_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({
            "success": True,
            "message": "Alerte résolue",
            "data": alert.to_dict()
        })


class StatsResource(Resource):
    """GET /api/stats - Statistiques globales"""
    def get(self):
        total_bins = Bin.query.filter_by(is_active=True).count()
        
        # Calculer le niveau moyen
        bins = Bin.query.filter_by(is_active=True).all()
        fills = []
        for b in bins:
            latest = BinLevel.query.filter_by(bin_id=b.id).order_by(BinLevel.timestamp.desc()).first()
            if latest:
                fills.append(latest.fill_percentage)
        
        avg_fill = sum(fills) / len(fills) if fills else 0
        critical_bins = len([f for f in fills if f >= 80])
        
        # Par type
        by_type = {}
        for b in bins:
            bin_type = b.bin_type
            if bin_type not in by_type:
                by_type[bin_type] = {"count": 0, "total_fill": 0}
            by_type[bin_type]["count"] += 1
            latest = BinLevel.query.filter_by(bin_id=b.id).order_by(BinLevel.timestamp.desc()).first()
            if latest:
                by_type[bin_type]["total_fill"] += latest.fill_percentage
        
        for t in by_type:
            by_type[t]["avg_fill"] = round(by_type[t]["total_fill"] / by_type[t]["count"], 1)
            del by_type[t]["total_fill"]
        
        # Alertes actives
        active_alerts = Alert.query.filter_by(status='active').count()
        
        return jsonify({
            "success": True,
            "data": {
                "total_bins": total_bins,
                "active_bins": total_bins,
                "average_fill": round(avg_fill, 1),
                "critical_bins": critical_bins,
                "by_type": by_type,
                "active_alerts": active_alerts,
                "total_readings": BinLevel.query.count()
            }
        })


class LoginResource(Resource):
    """POST /api/login - Authentification"""
    def post(self):
        data = request.get_json()
        
        if not data:
            return jsonify({"success": False, "error": "Données JSON requises"}), 400
        
        username = data.get('username')
        password = data.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        # Note: En production, utiliser bcrypt pour vérifier le hash
        if user and user.password_hash == password:
            user_safe = {k: v for k, v in user.to_dict().items() if k not in ['password_hash']}
            return jsonify({
                "success": True,
                "message": "Connexion réussie",
                "user": user_safe
            })
        
        return jsonify({"success": False, "error": "Identifiants incorrects"}), 401


class PredictResource(Resource):
    """GET /api/predict/<id> - Prédiction ML pour une poubelle"""
    def get(self, bin_id):
        bin_obj = Bin.query.get(bin_id)
        if not bin_obj:
            return jsonify({"success": False, "error": "Poubelle non trouvée"}), 404
        
        latest = BinLevel.query.filter_by(bin_id=bin_id).order_by(BinLevel.timestamp.desc()).first()
        current_fill = latest.fill_percentage if latest else 0
        
        hours = predict_fill_time(bin_obj)
        
        return jsonify({
            "success": True,
            "data": {
                "bin_id": bin_id,
                "current_fill": current_fill,
                "hours_until_full": hours,
                "predicted_full_date": (datetime.utcnow() + timedelta(hours=hours)).isoformat(),
                "recommendation": "Collecte urgente" if hours < 12 else "Planifier collecte" if hours < 24 else "Pas urgent"
            }
        })


class PriorityBinsResource(Resource):
    """GET /api/priority-bins - Poubelles prioritaires pour chauffeurs"""
    def get(self):
        bins = Bin.query.filter_by(is_active=True).all()
        priority = []
        
        for b in bins:
            latest = BinLevel.query.filter_by(bin_id=b.id).order_by(BinLevel.timestamp.desc()).first()
            if latest and latest.fill_percentage >= 70:
                hours = predict_fill_time(b)
                priority.append({
                    **b.to_dict(),
                    'fill_percentage': latest.fill_percentage,
                    'last_updated': latest.timestamp.isoformat(),
                    'hours_until_full': hours,
                    'priority': 'high' if latest.fill_percentage >= 80 else 'medium'
                })
        
        priority.sort(key=lambda x: (-1 if x['priority'] == 'high' else 0, -x['fill_percentage']))
        
        return jsonify({
            "success": True,
            "count": len(priority),
            "data": priority
        })


class HistoryResource(Resource):
    """GET /api/history - Historique des niveaux"""
    def get(self):
        bin_id = request.args.get('bin_id', type=int)
        limit = request.args.get('limit', 100, type=int)
        
        query = BinLevel.query
        if bin_id:
            query = query.filter_by(bin_id=bin_id)
        
        levels = query.order_by(BinLevel.timestamp.desc()).limit(limit).all()
        
        return jsonify({
            "success": True,
            "count": len(levels),
            "data": [l.to_dict() for l in levels]
        })


class SensorsResource(Resource):
    """GET /api/sensors - Liste des capteurs IoT"""
    def get(self):
        sensors = SensorDevice.query.all()
        return jsonify({
            "success": True,
            "count": len(sensors),
            "data": [s.to_dict() for s in sensors]
        })


# ============================================
# ROUTES
# ============================================

api.add_resource(BinListResource, '/api/bins')
api.add_resource(BinResource, '/api/bins/<int:bin_id>')
api.add_resource(NearbyBinsResource, '/api/nearby-bins')
api.add_resource(SensorDataResource, '/api/sensor-data')
api.add_resource(AlertsResource, '/api/alerts')
api.add_resource(AlertResolveResource, '/api/alerts/<int:alert_id>/resolve')
api.add_resource(StatsResource, '/api/stats')
api.add_resource(LoginResource, '/api/login')
api.add_resource(PredictResource, '/api/predict/<int:bin_id>')
api.add_resource(PriorityBinsResource, '/api/priority-bins')
api.add_resource(HistoryResource, '/api/history')
api.add_resource(SensorsResource, '/api/sensors')


# ============================================
# HOME ROUTE
# ============================================

@app.route('/')
def home():
    return jsonify({
        "name": "SmartWaste API",
        "version": "2.0.0",
        "description": "Système Intelligent de Gestion des Déchets avec SQLite",
        "database": "SQLite",
        "endpoints": {
            "GET /api/bins": "Liste toutes les poubelles",
            "GET /api/bins/<id>": "Détails d'une poubelle",
            "GET /api/nearby-bins?lat=&lng=&radius=": "Poubelles à proximité (Haversine)",
            "POST /api/sensor-data": "Recevoir données capteurs IoT (Raspberry Pi)",
            "GET /api/alerts": "Liste des alertes",
            "PUT /api/alerts/<id>/resolve": "Résoudre une alerte",
            "GET /api/stats": "Statistiques globales",
            "POST /api/login": "Authentification",
            "GET /api/predict/<id>": "Prédiction ML",
            "GET /api/priority-bins": "Poubelles prioritaires",
            "GET /api/history": "Historique des niveaux",
            "GET /api/sensors": "Liste des capteurs IoT"
        }
    })


if __name__ == '__main__':
    print("=" * 50)
    print("🗑️ SmartWaste API Server v2.0")
    print("=" * 50)
    print("📡 Starting Flask server on port 5001...")
    print("🗄️ Database: SQLite (smartwaste.db)")
    print("🔗 http://localhost:5001")
    print("=" * 50)
    app.run(host='0.0.0.0', port=5001, debug=True)

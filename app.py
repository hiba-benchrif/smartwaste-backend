"""
SmartWaste - Backend API Flask/RESTful
Système Intelligent de Gestion des Déchets Urbains
"""

from flask import Flask, jsonify, request
from flask_restful import Api, Resource
from flask_cors import CORS
from datetime import datetime, timedelta
import json
import math
import random

app = Flask(__name__)
api = Api(app)
CORS(app)  # Enable CORS for Next.js frontend

# ============================================
# DATABASE SIMULATION (In-memory for demo)
# ============================================

# Poubelles avec données IoT simulées
BINS = [
    {
        "id": 1,
        "address": "Place de la République",
        "latitude": 48.8566,
        "longitude": 2.3522,
        "fill_percentage": 45,
        "capacity_liters": 1000,
        "bin_type": "Ménager",
        "is_active": True,
        "last_updated": "2024-01-15 14:30:00"
    },
    {
        "id": 2,
        "address": "Rue de Rivoli",
        "latitude": 48.8570,
        "longitude": 2.3550,
        "fill_percentage": 78,
        "capacity_liters": 800,
        "bin_type": "Recyclable",
        "is_active": True,
        "last_updated": "2024-01-15 14:25:00"
    },
    {
        "id": 3,
        "address": "Avenue des Champs-Élysées",
        "latitude": 48.8580,
        "longitude": 2.3500,
        "fill_percentage": 92,
        "capacity_liters": 1200,
        "bin_type": "Ménager",
        "is_active": True,
        "last_updated": "2024-01-15 14:20:00"
    },
    {
        "id": 4,
        "address": "Boulevard Haussmann",
        "latitude": 48.8550,
        "longitude": 2.3480,
        "fill_percentage": 30,
        "capacity_liters": 900,
        "bin_type": "Verre",
        "is_active": True,
        "last_updated": "2024-01-15 14:15:00"
    },
    {
        "id": 5,
        "address": "Rue de la Paix",
        "latitude": 48.8590,
        "longitude": 2.3530,
        "fill_percentage": 55,
        "capacity_liters": 750,
        "bin_type": "Recyclable",
        "is_active": True,
        "last_updated": "2024-01-15 14:10:00"
    },
    {
        "id": 6,
        "address": "Place de la Bastille",
        "latitude": 48.8540,
        "longitude": 2.3600,
        "fill_percentage": 88,
        "capacity_liters": 1100,
        "bin_type": "Ménager",
        "is_active": True,
        "last_updated": "2024-01-15 14:05:00"
    },
    {
        "id": 7,
        "address": "Rue de Vaugirard",
        "latitude": 48.8520,
        "longitude": 2.3400,
        "fill_percentage": 65,
        "capacity_liters": 850,
        "bin_type": "Verre",
        "is_active": True,
        "last_updated": "2024-01-15 14:00:00"
    },
    {
        "id": 8,
        "address": "Place Saint-Michel",
        "latitude": 48.8535,
        "longitude": 2.3440,
        "fill_percentage": 40,
        "capacity_liters": 950,
        "bin_type": "Recyclable",
        "is_active": True,
        "last_updated": "2024-01-15 13:55:00"
    }
]

# Utilisateurs
USERS = [
    {
        "id": 1,
        "username": "admin",
        "password": "admin123",  # In real app, use bcrypt hash
        "role": "admin",
        "name": "Administrateur Principal",
        "email": "admin@smartwaste.fr"
    },
    {
        "id": 2,
        "username": "driver1",
        "password": "driver123",
        "role": "driver",
        "name": "Jean Dupont",
        "email": "jean.dupont@smartwaste.fr"
    }
]

# Historique des niveaux (pour ML)
LEVELS_HISTORY = []

# Alertes
ALERTS = []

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


def predict_fill_time(bin_data):
    """
    Prédiction ML simple du temps avant remplissage
    (Dans un vrai projet, utiliser scikit-learn avec modèle entraîné)
    """
    fill_rate = random.uniform(5, 15)  # % par jour (simulé)
    remaining = 100 - bin_data['fill_percentage']
    days_until_full = remaining / fill_rate if fill_rate > 0 else 999
    hours = int(days_until_full * 24)
    return hours


def generate_alerts():
    """Génère des alertes pour les poubelles critiques"""
    global ALERTS
    ALERTS = []
    for bin_data in BINS:
        if bin_data['fill_percentage'] >= 80:
            ALERTS.append({
                "id": len(ALERTS) + 1,
                "bin_id": bin_data['id'],
                "bin_address": bin_data['address'],
                "message": f"Poubelle quasi pleine ({bin_data['fill_percentage']}%)",
                "status": "active",
                "priority": "high" if bin_data['fill_percentage'] >= 90 else "medium",
                "created_at": datetime.now().isoformat()
            })
    return ALERTS


# ============================================
# API RESOURCES
# ============================================

class BinListResource(Resource):
    """GET /api/bins - Liste toutes les poubelles"""
    def get(self):
        return jsonify({
            "success": True,
            "count": len(BINS),
            "data": BINS
        })


class BinResource(Resource):
    """GET /api/bins/<id> - Détails d'une poubelle"""
    def get(self, bin_id):
        bin_data = next((b for b in BINS if b['id'] == bin_id), None)
        if bin_data:
            return jsonify({
                "success": True,
                "data": bin_data
            })
        return jsonify({
            "success": False,
            "error": "Poubelle non trouvée"
        }), 404


class NearbyBinsResource(Resource):
    """GET /api/nearby-bins - Poubelles à proximité (Haversine)"""
    def get(self):
        try:
            lat = float(request.args.get('lat', 48.8566))
            lng = float(request.args.get('lng', 2.3522))
            radius = float(request.args.get('radius', 2))
        except ValueError:
            return jsonify({
                "success": False,
                "error": "Paramètres invalides"
            }), 400
        
        nearby = []
        for bin_data in BINS:
            distance = haversine_distance(lat, lng, bin_data['latitude'], bin_data['longitude'])
            if distance <= radius:
                nearby.append({
                    **bin_data,
                    "distance_km": round(distance, 3)
                })
        
        # Trier par distance
        nearby.sort(key=lambda x: x['distance_km'])
        
        return jsonify({
            "success": True,
            "search_params": {
                "latitude": lat,
                "longitude": lng,
                "radius_km": radius
            },
            "count": len(nearby),
            "data": nearby
        })


class SensorDataResource(Resource):
    """POST /api/sensor-data - Recevoir les données des capteurs IoT"""
    def post(self):
        data = request.get_json()
        
        if not data:
            return jsonify({
                "success": False,
                "error": "Données JSON requises"
            }), 400
        
        bin_id = data.get('bin_id')
        fill_percentage = data.get('fill_percentage')
        distance_cm = data.get('distance_cm')
        
        if not all([bin_id, fill_percentage is not None]):
            return jsonify({
                "success": False,
                "error": "bin_id et fill_percentage requis"
            }), 400
        
        # Mettre à jour la poubelle
        bin_data = next((b for b in BINS if b['id'] == bin_id), None)
        if bin_data:
            bin_data['fill_percentage'] = fill_percentage
            bin_data['last_updated'] = datetime.now().isoformat()
            
            # Ajouter à l'historique
            LEVELS_HISTORY.append({
                "bin_id": bin_id,
                "fill_percentage": fill_percentage,
                "distance_cm": distance_cm,
                "timestamp": datetime.now().isoformat()
            })
            
            # Vérifier si alerte nécessaire
            if fill_percentage >= 80:
                generate_alerts()
        
        return jsonify({
            "success": True,
            "message": "Données enregistrées",
            "timestamp": datetime.now().isoformat()
        })


class AlertsResource(Resource):
    """GET /api/alerts - Liste des alertes"""
    def get(self):
        alerts = generate_alerts()
        return jsonify({
            "success": True,
            "count": len(alerts),
            "data": alerts
        })


class StatsResource(Resource):
    """GET /api/stats - Statistiques globales"""
    def get(self):
        total_bins = len(BINS)
        active_bins = len([b for b in BINS if b['is_active']])
        avg_fill = sum(b['fill_percentage'] for b in BINS) / total_bins if total_bins > 0 else 0
        critical_bins = len([b for b in BINS if b['fill_percentage'] >= 80])
        
        # Par type
        by_type = {}
        for bin_data in BINS:
            bin_type = bin_data['bin_type']
            if bin_type not in by_type:
                by_type[bin_type] = {"count": 0, "avg_fill": 0, "total_fill": 0}
            by_type[bin_type]["count"] += 1
            by_type[bin_type]["total_fill"] += bin_data['fill_percentage']
        
        for bin_type in by_type:
            by_type[bin_type]["avg_fill"] = round(
                by_type[bin_type]["total_fill"] / by_type[bin_type]["count"], 1
            )
            del by_type[bin_type]["total_fill"]
        
        return jsonify({
            "success": True,
            "data": {
                "total_bins": total_bins,
                "active_bins": active_bins,
                "average_fill": round(avg_fill, 1),
                "critical_bins": critical_bins,
                "by_type": by_type,
                "active_alerts": len(generate_alerts())
            }
        })


class LoginResource(Resource):
    """POST /api/login - Authentification"""
    def post(self):
        data = request.get_json()
        
        if not data:
            return jsonify({
                "success": False,
                "error": "Données JSON requises"
            }), 400
        
        username = data.get('username')
        password = data.get('password')
        
        user = next((u for u in USERS if u['username'] == username and u['password'] == password), None)
        
        if user:
            # Ne pas renvoyer le mot de passe
            user_safe = {k: v for k, v in user.items() if k != 'password'}
            return jsonify({
                "success": True,
                "message": "Connexion réussie",
                "user": user_safe
            })
        
        return jsonify({
            "success": False,
            "error": "Identifiants incorrects"
        }), 401


class PredictResource(Resource):
    """GET /api/predict/<id> - Prédiction ML pour une poubelle"""
    def get(self, bin_id):
        bin_data = next((b for b in BINS if b['id'] == bin_id), None)
        if not bin_data:
            return jsonify({
                "success": False,
                "error": "Poubelle non trouvée"
            }), 404
        
        hours = predict_fill_time(bin_data)
        
        return jsonify({
            "success": True,
            "data": {
                "bin_id": bin_id,
                "current_fill": bin_data['fill_percentage'],
                "hours_until_full": hours,
                "predicted_full_date": (datetime.now() + timedelta(hours=hours)).isoformat(),
                "recommendation": "Collecte recommandée" if hours < 24 else "Pas urgent"
            }
        })


class PriorityBinsResource(Resource):
    """GET /api/priority-bins - Poubelles prioritaires pour chauffeurs"""
    def get(self):
        priority = []
        for bin_data in BINS:
            if bin_data['fill_percentage'] >= 70:
                hours = predict_fill_time(bin_data)
                priority.append({
                    **bin_data,
                    "hours_until_full": hours,
                    "priority": "high" if bin_data['fill_percentage'] >= 80 else "medium"
                })
        
        # Trier par priorité puis par remplissage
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
        
        if bin_id:
            history = [h for h in LEVELS_HISTORY if h['bin_id'] == bin_id]
        else:
            history = LEVELS_HISTORY
        
        return jsonify({
            "success": True,
            "count": len(history),
            "data": history[-100:]  # Derniers 100 enregistrements
        })


# ============================================
# ROUTES
# ============================================

api.add_resource(BinListResource, '/api/bins')
api.add_resource(BinResource, '/api/bins/<int:bin_id>')
api.add_resource(NearbyBinsResource, '/api/nearby-bins')
api.add_resource(SensorDataResource, '/api/sensor-data')
api.add_resource(AlertsResource, '/api/alerts')
api.add_resource(StatsResource, '/api/stats')
api.add_resource(LoginResource, '/api/login')
api.add_resource(PredictResource, '/api/predict/<int:bin_id>')
api.add_resource(PriorityBinsResource, '/api/priority-bins')
api.add_resource(HistoryResource, '/api/history')


# ============================================
# HOME ROUTE
# ============================================

@app.route('/')
def home():
    return jsonify({
        "name": "SmartWaste API",
        "version": "1.0.0",
        "description": "Système Intelligent de Gestion des Déchets",
        "endpoints": {
            "GET /api/bins": "Liste toutes les poubelles",
            "GET /api/bins/<id>": "Détails d'une poubelle",
            "GET /api/nearby-bins?lat=&lng=&radius=": "Poubelles à proximité",
            "POST /api/sensor-data": "Recevoir données capteurs IoT",
            "GET /api/alerts": "Liste des alertes",
            "GET /api/stats": "Statistiques globales",
            "POST /api/login": "Authentification",
            "GET /api/predict/<id>": "Prédiction ML",
            "GET /api/priority-bins": "Poubelles prioritaires",
            "GET /api/history": "Historique des niveaux"
        }
    })


if __name__ == '__main__':
    print("🗑️ SmartWaste API Server")
    print("=" * 40)
    print("📡 Starting Flask server on port 5001...")
    print("🔗 http://localhost:5001")
    print("=" * 40)
    app.run(host='0.0.0.0', port=5001, debug=True)

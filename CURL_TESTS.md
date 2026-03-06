# 📡 SmartWaste API - Tests cURL

Documentation complète pour tester l'API Flask avec cURL.

## 🚀 Démarrage du serveur

```bash
# Aller dans le dossier backend
cd backend

# Installer les dépendances (si nécessaire)
pip install flask flask-restful flask-cors

# Lancer le serveur
python app.py
```

Le serveur démarre sur `http://localhost:5001`

---

## 📋 Endpoints API

### 1. 🏠 Accueil

```bash
# Voir tous les endpoints disponibles
curl http://localhost:5001/
```

**Réponse:**
```json
{
  "name": "SmartWaste API",
  "version": "1.0.0",
  "endpoints": {...}
}
```

---

### 2. 🗑️ Liste des poubelles

```bash
# GET - Toutes les poubelles
curl http://localhost:5001/api/bins
```

**Réponse:**
```json
{
  "success": true,
  "count": 8,
  "data": [
    {
      "id": 1,
      "address": "Place de la République",
      "latitude": 48.8566,
      "longitude": 2.3522,
      "fill_percentage": 45,
      "bin_type": "Ménager",
      ...
    }
  ]
}
```

---

### 3. 📍 Poubelle par ID

```bash
# GET - Détails d'une poubelle spécifique
curl http://localhost:5001/api/bins/1
```

---

### 4. 📍 Poubelles à proximité (Haversine)

```bash
# GET - Poubelles dans un rayon de 2km
curl "http://localhost:5001/api/nearby-bins?lat=48.8566&lng=2.3522&radius=2"

# GET - Rayon de 5km
curl "http://localhost:5001/api/nearby-bins?lat=48.8566&lng=2.3522&radius=5"
```

**Paramètres:**
- `lat` - Latitude (défaut: 48.8566)
- `lng` - Longitude (défaut: 2.3522)
- `radius` - Rayon en km (défaut: 2)

**Réponse:**
```json
{
  "success": true,
  "search_params": {
    "latitude": 48.8566,
    "longitude": 2.3522,
    "radius_km": 2
  },
  "count": 5,
  "data": [
    {
      "id": 1,
      "address": "Place de la République",
      "distance_km": 0.234,
      ...
    }
  ]
}
```

---

### 5. 📡 Envoyer données capteur IoT

```bash
# POST - Simuler l'envoi de données d'un capteur
curl -X POST http://localhost:5001/api/sensor-data \
  -H "Content-Type: application/json" \
  -d '{
    "bin_id": 1,
    "fill_percentage": 85,
    "distance_cm": 15
  }'
```

**Réponse:**
```json
{
  "success": true,
  "message": "Données enregistrées",
  "timestamp": "2024-01-15T14:30:00"
}
```

---

### 6. 🔔 Alertes

```bash
# GET - Toutes les alertes actives
curl http://localhost:5001/api/alerts
```

**Réponse:**
```json
{
  "success": true,
  "count": 3,
  "data": [
    {
      "id": 1,
      "bin_id": 3,
      "bin_address": "Avenue des Champs-Élysées",
      "message": "Poubelle quasi pleine (92%)",
      "status": "active",
      "priority": "high"
    }
  ]
}
```

---

### 7. 📊 Statistiques

```bash
# GET - Statistiques globales
curl http://localhost:5001/api/stats
```

**Réponse:**
```json
{
  "success": true,
  "data": {
    "total_bins": 8,
    "active_bins": 8,
    "average_fill": 61.6,
    "critical_bins": 3,
    "by_type": {
      "Ménager": {"count": 3, "avg_fill": 75.0},
      "Recyclable": {"count": 3, "avg_fill": 57.7},
      "Verre": {"count": 2, "avg_fill": 47.5}
    }
  }
}
```

---

### 8. 🔐 Authentification

```bash
# POST - Connexion Admin
curl -X POST http://localhost:5001/api/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "password": "admin123"
  }'

# POST - Connexion Chauffeur
curl -X POST http://localhost:5001/api/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "driver1",
    "password": "driver123"
  }'
```

**Réponse succès:**
```json
{
  "success": true,
  "message": "Connexion réussie",
  "user": {
    "id": 1,
    "username": "admin",
    "role": "admin",
    "name": "Administrateur Principal"
  }
}
```

**Réponse erreur:**
```json
{
  "success": false,
  "error": "Identifiants incorrects"
}
```

---

### 9. 🤖 Prédiction ML

```bash
# GET - Prédiction pour une poubelle
curl http://localhost:5001/api/predict/1
```

**Réponse:**
```json
{
  "success": true,
  "data": {
    "bin_id": 1,
    "current_fill": 45,
    "hours_until_full": 72,
    "predicted_full_date": "2024-01-18T14:30:00",
    "recommendation": "Pas urgent"
  }
}
```

---

### 10. 🚛 Poubelles prioritaires (Chauffeurs)

```bash
# GET - Poubelles à collecter en priorité
curl http://localhost:5001/api/priority-bins
```

**Réponse:**
```json
{
  "success": true,
  "count": 4,
  "data": [
    {
      "id": 3,
      "address": "Avenue des Champs-Élysées",
      "fill_percentage": 92,
      "priority": "high",
      "hours_until_full": 5
    }
  ]
}
```

---

### 11. 📜 Historique des niveaux

```bash
# GET - Tout l'historique
curl http://localhost:5001/api/history

# GET - Historique d'une poubelle spécifique
curl "http://localhost:5001/api/history?bin_id=1"
```

---

## 🧪 Tests automatisés

### Script de test complet

```bash
#!/bin/bash
# test_api.sh

API="http://localhost:5001"

echo "🧪 Test SmartWaste API"
echo "======================"

echo "\n1️⃣  Test Accueil"
curl -s $API/ | jq .

echo "\n2️⃣  Test Liste Poubelles"
curl -s $API/api/bins | jq '.count'

echo "\n3️⃣  Test Poubelle #1"
curl -s $API/api/bins/1 | jq '.data.address'

echo "\n4️⃣  Test Poubelles à proximité"
curl -s "$API/api/nearby-bins?lat=48.8566&lng=2.3522&radius=5" | jq '.count'

echo "\n5️⃣  Test Statistiques"
curl -s $API/api/stats | jq '.data'

echo "\n6️⃣  Test Alertes"
curl -s $API/api/alerts | jq '.count'

echo "\n7️⃣  Test Login Admin"
curl -s -X POST $API/api/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}' | jq '.user.role'

echo "\n8️⃣  Test Prédiction ML"
curl -s $API/api/predict/1 | jq '.data'

echo "\n9️⃣  Test Poubelles prioritaires"
curl -s $API/api/priority-bins | jq '.count'

echo "\n✅ Tous les tests terminés!"
```

---

## 📱 Test avec données IoT simulées

```bash
# Simuler plusieurs envois de capteurs
for i in {1..5}; do
  fill=$((RANDOM % 100))
  curl -X POST http://localhost:5001/api/sensor-data \
    -H "Content-Type: application/json" \
    -d "{\"bin_id\": 1, \"fill_percentage\": $fill, \"distance_cm\": $((100 - fill))}"
  echo "Envoi $i: $fill%"
  sleep 1
done
```

---

## 🔧 Variables d'environnement

```bash
# Définir l'URL de base
export API_URL="http://localhost:5001"

# Utiliser la variable
curl $API_URL/api/bins
```

---

## 📊 Comptes de test

| Rôle | Username | Password |
|------|----------|----------|
| Admin | `admin` | `admin123` |
| Chauffeur | `driver1` | `driver123` |

---

*Document généré pour SmartWaste API - Flask/RESTful*

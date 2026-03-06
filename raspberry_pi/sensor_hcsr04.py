#!/usr/bin/env python3
"""
SmartWaste - Script Raspberry Pi avec Capteur HC-SR04
======================================================

Ce script mesure le niveau de remplissage d'une poubelle avec un capteur
ultrasons HC-SR04 et envoie les données à l'API Flask.

Matériel requis:
- Raspberry Pi (3B+ ou 4 recommandé)
- Capteur ultrasons HC-SR04
- Résistances 1kΩ et 2kΩ (pour diviseur de tension)
- Fils de connexion

Connexions:
- VCC -> Pin 2 (5V)
- GND -> Pin 6 (GND)
- TRIG -> GPIO 23 (Pin 16)
- ECHO -> GPIO 24 (Pin 18) via diviseur de tension

Installation:
    pip install RPi.GPIO requests

Usage:
    python sensor_hcsr04.py --sensor-id RPI-001 --api-url http://localhost:5001
"""

import RPi.GPIO as GPIO
import time
import requests
import argparse
import json
from datetime import datetime

# ============================================
# CONFIGURATION
# ============================================

# Pins GPIO
TRIG_PIN = 23
ECHO_PIN = 24

# Dimensions de la poubelle (en cm)
BIN_HEIGHT = 100  # Hauteur totale
SENSOR_OFFSET = 5  # Distance du capteur au bord supérieur
MAX_DISTANCE = BIN_HEIGHT - SENSOR_OFFSET  # Distance max mesurable

# Configuration
READING_INTERVAL = 600  # Secondes entre les lectures (10 min)
API_ENDPOINT = "/api/sensor-data"


class HCSR04Sensor:
    """Classe pour le capteur HC-SR04"""
    
    def __init__(self, trig_pin=TRIG_PIN, echo_pin=ECHO_PIN):
        self.trig_pin = trig_pin
        self.echo_pin = echo_pin
        self.setup_gpio()
    
    def setup_gpio(self):
        """Configuration des GPIO"""
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(self.trig_pin, GPIO.OUT)
        GPIO.setup(self.echo_pin, GPIO.IN)
        GPIO.output(self.trig_pin, False)
        time.sleep(0.1)  # Laisser le capteur s'initialiser
        print("✅ GPIO configuré")
    
    def measure_distance(self):
        """
        Mesure la distance avec le capteur HC-SR04
        Retourne la distance en cm
        """
        # Envoyer une impulsion de 10µs
        GPIO.output(self.trig_pin, True)
        time.sleep(0.00001)
        GPIO.output(self.trig_pin, False)
        
        # Mesurer le temps de l'écho
        start_time = time.time()
        stop_time = time.time()
        timeout = time.time() + 0.1  # Timeout de 100ms
        
        # Attendre le début de l'écho
        while GPIO.input(self.echo_pin) == 0:
            start_time = time.time()
            if start_time > timeout:
                return -1  # Erreur timeout
        
        # Attendre la fin de l'écho
        while GPIO.input(self.echo_pin) == 1:
            stop_time = time.time()
            if stop_time - start_time > 0.1:  # Max 100ms
                return -1  # Erreur
        
        # Calculer la distance
        # Vitesse du son = 34300 cm/s
        # Distance = temps * vitesse / 2 (aller-retour)
        elapsed_time = stop_time - start_time
        distance = (elapsed_time * 34300) / 2
        
        return round(distance, 2)
    
    def read_multiple(self, samples=5, delay=0.1):
        """
        Prend plusieurs mesures et retourne la moyenne
        Pour plus de précision
        """
        measurements = []
        
        for _ in range(samples):
            dist = self.measure_distance()
            if dist > 0 and dist < MAX_DISTANCE + 20:  # Filtrer les valeurs aberrantes
                measurements.append(dist)
            time.sleep(delay)
        
        if not measurements:
            return -1
        
        # Retourner la médiane pour éviter les outliers
        measurements.sort()
        return measurements[len(measurements) // 2]
    
    def cleanup(self):
        """Nettoyer les GPIO"""
        GPIO.cleanup()
        print("🧹 GPIO nettoyé")


class SmartWasteClient:
    """Client pour l'API SmartWaste"""
    
    def __init__(self, api_url, sensor_id, bin_id=None):
        self.api_url = api_url.rstrip('/')
        self.sensor_id = sensor_id
        self.bin_id = bin_id
    
    def calculate_fill_percentage(self, distance_cm):
        """
        Calcule le pourcentage de remplissage
        distance_cm: distance mesurée du capteur au niveau des déchets
        
        Formule:
        - Si distance = MAX_DISTANCE -> poubelle vide (0%)
        - Si distance = 0 -> poubelle pleine (100%)
        """
        if distance_cm <= 0:
            return 100  # Plein ou erreur
        
        if distance_cm >= MAX_DISTANCE:
            return 0  # Vide
        
        fill = ((MAX_DISTANCE - distance_cm) / MAX_DISTANCE) * 100
        return round(fill, 1)
    
    def send_data(self, distance_cm, fill_percentage, temperature=None, humidity=None):
        """Envoie les données à l'API Flask"""
        
        payload = {
            "bin_id": self.bin_id,
            "sensor_id": self.sensor_id,
            "distance_cm": distance_cm,
            "fill_percentage": fill_percentage,
            "temperature": temperature,
            "humidity": humidity,
            "timestamp": datetime.now().isoformat()
        }
        
        try:
            response = requests.post(
                f"{self.api_url}{API_ENDPOINT}",
                json=payload,
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                print(f"📤 Données envoyées: {fill_percentage}% ({distance_cm}cm)")
                return True
            else:
                print(f"❌ Erreur API: {response.status_code}")
                return False
                
        except requests.exceptions.RequestException as e:
            print(f"❌ Erreur connexion: {e}")
            return False
    
    def register_sensor(self):
        """Enregistre le capteur auprès de l'API"""
        try:
            response = requests.get(f"{self.api_url}/api/bins")
            if response.status_code == 200:
                print(f"✅ Connecté à l'API: {self.api_url}")
                return True
        except:
            print(f"❌ Impossible de connecter à l'API: {self.api_url}")
            return False


def main():
    parser = argparse.ArgumentParser(description='SmartWaste - Capteur IoT')
    parser.add_argument('--sensor-id', required=True, help='ID du capteur (ex: RPI-001)')
    parser.add_argument('--bin-id', type=int, required=True, help='ID de la poubelle')
    parser.add_argument('--api-url', default='http://localhost:5001', help='URL de l\'API')
    parser.add_argument('--interval', type=int, default=600, help='Intervalle en secondes')
    parser.add_argument('--once', action='store_true', help='Une seule lecture')
    args = parser.parse_args()
    
    print("=" * 50)
    print("🗑️ SmartWaste - Capteur IoT Raspberry Pi")
    print("=" * 50)
    print(f"📡 Sensor ID: {args.sensor_id}")
    print(f"🗑️ Bin ID: {args.bin_id}")
    print(f"🔗 API: {args.api_url}")
    print("=" * 50)
    
    # Initialiser le capteur
    sensor = HCSR04Sensor()
    client = SmartWasteClient(args.api_url, args.sensor_id, args.bin_id)
    
    # Vérifier connexion API
    if not client.register_sensor():
        sensor.cleanup()
        return
    
    try:
        while True:
            print(f"\n📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            
            # Mesurer la distance
            distance = sensor.read_multiple(samples=5)
            
            if distance > 0:
                # Calculer le remplissage
                fill_percentage = client.calculate_fill_percentage(distance)
                
                print(f"📏 Distance: {distance} cm")
                print(f"📊 Remplissage: {fill_percentage}%")
                
                # Envoyer à l'API
                client.send_data(distance, fill_percentage)
                
                # Alerte si > 80%
                if fill_percentage >= 80:
                    print("⚠️ ALERTE: Poubelle quasi pleine!")
            else:
                print("❌ Erreur de mesure")
            
            if args.once:
                break
            
            print(f"⏳ Prochaine lecture dans {args.interval}s...")
            time.sleep(args.interval)
            
    except KeyboardInterrupt:
        print("\n👋 Arrêt demandé")
    finally:
        sensor.cleanup()


if __name__ == '__main__':
    main()

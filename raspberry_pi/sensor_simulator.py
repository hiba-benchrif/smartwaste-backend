#!/usr/bin/env python3
"""
SmartWaste - Simulateur de Capteur IoT (sans matériel)

Ce script simule un capteur HC-SR04 pour tester l'API sans Raspberry Pi.

Usage:
    python sensor_simulator.py --sensor-id RPI-001 --bin-id 1 --api-url http://localhost:5001
"""

import requests
import time
import random
import argparse
from datetime import datetime


class SimulatedSensor:
    """Simulateur de capteur HC-SR04"""
    
    def __init__(self, sensor_id, bin_id, api_url):
        self.sensor_id = sensor_id
        self.bin_id = bin_id
        self.api_url = api_url.rstrip('/')
        self.current_fill = random.randint(20, 60)  # Niveau initial
    
    def simulate_reading(self):
        """Simule une lecture du capteur avec variation réaliste"""
        # Variation aléatoire (+/- 5%)
        change = random.uniform(-5, 10)  # Tendance à augmenter
        self.current_fill = max(0, min(100, self.current_fill + change))
        
        # Distance simulée (basée sur un conteneur de 100cm)
        max_distance = 95
        distance = max_distance * (1 - self.current_fill / 100)
        
        return round(distance, 1), round(self.current_fill, 1)
    
    def send_data(self, distance, fill_percentage):
        """Envoie les données à l'API Flask"""
        payload = {
            "bin_id": self.bin_id,
            "sensor_id": self.sensor_id,
            "distance_cm": distance,
            "fill_percentage": fill_percentage,
            "timestamp": datetime.now().isoformat()
        }
        
        try:
            response = requests.post(
                f"{self.api_url}/api/sensor-data",
                json=payload,
                timeout=10
            )
            
            if response.status_code == 200:
                print(f"📤 [{datetime.now().strftime('%H:%M:%S')}] "
                      f"Bin #{self.bin_id}: {fill_percentage}% ({distance}cm) ✅")
                return True
            else:
                print(f"❌ Erreur API: {response.status_code}")
                return False
                
        except requests.exceptions.RequestException as e:
            print(f"❌ Erreur connexion: {e}")
            return False
    
    def run(self, interval=60, count=None):
        """Exécute la simulation"""
        print("=" * 50)
        print("🗑️ SmartWaste - Simulateur IoT")
        print("=" * 50)
        print(f"📡 Sensor: {self.sensor_id}")
        print(f"🗑️ Bin: #{self.bin_id}")
        print(f"🔗 API: {self.api_url}")
        print(f"⏱️ Intervalle: {interval}s")
        print("=" * 50)
        print()
        
        iteration = 0
        while True:
            iteration += 1
            
            # Simuler une lecture
            distance, fill = self.simulate_reading()
            
            # Envoyer à l'API
            self.send_data(distance, fill)
            
            # Alerte si plein
            if fill >= 80:
                print(f"   ⚠️ ALERTE: Poubelle #{self.bin_id} quasi pleine!")
            
            if count and iteration >= count:
                break
            
            time.sleep(interval)


def simulate_multiple_sensors(api_url, num_bins=8, interval=30):
    """Simule plusieurs capteurs en parallèle"""
    print("=" * 50)
    print("🗑️ SmartWaste - Simulation Multi-Capteurs")
    print("=" * 50)
    print(f"📊 {num_bins} capteurs simulés")
    print(f"⏱️ Intervalle: {interval}s")
    print("=" * 50)
    
    # Créer un capteur pour chaque poubelle
    sensors = []
    fills = [random.randint(30, 70) for _ in range(num_bins)]
    
    while True:
        print(f"\n📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("-" * 40)
        
        for bin_id in range(1, num_bins + 1):
            # Variation du niveau
            change = random.uniform(-3, 8)
            fills[bin_id - 1] = max(0, min(100, fills[bin_id - 1] + change))
            
            distance = 95 * (1 - fills[bin_id - 1] / 100)
            fill = round(fills[bin_id - 1], 1)
            
            # Envoyer
            payload = {
                "bin_id": bin_id,
                "sensor_id": f"RPI-{bin_id:03d}",
                "distance_cm": round(distance, 1),
                "fill_percentage": fill,
                "timestamp": datetime.now().isoformat()
            }
            
            try:
                response = requests.post(
                    f"{api_url}/api/sensor-data",
                    json=payload,
                    timeout=5
                )
                
                status = "🔴" if fill >= 80 else "🟡" if fill >= 50 else "🟢"
                result = "✅" if response.status_code == 200 else "❌"
                print(f"  {status} Bin #{bin_id}: {fill:5.1f}% {result}")
                
            except Exception as e:
                print(f"  ❌ Bin #{bin_id}: Erreur - {e}")
        
        print(f"\n⏳ Prochaine mise à jour dans {interval}s...")
        time.sleep(interval)


def main():
    parser = argparse.ArgumentParser(description='SmartWaste - Simulateur IoT')
    parser.add_argument('--sensor-id', default='RPI-001', help='ID du capteur')
    parser.add_argument('--bin-id', type=int, default=1, help='ID de la poubelle')
    parser.add_argument('--api-url', default='http://localhost:5001', help='URL API')
    parser.add_argument('--interval', type=int, default=60, help='Intervalle (s)')
    parser.add_argument('--count', type=int, help='Nombre de lectures')
    parser.add_argument('--multi', action='store_true', help='Simuler plusieurs capteurs')
    args = parser.parse_args()
    
    if args.multi:
        simulate_multiple_sensors(args.api_url, interval=args.interval)
    else:
        sensor = SimulatedSensor(args.sensor_id, args.bin_id, args.api_url)
        sensor.run(interval=args.interval, count=args.count)


if __name__ == '__main__':
    main()

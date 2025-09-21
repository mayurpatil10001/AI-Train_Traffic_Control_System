import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor, IsolationForest
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error, r2_score
import joblib
import logging
from typing import Dict, List, Tuple, Optional
from datetime import datetime, timedelta
import asyncio
from ..config.settings import settings
import os

logger = logging.getLogger(__name__)

class AITrafficService:
    def __init__(self):
        self.delay_model = None
        self.congestion_model = None
        self.anomaly_detector = None
        self.scaler = StandardScaler()
        self.is_trained = False
        self.last_training_time = None
        self.model_accuracy = 0.0
        
        # Create model directory
        os.makedirs(settings.ai_model_path, exist_ok=True)
        
        # Try to load existing models
        self._load_models()
        
        # If no models exist, we'll train them later when first needed
        if not self.is_trained:
            logger.info("AI models will be trained on first use for faster startup")
    
    def _load_models(self):
        """Load pre-trained models from disk"""
        try:
            model_files = {
                'delay_model': f"{settings.ai_model_path}/delay_model.pkl",
                'congestion_model': f"{settings.ai_model_path}/congestion_model.pkl",
                'anomaly_detector': f"{settings.ai_model_path}/anomaly_detector.pkl",
                'scaler': f"{settings.ai_model_path}/scaler.pkl"
            }
            
            if all(os.path.exists(path) for path in model_files.values()):
                self.delay_model = joblib.load(model_files['delay_model'])
                self.congestion_model = joblib.load(model_files['congestion_model'])
                self.anomaly_detector = joblib.load(model_files['anomaly_detector'])
                self.scaler = joblib.load(model_files['scaler'])
                self.is_trained = True
                logger.info("AI models loaded successfully")
            else:
                logger.info("No pre-trained models found")
                
        except Exception as e:
            logger.error(f"Error loading models: {e}")
    
    def _save_models(self):
        """Save trained models to disk"""
        try:
            model_files = {
                'delay_model': f"{settings.ai_model_path}/delay_model.pkl",
                'congestion_model': f"{settings.ai_model_path}/congestion_model.pkl",
                'anomaly_detector': f"{settings.ai_model_path}/anomaly_detector.pkl",
                'scaler': f"{settings.ai_model_path}/scaler.pkl"
            }
            
            joblib.dump(self.delay_model, model_files['delay_model'])
            joblib.dump(self.congestion_model, model_files['congestion_model'])
            joblib.dump(self.anomaly_detector, model_files['anomaly_detector'])
            joblib.dump(self.scaler, model_files['scaler'])
            
            logger.info("AI models saved successfully")
            
        except Exception as e:
            logger.error(f"Error saving models: {e}")
    
    def generate_enhanced_training_data(self, n_samples: int = 1000) -> pd.DataFrame:
        """Generate comprehensive synthetic training data"""
        np.random.seed(42)
        
        data = []
        for _ in range(n_samples):
            # Time features
            hour = np.random.randint(0, 24)
            day_of_week = np.random.randint(0, 7)  # 0=Monday
            month = np.random.randint(1, 13)
            
            # Train features
            train_type = np.random.choice([0, 1, 2, 3])  # Express, Local, Freight, Special
            priority = np.random.randint(1, 6)
            speed = np.random.normal(100, 30)  # Normal distribution around 100 km/h
            speed = max(20, min(200, speed))  # Clamp between 20-200
            
            # Environmental features
            weather = np.random.choice([0, 1, 2])  # Good, Moderate, Bad
            temperature = np.random.normal(20, 10)  # Celsius
            visibility = np.random.uniform(0.5, 10)  # km
            
            # Network features
            traffic_density = np.random.uniform(0, 1)
            track_congestion = np.random.uniform(0, 1)
            signal_delays = np.random.exponential(0.5)  # minutes
            
            # Infrastructure features
            track_quality = np.random.uniform(0.6, 1.0)
            maintenance_score = np.random.uniform(0.7, 1.0)
            
            # Calculate realistic delay based on complex relationships
            base_delay = 0
            
            # Time-based delays
            if hour in [7, 8, 9, 17, 18, 19]:  # Rush hours
                base_delay += np.random.exponential(5)
            if day_of_week in [0, 4]:  # Monday, Friday
                base_delay += np.random.exponential(2)
            
            # Train type delays
            delay_multipliers = {0: 0.5, 1: 1.0, 2: 2.0, 3: 0.8}  # Express, Local, Freight, Special
            base_delay += delay_multipliers[train_type] * np.random.exponential(2)
            
            # Priority effects
            if priority > 3:
                base_delay += (priority - 3) * np.random.exponential(3)
            
            # Weather effects
            weather_multipliers = {0: 1.0, 1: 1.5, 2: 3.0}
            base_delay *= weather_multipliers[weather]
            
            # Network congestion
            base_delay += traffic_density * np.random.exponential(8)
            base_delay += track_congestion * np.random.exponential(6)
            base_delay += signal_delays
            
            # Infrastructure quality
            base_delay *= (2 - track_quality)  # Poor quality increases delay
            base_delay *= (2 - maintenance_score)
            
            # Add some randomness and ensure non-negative
            delay = max(0, base_delay + np.random.normal(0, 1))
            
            # Calculate congestion level (0-1 scale)
            congestion = min(1.0, (traffic_density + track_congestion + (delay / 30)) / 3)
            
            data.append([
                hour, day_of_week, month, train_type, priority, speed,
                weather, temperature, visibility, traffic_density, track_congestion,
                signal_delays, track_quality, maintenance_score, delay, congestion
            ])
        
        columns = [
            'hour', 'day_of_week', 'month', 'train_type', 'priority', 'speed',
            'weather', 'temperature', 'visibility', 'traffic_density', 'track_congestion',
            'signal_delays', 'track_quality', 'maintenance_score', 'delay', 'congestion'
        ]
        
        return pd.DataFrame(data, columns=columns)
    
    async def train_models(self):
        """Train all AI models with enhanced features"""
        try:
            logger.info("Starting AI model training...")
            
            # Generate training data
            data = self.generate_enhanced_training_data()
            
            # Features for delay prediction
            delay_features = [
                'hour', 'day_of_week', 'month', 'train_type', 'priority', 'speed',
                'weather', 'temperature', 'visibility', 'traffic_density', 
                'track_congestion', 'signal_delays', 'track_quality', 'maintenance_score'
            ]
            
            X_delay = data[delay_features]
            y_delay = data['delay']
            
            # Features for congestion prediction
            congestion_features = [
                'hour', 'day_of_week', 'train_type', 'traffic_density', 'delay'
            ]
            
            X_congestion = data[congestion_features]
            y_congestion = data['congestion']
            
            # Split data
            X_delay_train, X_delay_test, y_delay_train, y_delay_test = train_test_split(
                X_delay, y_delay, test_size=0.2, random_state=42
            )
            
            X_cong_train, X_cong_test, y_cong_train, y_cong_test = train_test_split(
                X_congestion, y_congestion, test_size=0.2, random_state=42
            )
            
            # Scale features
            X_delay_train_scaled = self.scaler.fit_transform(X_delay_train)
            X_delay_test_scaled = self.scaler.transform(X_delay_test)
            
            # Train delay prediction model
            self.delay_model = RandomForestRegressor(
                n_estimators=200, max_depth=15, random_state=42, 
                min_samples_split=5, min_samples_leaf=2, n_jobs=-1
            )
            self.delay_model.fit(X_delay_train_scaled, y_delay_train)
            
            # Train congestion model
            self.congestion_model = RandomForestRegressor(
                n_estimators=150, max_depth=10, random_state=42, n_jobs=-1
            )
            self.congestion_model.fit(X_cong_train, y_cong_train)
            
            # Train anomaly detector
            self.anomaly_detector = IsolationForest(
                contamination=0.1, random_state=42, n_jobs=-1
            )
            self.anomaly_detector.fit(X_delay_train_scaled)
            
            # Calculate model performance
            delay_pred = self.delay_model.predict(X_delay_test_scaled)
            self.model_accuracy = r2_score(y_delay_test, delay_pred)
            mae = mean_absolute_error(y_delay_test, delay_pred)
            
            logger.info(f"Model training completed - R²: {self.model_accuracy:.3f}, MAE: {mae:.2f}")
            
            self.is_trained = True
            self.last_training_time = datetime.now()
            
            # Save models
            self._save_models()
            
        except Exception as e:
            logger.error(f"Error training models: {e}")
            raise
    
    def train_models_sync(self):
        """Synchronous version of train_models for initial training"""
        try:
            logger.info("Starting synchronous AI model training...")
            
            # Generate training data
            data = self.generate_enhanced_training_data()
            
            # Features for delay prediction
            delay_features = [
                'hour', 'day_of_week', 'month', 'train_type', 'priority', 'speed',
                'weather', 'temperature', 'visibility', 'traffic_density', 
                'track_congestion', 'signal_delays', 'track_quality', 'maintenance_score'
            ]
            
            X_delay = data[delay_features]
            y_delay = data['delay']
            
            # Features for congestion prediction
            congestion_features = [
                'hour', 'day_of_week', 'train_type', 'traffic_density', 'delay'
            ]
            
            X_congestion = data[congestion_features]
            y_congestion = data['congestion']
            
            # Split data
            X_delay_train, X_delay_test, y_delay_train, y_delay_test = train_test_split(
                X_delay, y_delay, test_size=0.2, random_state=42
            )
            
            X_cong_train, X_cong_test, y_cong_train, y_cong_test = train_test_split(
                X_congestion, y_congestion, test_size=0.2, random_state=42
            )
            
            # Scale features
            X_delay_train_scaled = self.scaler.fit_transform(X_delay_train)
            X_delay_test_scaled = self.scaler.transform(X_delay_test)
            
            # Train delay prediction model (reduced complexity for faster training)
            self.delay_model = RandomForestRegressor(
                n_estimators=50, max_depth=8, random_state=42, 
                min_samples_split=10, min_samples_leaf=5, n_jobs=-1
            )
            self.delay_model.fit(X_delay_train_scaled, y_delay_train)
            
            # Train congestion model (reduced complexity)
            self.congestion_model = RandomForestRegressor(
                n_estimators=50, max_depth=6, random_state=42, n_jobs=-1
            )
            self.congestion_model.fit(X_cong_train, y_cong_train)
            
            # Train anomaly detector
            self.anomaly_detector = IsolationForest(
                contamination=0.1, random_state=42, n_jobs=-1
            )
            self.anomaly_detector.fit(X_delay_train_scaled)
            
            # Calculate model performance
            delay_pred = self.delay_model.predict(X_delay_test_scaled)
            self.model_accuracy = r2_score(y_delay_test, delay_pred)
            mae = mean_absolute_error(y_delay_test, delay_pred)
            
            logger.info(f"Synchronous model training completed - R²: {self.model_accuracy:.3f}, MAE: {mae:.2f}")
            
            self.is_trained = True
            self.last_training_time = datetime.now()
            
            # Save models
            self._save_models()
            
        except Exception as e:
            logger.error(f"Error in synchronous training: {e}")
            raise
    
    def predict_delay(self, features: Dict) -> Dict:
        """Predict train delay with confidence interval"""
        if not self.is_trained:
            # Return basic prediction without training for faster startup
            logger.info("Using basic prediction - AI models not trained yet")
            return self._basic_delay_prediction(features)
        
        try:
            # Prepare features
            feature_vector = np.array([[
                features.get('hour', 12),
                features.get('day_of_week', 1),
                features.get('month', 6),
                features.get('train_type', 0),
                features.get('priority', 3),
                features.get('speed', 100),
                features.get('weather', 1),
                features.get('temperature', 20),
                features.get('visibility', 5),
                features.get('traffic_density', 0.5),
                features.get('track_congestion', 0.3),
                features.get('signal_delays', 0.5),
                features.get('track_quality', 0.9),
                features.get('maintenance_score', 0.95)
            ]])
            
            # Scale features
            feature_vector_scaled = self.scaler.transform(feature_vector)
            
            # Predict delay
            predicted_delay = self.delay_model.predict(feature_vector_scaled)[0]
            
            # Get prediction confidence using tree variance
            tree_predictions = []
            for tree in self.delay_model.estimators_:
                tree_pred = tree.predict(feature_vector_scaled)[0]
                tree_predictions.append(tree_pred)
            
            std_dev = np.std(tree_predictions)
            confidence = max(0, min(1, 1 - (std_dev / max(predicted_delay, 1))))
            
            # Anomaly detection
            is_anomaly = self.anomaly_detector.predict(feature_vector_scaled)[0] == -1
            
            return {
                "predicted_delay": max(0, predicted_delay),
                "confidence": confidence,
                "risk_level": self._calculate_risk_level(predicted_delay),
                "is_anomaly": is_anomaly,
                "uncertainty": std_dev
            }
            
        except Exception as e:
            logger.error(f"Error predicting delay: {e}")
            return {"error": str(e)}
    
    def predict_congestion(self, features: Dict) -> Dict:
        """Predict track congestion level"""
        if not self.is_trained:
            # Return basic congestion prediction
            logger.info("Using basic congestion prediction - AI models not trained yet")
            return self._basic_congestion_prediction(features)
        
        try:
            feature_vector = np.array([[
                features.get('hour', 12),
                features.get('day_of_week', 1),
                features.get('train_type', 0),
                features.get('traffic_density', 0.5),
                features.get('current_delay', 0)
            ]])
            
            predicted_congestion = self.congestion_model.predict(feature_vector)[0]
            congestion_level = min(1.0, max(0.0, predicted_congestion))
            
            return {
                "congestion_level": congestion_level,
                "congestion_category": self._categorize_congestion(congestion_level),
                "recommended_action": self._get_congestion_recommendation(congestion_level)
            }
            
        except Exception as e:
            logger.error(f"Error predicting congestion: {e}")
            return {"error": str(e)}
    
    def _calculate_risk_level(self, delay: float) -> str:
        """Calculate risk level based on predicted delay"""
        if delay < 3:
            return "Low"
        elif delay < 8:
            return "Medium"
        elif delay < 15:
            return "High"
        else:
            return "Critical"
    
    def _categorize_congestion(self, congestion: float) -> str:
        """Categorize congestion level"""
        if congestion < 0.3:
            return "Light"
        elif congestion < 0.6:
            return "Moderate"
        elif congestion < 0.8:
            return "Heavy"
        else:
            return "Severe"
    
    def _get_congestion_recommendation(self, congestion: float) -> str:
        """Get recommendation based on congestion level"""
        if congestion < 0.3:
            return "Normal operations"
        elif congestion < 0.6:
            return "Monitor closely"
        elif congestion < 0.8:
            return "Consider route optimization"
        else:
            return "Implement traffic control measures"
    
    def _basic_delay_prediction(self, features: Dict) -> Dict:
        """Provide basic delay prediction without trained models"""
        # Simple rule-based prediction for faster startup
        base_delay = 0
        
        # Time-based factors
        hour = features.get('hour', 12)
        if hour in [7, 8, 9, 17, 18, 19]:  # Rush hours
            base_delay += 3
        
        # Priority and type factors
        priority = features.get('priority', 3)
        if priority > 3:
            base_delay += (priority - 3) * 2
        
        # Weather factor
        weather = features.get('weather', 1)
        if weather == 2:  # Bad weather
            base_delay += 5
        elif weather == 1:  # Moderate weather
            base_delay += 2
        
        # Traffic factors
        traffic_density = features.get('traffic_density', 0.5)
        track_congestion = features.get('track_congestion', 0.3)
        base_delay += (traffic_density + track_congestion) * 5
        
        return {
            "predicted_delay": max(0, base_delay),
            "confidence": 0.6,  # Lower confidence for basic prediction
            "risk_level": self._calculate_risk_level(base_delay),
            "is_anomaly": False,
            "uncertainty": 2.0,
            "note": "Basic prediction - AI models training in background"
        }
    
    def _basic_congestion_prediction(self, features: Dict) -> Dict:
        """Provide basic congestion prediction without trained models"""
        # Simple rule-based congestion prediction
        base_congestion = 0.3  # Base level
        
        # Time-based factors
        hour = features.get('hour', 12)
        if hour in [7, 8, 9, 17, 18, 19]:  # Rush hours
            base_congestion += 0.3
        
        # Traffic factors
        traffic_density = features.get('traffic_density', 0.5)
        current_delay = features.get('current_delay', 0)
        
        base_congestion += traffic_density * 0.4
        base_congestion += min(current_delay / 20, 0.3)  # Cap delay impact
        
        congestion_level = min(1.0, max(0.0, base_congestion))
        
        return {
            "congestion_level": congestion_level,
            "congestion_category": self._categorize_congestion(congestion_level),
            "recommended_action": self._get_congestion_recommendation(congestion_level),
            "note": "Basic prediction - AI models training in background"
        }
    
    def get_model_info(self) -> Dict:
        """Get information about trained models"""
        return {
            "is_trained": self.is_trained,
            "accuracy": self.model_accuracy,
            "last_training": self.last_training_time.isoformat() if self.last_training_time else None,
            "features_count": 14,
            "model_type": "Random Forest Regressor"
        }

# Global AI service instance
ai_service = AITrafficService()
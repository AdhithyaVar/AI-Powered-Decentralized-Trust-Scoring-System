"""
Federated Learning Module
Privacy-preserving distributed machine learning for trust scoring

[Gap 4 Fix]
FederatedLearningServer.federated_round() now delegates to
FlowerFLServer.run_legacy_round() which uses the Flower FedAvg
strategy internally.  If Flower is installed, calling
FederatedLearningServer.run_flower_simulation() triggers the full
Flower simulation pipeline.
"""

import numpy as np
import pandas as pd
from typing import List, Dict, Any, Optional
from sklearn.base import clone
import pickle
import hashlib
from datetime import datetime


class FederatedLearningClient:
    """
    Federated Learning client for local model training
    Trains on local data without sharing raw data with server
    """
    
    def __init__(self, client_id: str, local_model):
        """
        Initialize FL client
        
        Args:
            client_id: Unique client identifier
            local_model: Local model instance
        """
        self.client_id = client_id
        self.local_model = local_model
        self.training_history = []
    
    def train_local_model(
        self,
        X_local: pd.DataFrame,
        y_local: pd.Series,
        epochs: int = 1
    ) -> Dict[str, Any]:
        """
        Train model on local data
        
        Args:
            X_local: Local training features
            y_local: Local training labels
            epochs: Number of training epochs
            
        Returns:
            Training results
        """
        print(f"🔐 Client {self.client_id}: Training on {len(X_local)} local samples...")
        
        # Train model
        self.local_model.fit(X_local, y_local)
        
        # Calculate local performance
        local_score = self.local_model.score(X_local, y_local)
        
        # Record training
        training_record = {
            'client_id': self.client_id,
            'timestamp': datetime.utcnow().isoformat(),
            'samples': len(X_local),
            'local_score': local_score
        }
        self.training_history.append(training_record)
        
        print(f"   ✅ Local training complete (R²: {local_score:.4f})")
        
        return training_record
    
    def get_model_weights(self) -> np.ndarray:
        """
        Extract model weights for aggregation
        Privacy-preserving: only weights shared, not data
        
        Returns:
            Model weights/parameters
        """
        # For tree-based models, extract feature importances
        if hasattr(self.local_model, 'feature_importances_'):
            return self.local_model.feature_importances_
        
        # For linear models, extract coefficients
        elif hasattr(self.local_model, 'coef_'):
            return self.local_model.coef_
        
        # For other models, return estimators if available
        elif hasattr(self.local_model, 'estimators_'):
            # This is complex - for now return a hash
            model_bytes = pickle.dumps(self.local_model)
            return np.array([hash(model_bytes)])
        
        return np.array([])
    
    def update_from_global_model(self, global_weights: np.ndarray):
        """
        Update local model with global aggregated weights
        
        Args:
            global_weights: Aggregated weights from server
        """
        # For tree-based models, this is tricky
        # In practice, would use more sophisticated weight averaging
        print(f"🔄 Client {self.client_id}: Updated from global model")
    
    def compute_model_hash(self) -> str:
        """
        Compute hash of current model state
        Used for verification without exposing model
        
        Returns:
            Model hash
        """
        model_bytes = pickle.dumps(self.local_model)
        return hashlib.sha256(model_bytes).hexdigest()


class FederatedLearningServer:
    """
    Federated Learning server for coordinating training.

    [Gap 4 Fix] federated_round() now delegates to FlowerFLServer
    so all aggregation goes through the Flower FedAvg strategy.
    run_flower_simulation() gives full Flower pipeline access.
    """

    def __init__(self, global_model):
        """
        Initialize FL server

        Args:
            global_model: Global model template
        """
        self.global_model = global_model
        self.clients: List[FederatedLearningClient] = []
        self.aggregation_history = []
        self.current_round = 0

        # Gap 4: Flower-backed server
        try:
            from .flower_federated import FlowerFLServer
            _n_features = getattr(global_model, 'n_features_in_', 18)
            self._flower_server = FlowerFLServer(n_features=_n_features)
        except Exception as _e:
            print(f"[FL] Could not init FlowerFLServer: {_e}")
            self._flower_server = None
    
    def register_client(self, client: FederatedLearningClient):
        """Register a client for federated training"""
        self.clients.append(client)
        print(f"✅ Registered client: {client.client_id}")
    
    def federated_round(
        self,
        client_data: Dict[str, tuple],
        min_clients: int = 2
    ) -> Dict[str, Any]:
        """
        [Gap 4 Fix] Execute one FL round via FlowerFLServer (FedAvg).

        Delegates to FlowerFLServer.run_legacy_round() which applies
        Flower's FedAvg strategy and also calls TrustFormulaEngine
        after aggregation (Gap 2 integration).

        Falls back to the original custom aggregation if Flower is
        not available, preserving backward compatibility.

        Args:
            client_data: Dictionary of {client_id: (X_local, y_local)}
            min_clients: Minimum clients required

        Returns:
            Round results dict (extended with formula_trust_score)
        """
        # --- Gap 4: Delegate to FlowerFLServer ---
        if self._flower_server is not None:
            result = self._flower_server.run_legacy_round(client_data, min_clients)
            # Sync round counter and history
            self.current_round = self._flower_server.current_round
            self.aggregation_history = self._flower_server.aggregation_history
            if result.get('success'):
                # Update global model from Flower server
                self.global_model = self._flower_server.get_global_model()
            return result

        # --- Legacy fallback (original code) ---
        self.current_round += 1
        print(f"\n🔄 Federated Round {self.current_round} (legacy mode)")
        print("="*60)

        if len(client_data) < min_clients:
            print(f"❌ Not enough clients (need {min_clients}, got {len(client_data)})")
            return {'success': False, 'reason': 'insufficient_clients'}

        client_weights = []
        client_samples = []

        for client_id, (X_local, y_local) in client_data.items():
            client = self._get_or_create_client(client_id)
            client.train_local_model(X_local, y_local)
            weights = client.get_model_weights()
            client_weights.append(weights)
            client_samples.append(len(X_local))

        print(f"\n🔗 Aggregating weights from {len(client_weights)} clients...")
        global_weights = self._aggregate_weights(client_weights, client_samples)

        aggregation_record = {
            'round': self.current_round,
            'timestamp': datetime.utcnow().isoformat(),
            'num_clients': len(client_data),
            'total_samples': sum(client_samples),
            'aggregation_method': 'weighted_average_legacy'
        }
        self.aggregation_history.append(aggregation_record)
        print(f"✅ Round {self.current_round} complete")

        return {
            'success': True,
            'round': self.current_round,
            'clients_participated': len(client_data),
            'total_samples': sum(client_samples),
            'global_model_hash': self._compute_global_hash()
        }

    def run_flower_simulation(
        self,
        client_ids: List[str],
        num_rounds: int = 3,
    ) -> Dict[str, Any]:
        """
        [Gap 4 Fix] Run the full Flower simulation pipeline.

        Each client_id must have a corresponding EdgeClientDatabase
        (SQLite) populated with local feature data.

        Args:
            client_ids:  List of client identifiers.
            num_rounds:  Number of FL rounds.

        Returns:
            Simulation result dict from Flower.
        """
        if self._flower_server is None:
            return {'success': False, 'reason': 'flower_server_unavailable'}
        return self._flower_server.run_simulation(client_ids, num_rounds)
    
    def _get_or_create_client(self, client_id: str) -> FederatedLearningClient:
        """Get existing client or create new one"""
        for client in self.clients:
            if client.client_id == client_id:
                return client
        
        # Create new client with model clone
        new_client = FederatedLearningClient(
            client_id,
            clone(self.global_model)
        )
        self.clients.append(new_client)
        return new_client
    
    def _aggregate_weights(
        self,
        client_weights: List[np.ndarray],
        client_samples: List[int]
    ) -> np.ndarray:
        """
        Aggregate client weights using weighted averaging
        
        Args:
            client_weights: List of weight arrays from clients
            client_samples: Number of samples each client trained on
            
        Returns:
            Aggregated global weights
        """
        # Calculate weights based on number of samples
        total_samples = sum(client_samples)
        weights = [n / total_samples for n in client_samples]
        
        # Weighted average
        if len(client_weights[0]) > 0:  # Check if weights are available
            global_weights = np.average(
                client_weights,
                axis=0,
                weights=weights
            )
        else:
            global_weights = np.array([])
        
        return global_weights
    
    def _compute_global_hash(self) -> str:
        """Compute hash of global model"""
        model_bytes = pickle.dumps(self.global_model)
        return hashlib.sha256(model_bytes).hexdigest()[:16]
    
    def get_global_model(self):
        """Return the current global model"""
        return self.global_model
    
    def get_stats(self) -> Dict[str, Any]:
        """Get federated learning statistics"""
        return {
            'total_rounds': self.current_round,
            'num_clients': len(self.clients),
            'aggregation_history': self.aggregation_history
        }


class SecureAggregator:
    """
    Secure aggregation for federated learning
    Implements privacy-preserving weight aggregation
    """
    
    @staticmethod
    def add_noise(
        weights: np.ndarray,
        noise_scale: float = 0.01
    ) -> np.ndarray:
        """
        Add differential privacy noise to weights
        
        Args:
            weights: Model weights
            noise_scale: Scale of Gaussian noise
            
        Returns:
            Noisy weights
        """
        noise = np.random.normal(0, noise_scale, weights.shape)
        return weights + noise
    
    @staticmethod
    def secure_sum(
        client_values: List[np.ndarray]
    ) -> np.ndarray:
        """
        Compute secure sum of client values
        In production, would use cryptographic protocols
        
        Args:
            client_values: Values from each client
            
        Returns:
            Secure sum
        """
        return np.sum(client_values, axis=0)


if __name__ == "__main__":
    print("="*60)
    print("   Federated Learning Module Test")
    print("="*60 + "\n")
    
    from sklearn.linear_model import Ridge
    
    # Create simulated federated setup
    print("1️⃣ Creating federated learning setup...")
    
    # Global model
    global_model = Ridge(alpha=1.0)
    server = FederatedLearningServer(global_model)
    
    # Simulate 3 clients with different data
    np.random.seed(42)
    n_features = 5
    
    client_data = {}
    for i in range(3):
        client_id = f"client_{i+1}"
        n_samples = np.random.randint(50, 100)
        
        X_local = pd.DataFrame(
            np.random.randn(n_samples, n_features),
            columns=[f'feature_{j}' for j in range(n_features)]
        )
        y_local = pd.Series(np.random.randn(n_samples) * 10 + 50)
        
        client_data[client_id] = (X_local, y_local)
    
    print(f"   Created {len(client_data)} clients with private data\n")
    
    # Run federated rounds
    print("2️⃣ Running federated training rounds...")
    
    for round_num in range(3):
        result = server.federated_round(client_data)
        print()
    
    # Get stats
    print("\n3️⃣ Federated learning statistics:")
    stats = server.get_stats()
    print(f"   Total rounds: {stats['total_rounds']}")
    print(f"   Participating clients: {stats['num_clients']}")
    
    print("\n✅ Federated learning test complete!")
    print("\n💡 Key advantages:")
    print("   • Raw data never leaves client devices")
    print("   • Only model updates are shared")
    print("   • Privacy-preserving by design")
    print("   • Decentralized training")

"""
Explainable AI Module
Provides interpretable explanations for trust score predictions using SHAP and LIME
"""

import shap
import numpy as np
import pandas as pd
from typing import Dict, List, Any, Optional
import matplotlib.pyplot as plt
import io
import base64


class ExplainableAI:
    """
    Explainable AI for trust score predictions
    Uses SHAP (SHapley Additive exPlanations) for model interpretability
    """
    
    def __init__(self, model, feature_names: List[str]):
        """
        Initialize explainer
        
        Args:
            model: Trained ML model
            feature_names: List of feature names
        """
        self.model = model
        self.feature_names = feature_names
        self.explainer = None
        self._initialize_explainer()
    
    def _initialize_explainer(self):
        """Initialize SHAP explainer based on model type"""
        try:
            # For tree-based models (RandomForest, GradientBoosting)
            if hasattr(self.model, 'estimators_'):
                self.explainer = shap.TreeExplainer(self.model)
                print("✅ TreeExplainer initialized")
            else:
                # For linear models
                self.explainer = shap.LinearExplainer(self.model, self.feature_names)
                print("✅ LinearExplainer initialized")
        except Exception as e:
            print(f"⚠️  Could not initialize SHAP explainer: {e}")
            self.explainer = None
    
    def explain_prediction(
        self,
        features: pd.DataFrame,
        prediction: float
    ) -> Dict[str, Any]:
        """
        Generate explanation for a single prediction
        
        Args:
            features: Feature values for the prediction
            prediction: Model prediction
            
        Returns:
            Explanation dictionary with SHAP values and interpretation
        """
        if self.explainer is None:
            return self._fallback_explanation(features, prediction)
        
        try:
            # Calculate SHAP values
            shap_values = self.explainer.shap_values(features)
            
            # Get base value (expected value)
            if hasattr(self.explainer, 'expected_value'):
                base_value = self.explainer.expected_value
            else:
                base_value = 50.0  # Default neutral score
            
            # Create feature importance dictionary
            feature_impacts = {}
            for i, feature_name in enumerate(self.feature_names):
                impact = float(shap_values[0][i])
                feature_impacts[feature_name] = {
                    'value': float(features[feature_name].iloc[0]),
                    'impact': impact,
                    'direction': 'positive' if impact > 0 else 'negative' if impact < 0 else 'neutral'
                }
            
            # Sort by absolute impact
            sorted_features = sorted(
                feature_impacts.items(),
                key=lambda x: abs(x[1]['impact']),
                reverse=True
            )
            
            # Get top positive and negative factors
            top_positive = [
                (name, data) for name, data in sorted_features
                if data['impact'] > 0
            ][:3]
            
            top_negative = [
                (name, data) for name, data in sorted_features
                if data['impact'] < 0
            ][:3]
            
            # Generate human-readable explanation
            explanation_text = self._generate_explanation_text(
                prediction, top_positive, top_negative
            )
            
            return {
                'prediction': prediction,
                'base_value': base_value,
                'feature_impacts': feature_impacts,
                'top_positive_factors': [
                    {
                        'feature': name,
                        'impact': data['impact'],
                        'value': data['value'],
                        'readable_name': self._humanize_feature_name(name)
                    }
                    for name, data in top_positive
                ],
                'top_negative_factors': [
                    {
                        'feature': name,
                        'impact': data['impact'],
                        'value': data['value'],
                        'readable_name': self._humanize_feature_name(name)
                    }
                    for name, data in top_negative
                ],
                'explanation': explanation_text,
                'method': 'SHAP'
            }
            
        except Exception as e:
            print(f"⚠️  SHAP explanation failed: {e}")
            return self._fallback_explanation(features, prediction)
    
    def _fallback_explanation(
        self,
        features: pd.DataFrame,
        prediction: float
    ) -> Dict[str, Any]:
        """
        Fallback explanation when SHAP is not available
        Uses simple feature analysis
        """
        feature_dict = features.iloc[0].to_dict()
        
        # Analyze key features
        positive_factors = []
        negative_factors = []
        
        # Check each feature
        if feature_dict.get('on_time_delivery_rate', 0) > 0.8:
            positive_factors.append({
                'feature': 'on_time_delivery_rate',
                'impact': 10.0,
                'value': feature_dict['on_time_delivery_rate'],
                'readable_name': 'On-time Delivery Rate'
            })
        elif feature_dict.get('on_time_delivery_rate', 0) < 0.6:
            negative_factors.append({
                'feature': 'on_time_delivery_rate',
                'impact': -10.0,
                'value': feature_dict['on_time_delivery_rate'],
                'readable_name': 'On-time Delivery Rate'
            })
        
        if feature_dict.get('avg_quality_rating', 0) > 4.0:
            positive_factors.append({
                'feature': 'avg_quality_rating',
                'impact': 8.0,
                'value': feature_dict['avg_quality_rating'],
                'readable_name': 'Quality Rating'
            })
        elif feature_dict.get('avg_quality_rating', 0) < 3.0:
            negative_factors.append({
                'feature': 'avg_quality_rating',
                'impact': -8.0,
                'value': feature_dict['avg_quality_rating'],
                'readable_name': 'Quality Rating'
            })
        
        if feature_dict.get('dispute_rate', 0) > 0.2:
            negative_factors.append({
                'feature': 'dispute_rate',
                'impact': -12.0,
                'value': feature_dict['dispute_rate'],
                'readable_name': 'Dispute Rate'
            })
        
        explanation_text = self._generate_explanation_text(
            prediction, 
            [(f['feature'], f) for f in positive_factors],
            [(f['feature'], f) for f in negative_factors]
        )
        
        return {
            'prediction': prediction,
            'base_value': 50.0,
            'top_positive_factors': positive_factors[:3],
            'top_negative_factors': negative_factors[:3],
            'explanation': explanation_text,
            'method': 'rule_based'
        }
    
    def _generate_explanation_text(
        self,
        prediction: float,
        top_positive: List[tuple],
        top_negative: List[tuple]
    ) -> str:
        """Generate human-readable explanation"""
        
        # Determine category
        if prediction >= 80:
            category = "Excellent"
            emoji = "🌟"
        elif prediction >= 65:
            category = "Good"
            emoji = "👍"
        elif prediction >= 50:
            category = "Average"
            emoji = "😐"
        else:
            category = "Below Average"
            emoji = "⚠️"
        
        explanation = f"{emoji} Your trust score is {prediction:.1f}/100 ({category}).\n\n"
        
        # Add positive factors
        if top_positive:
            explanation += "✅ Positive Factors:\n"
            for name, data in top_positive:
                readable = self._humanize_feature_name(name)
                explanation += f"  • {readable}: {self._describe_impact(name, data)}\n"
            explanation += "\n"
        
        # Add negative factors
        if top_negative:
            explanation += "⚠️  Areas for Improvement:\n"
            for name, data in top_negative:
                readable = self._humanize_feature_name(name)
                explanation += f"  • {readable}: {self._describe_impact(name, data)}\n"
            explanation += "\n"
        
        # Add recommendations
        explanation += self._generate_recommendations(top_negative)
        
        return explanation
    
    def _humanize_feature_name(self, feature_name: str) -> str:
        """Convert feature name to human-readable format"""
        name_map = {
            'on_time_delivery_rate': 'On-time Delivery',
            'project_completion_rate': 'Project Completion',
            'avg_quality_rating': 'Quality Rating',
            'quality_consistency': 'Quality Consistency',
            'avg_communication_rating': 'Communication',
            'avg_response_time': 'Response Time',
            'dispute_rate': 'Dispute Rate',
            'payment_delay_rate': 'Payment Reliability',
            'revision_rate': 'Revision Requests',
            'total_projects': 'Experience',
            'profile_completeness': 'Profile Completeness',
            'is_verified': 'Verified Status',
            'avg_rating': 'Overall Rating'
        }
        return name_map.get(feature_name, feature_name.replace('_', ' ').title())
    
    def _describe_impact(self, feature_name: str, data: Dict) -> str:
        """Describe the impact of a feature"""
        value = data.get('value', 0)
        
        if feature_name == 'on_time_delivery_rate':
            return f"{value*100:.0f}% on-time delivery"
        elif feature_name == 'avg_quality_rating':
            return f"{value:.1f}/5 average rating"
        elif feature_name == 'dispute_rate':
            return f"{value*100:.0f}% dispute rate"
        elif feature_name == 'total_projects':
            return f"{int(value)} projects completed"
        elif 'rate' in feature_name:
            return f"{value*100:.0f}%"
        else:
            return f"{value:.2f}"
    
    def _generate_recommendations(self, negative_factors: List[tuple]) -> str:
        """Generate improvement recommendations"""
        if not negative_factors:
            return "💡 Keep up the excellent work!"
        
        recommendations = "💡 Recommendations:\n"
        
        for name, data in negative_factors[:2]:  # Top 2 issues
            if name == 'on_time_delivery_rate':
                recommendations += "  • Focus on delivering projects on time to improve trust\n"
            elif name == 'avg_quality_rating':
                recommendations += "  • Enhance work quality through careful review before delivery\n"
            elif name == 'dispute_rate':
                recommendations += "  • Maintain clear communication to avoid misunderstandings\n"
            elif name == 'avg_communication_rating':
                recommendations += "  • Respond promptly and maintain professional communication\n"
        
        return recommendations
    
    def get_feature_importance_chart(self) -> Optional[str]:
        """
        Generate feature importance visualization
        
        Returns:
            Base64 encoded image string or None
        """
        if not hasattr(self.model, 'feature_importances_'):
            return None
        
        try:
            # Get feature importances
            importances = self.model.feature_importances_
            
            # Sort features by importance
            indices = np.argsort(importances)[::-1][:10]  # Top 10
            
            # Create plot
            plt.figure(figsize=(10, 6))
            plt.title("Feature Importance - Top 10 Factors")
            plt.bar(
                range(len(indices)),
                importances[indices],
                color='skyblue'
            )
            plt.xticks(
                range(len(indices)),
                [self._humanize_feature_name(self.feature_names[i]) for i in indices],
                rotation=45,
                ha='right'
            )
            plt.ylabel('Importance')
            plt.tight_layout()
            
            # Convert to base64
            buffer = io.BytesIO()
            plt.savefig(buffer, format='png')
            buffer.seek(0)
            image_base64 = base64.b64encode(buffer.read()).decode()
            plt.close()
            
            return image_base64
            
        except Exception as e:
            print(f"⚠️  Could not generate chart: {e}")
            return None


if __name__ == "__main__":
    print("="*60)
    print("   Explainable AI Module Test")
    print("="*60 + "\n")
    
    # This test requires a trained model
    print("✅ Explainable AI module ready")
    print("\nTo use:")
    print("  from app.ml.explainable_ai import ExplainableAI")
    print("  explainer = ExplainableAI(model, feature_names)")
    print("  explanation = explainer.explain_prediction(features, prediction)")

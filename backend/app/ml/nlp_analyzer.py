"""
NLP Sentiment Analyzer
Analyzes communication quality and sentiment
"""

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from typing import Dict, List, Any
import re


class SentimentAnalyzer:
    """
    Sentiment analysis for communication messages
    Uses VADER (Valence Aware Dictionary and sEntiment Reasoner)
    """
    
    def __init__(self):
        """Initialize VADER sentiment analyzer"""
        self.analyzer = SentimentIntensityAnalyzer()
    
    def analyze_text(self, text: str) -> Dict[str, Any]:
        """
        Analyze sentiment of a single text
        
        Args:
            text: Text to analyze
            
        Returns:
            Sentiment scores and classification
        """
        # Clean text
        text = self._clean_text(text)
        
        # Get VADER scores
        scores = self.analyzer.polarity_scores(text)
        
        # Classify sentiment
        compound = scores['compound']
        
        if compound >= 0.05:
            sentiment = 'positive'
            emoji = '😊'
        elif compound <= -0.05:
            sentiment = 'negative'
            emoji = '😞'
        else:
            sentiment = 'neutral'
            emoji = '😐'
        
        # Calculate confidence
        confidence = abs(compound)
        
        return {
            'sentiment': sentiment,
            'emoji': emoji,
            'confidence': confidence,
            'scores': {
                'positive': scores['pos'],
                'neutral': scores['neu'],
                'negative': scores['neg'],
                'compound': scores['compound']
            }
        }
    
    def analyze_conversation(
        self,
        messages: List[str]
    ) -> Dict[str, Any]:
        """
        Analyze sentiment of entire conversation
        
        Args:
            messages: List of message texts
            
        Returns:
            Aggregated sentiment analysis
        """
        if not messages:
            return {
                'overall_sentiment': 'neutral',
                'sentiment_score': 0.0,
                'positive_ratio': 0.0,
                'negative_ratio': 0.0,
                'neutral_ratio': 0.0,
                'message_count': 0
            }
        
        sentiments = []
        positive_count = 0
        negative_count = 0
        neutral_count = 0
        total_compound = 0.0
        
        for message in messages:
            result = self.analyze_text(message)
            sentiments.append(result)
            
            if result['sentiment'] == 'positive':
                positive_count += 1
            elif result['sentiment'] == 'negative':
                negative_count += 1
            else:
                neutral_count += 1
            
            total_compound += result['scores']['compound']
        
        total_messages = len(messages)
        avg_compound = total_compound / total_messages
        
        # Determine overall sentiment
        if avg_compound >= 0.05:
            overall_sentiment = 'positive'
        elif avg_compound <= -0.05:
            overall_sentiment = 'negative'
        else:
            overall_sentiment = 'neutral'
        
        return {
            'overall_sentiment': overall_sentiment,
            'sentiment_score': avg_compound,
            'positive_ratio': positive_count / total_messages,
            'negative_ratio': negative_count / total_messages,
            'neutral_ratio': neutral_count / total_messages,
            'message_count': total_messages,
            'avg_confidence': sum(s['confidence'] for s in sentiments) / total_messages
        }
    
    def calculate_communication_quality(
        self,
        messages: List[str],
        response_times: List[float] = None
    ) -> float:
        """
        Calculate communication quality score (0-100)
        
        Args:
            messages: List of messages
            response_times: Optional list of response times in hours
            
        Returns:
            Communication quality score
        """
        if not messages:
            return 50.0  # Neutral score for no data
        
        # Analyze sentiment
        sentiment_analysis = self.analyze_conversation(messages)
        
        # Sentiment component (40%)
        sentiment_score = (sentiment_analysis['sentiment_score'] + 1) / 2  # Normalize to 0-1
        sentiment_component = sentiment_score * 40
        
        # Positive ratio component (30%)
        positive_component = sentiment_analysis['positive_ratio'] * 30
        
        # Negative penalty (20%)
        negative_penalty = sentiment_analysis['negative_ratio'] * 20
        
        # Message count bonus (10%)
        # More messages = better communication (up to a point)
        message_bonus = min(sentiment_analysis['message_count'] / 50, 1.0) * 10
        
        # Response time component (if available)
        response_component = 0
        if response_times:
            avg_response = sum(response_times) / len(response_times)
            # Fast response = better score
            response_component = max(0, 10 - (avg_response / 24)) * 10  # 10 points max
        
        # Calculate total
        quality_score = (
            sentiment_component +
            positive_component -
            negative_penalty +
            message_bonus +
            response_component
        )
        
        # Clip to valid range
        quality_score = max(0, min(100, quality_score))
        
        return quality_score
    
    def _clean_text(self, text: str) -> str:
        """Clean and preprocess text"""
        # Remove URLs
        text = re.sub(r'http\S+|www.\S+', '', text)
        
        # Remove extra whitespace
        text = ' '.join(text.split())
        
        return text.strip()
    
    def extract_keywords(self, text: str, top_n: int = 5) -> List[str]:
        """
        Extract key words/phrases from text
        
        Args:
            text: Input text
            top_n: Number of keywords to extract
            
        Returns:
            List of keywords
        """
        # Simple keyword extraction (can be enhanced with TF-IDF)
        words = text.lower().split()
        
        # Remove common stop words
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for'}
        keywords = [w for w in words if w not in stop_words and len(w) > 3]
        
        # Get unique keywords
        unique_keywords = list(dict.fromkeys(keywords))
        
        return unique_keywords[:top_n]


if __name__ == "__main__":
    print("="*60)
    print("   NLP Sentiment Analyzer Test")
    print("="*60 + "\n")
    
    analyzer = SentimentAnalyzer()
    
    # Test messages
    test_messages = [
        "Great work! Very happy with the results.",
        "Thank you! I appreciate the feedback.",
        "The project is coming along nicely.",
        "I have some concerns about the deadline.",
        "Let me know if you need any help!",
        "Perfect! Exactly what I wanted."
    ]
    
    print("Testing individual messages:")
    print("-" * 60)
    for msg in test_messages:
        result = analyzer.analyze_text(msg)
        print(f"{result['emoji']} {msg}")
        print(f"   Sentiment: {result['sentiment']}, Confidence: {result['confidence']:.2f}\n")
    
    print("\nTesting conversation analysis:")
    print("-" * 60)
    conversation_result = analyzer.analyze_conversation(test_messages)
    print(f"Overall Sentiment: {conversation_result['overall_sentiment']}")
    print(f"Sentiment Score: {conversation_result['sentiment_score']:.3f}")
    print(f"Positive: {conversation_result['positive_ratio']:.1%}")
    print(f"Negative: {conversation_result['negative_ratio']:.1%}")
    print(f"Neutral: {conversation_result['neutral_ratio']:.1%}")
    
    print("\nTesting communication quality:")
    print("-" * 60)
    quality = analyzer.calculate_communication_quality(test_messages)
    print(f"Communication Quality Score: {quality:.1f}/100")
    
    print("\n✅ NLP Sentiment Analyzer test complete!")


# Alias for backwards compatibility
NLPAnalyzer = SentimentAnalyzer

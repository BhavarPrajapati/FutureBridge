# classifier_trainer.py

import pandas as pd
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
import os

def train_classifier(csv_file='transactions_1year.csv'):
    """
    Train transaction classifier and vectorizer
    """
    try:
        # Load data
        df = pd.read_csv(csv_file)
        
        # Check if required columns exist
        if 'description' not in df.columns or 'category' not in df.columns:
            print("Warning: 'description' or 'category' columns not found. Creating mock classifier.")
            return create_mock_classifier()
        
        # Prepare data
        df = df.dropna(subset=['description', 'category'])
        
        # Create features from description
        descriptions = df['description'].astype(str)
        categories = df['category'].astype(str)
        
        # Vectorize descriptions
        vectorizer = TfidfVectorizer(max_features=1000, stop_words='english')
        X = vectorizer.fit_transform(descriptions)
        y = categories
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        # Train classifier
        classifier = RandomForestClassifier(n_estimators=100, random_state=42)
        classifier.fit(X_train, y_train)
        
        # Evaluate
        y_pred = classifier.predict(X_test)
        print("Classification Report:")
        print(classification_report(y_test, y_pred))
        
        # Save models
        joblib.dump(classifier, 'transaction_classifier.pkl')
        joblib.dump(vectorizer, 'vectorizer.pkl')
        
        print("✅ Classifier and vectorizer saved successfully!")
        return True
        
    except Exception as e:
        print(f"Error training classifier: {e}")
        print("Creating mock classifier...")
        return create_mock_classifier()

def create_mock_classifier():
    """
    Create mock classifier and vectorizer for demo purposes
    """
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.ensemble import RandomForestClassifier
        import numpy as np
        
        # Mock data
        mock_descriptions = [
            "Food delivery", "Restaurant bill", "Grocery shopping",
            "Uber ride", "Petrol", "Bus ticket", "Metro card",
            "Rent payment", "Electricity bill", "Water bill",
            "Movie ticket", "Shopping mall", "Online purchase",
            "Salary credit", "Freelance payment", "Business income"
        ]
        
        mock_categories = [
            "Food", "Food", "Food",
            "Transport", "Transport", "Transport", "Transport",
            "Housing", "Housing", "Housing",
            "Entertainment", "IMPULSE", "IMPULSE",
            "Work", "Work", "Work"
        ]
        
        # Train mock classifier
        vectorizer = TfidfVectorizer(max_features=100)
        X = vectorizer.fit_transform(mock_descriptions)
        
        classifier = RandomForestClassifier(n_estimators=10, random_state=42)
        classifier.fit(X, mock_categories)
        
        # Save models
        joblib.dump(classifier, 'transaction_classifier.pkl')
        joblib.dump(vectorizer, 'vectorizer.pkl')
        
        print("✅ Mock classifier and vectorizer created successfully!")
        return True
        
    except Exception as e:
        print(f"Error creating mock classifier: {e}")
        return False

if __name__ == "__main__":
    train_classifier()

"""
Usage tracking and learning system.

Logs user interactions and learns from behavior to improve recommendations.
"""
import sqlite3
import json
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path
import numpy as np


class UsageTracker:
    """
    Tracks user interactions with the app to learn preferences.

    Stores data in a local SQLite database.

    Events tracked:
    - Track previews
    - Track selections
    - Search queries
    - Accepted/rejected suggestions
    - Manual file moves
    - Folder grouping decisions
    """

    def __init__(self, db_path: str = None):
        if db_path is None:
            # Default to data/ folder in app directory
            db_path = str(Path(__file__).parent.parent / 'data' / 'usage.db')

        self.db_path = db_path

        # Ensure data directory exists
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)

        # Initialize database
        self._init_database()

    def _init_database(self):
        """Create database tables if they don't exist."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Track interactions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS track_interactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                track_id TEXT NOT NULL,
                interaction_type TEXT NOT NULL,
                metadata TEXT
            )
        ''')

        # Suggestions feedback table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS suggestion_feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                suggestion_type TEXT NOT NULL,
                accepted INTEGER NOT NULL,
                track_ids TEXT NOT NULL,
                folder_name TEXT,
                metadata TEXT
            )
        ''')

        # Search queries table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS search_queries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                query TEXT NOT NULL,
                result_count INTEGER,
                selected_track_id TEXT
            )
        ''')

        # Feature weights table (stores learned weights)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS feature_weights (
                feature_name TEXT PRIMARY KEY,
                weight REAL NOT NULL,
                last_updated TEXT NOT NULL
            )
        ''')

        # File operations table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS file_operations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                track_id TEXT NOT NULL,
                old_path TEXT NOT NULL,
                new_path TEXT NOT NULL,
                operation_type TEXT NOT NULL
            )
        ''')

        conn.commit()
        conn.close()

    def log_track_interaction(self, track_id: str, interaction_type: str,
                             metadata: Optional[Dict] = None):
        """
        Log a track interaction event.

        Args:
            track_id: Track ID
            interaction_type: Type of interaction (preview, select, etc.)
            metadata: Optional additional data
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO track_interactions (timestamp, track_id, interaction_type, metadata)
            VALUES (?, ?, ?, ?)
        ''', (
            datetime.now().isoformat(),
            track_id,
            interaction_type,
            json.dumps(metadata) if metadata else None
        ))

        conn.commit()
        conn.close()

    def log_suggestion_feedback(self, suggestion_type: str, accepted: bool,
                               track_ids: List[str], folder_name: str = None,
                               metadata: Optional[Dict] = None):
        """
        Log feedback on a suggestion.

        Args:
            suggestion_type: Type of suggestion (similarity, folder, etc.)
            accepted: Whether user accepted the suggestion
            track_ids: Tracks involved in the suggestion
            folder_name: Suggested folder name (if applicable)
            metadata: Optional additional data
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO suggestion_feedback
            (timestamp, suggestion_type, accepted, track_ids, folder_name, metadata)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            datetime.now().isoformat(),
            suggestion_type,
            1 if accepted else 0,
            json.dumps(track_ids),
            folder_name,
            json.dumps(metadata) if metadata else None
        ))

        conn.commit()
        conn.close()

    def log_search(self, query: str, result_count: int,
                  selected_track_id: Optional[str] = None):
        """
        Log a search query.

        Args:
            query: Search query string
            result_count: Number of results returned
            selected_track_id: Track selected from results (if any)
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO search_queries (timestamp, query, result_count, selected_track_id)
            VALUES (?, ?, ?, ?)
        ''', (
            datetime.now().isoformat(),
            query,
            result_count,
            selected_track_id
        ))

        conn.commit()
        conn.close()

    def log_file_operation(self, track_id: str, old_path: str, new_path: str,
                          operation_type: str = 'move'):
        """
        Log a file operation.

        Args:
            track_id: Track ID
            old_path: Original file path
            new_path: New file path
            operation_type: Type of operation (move, rename, copy)
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO file_operations
            (timestamp, track_id, old_path, new_path, operation_type)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            datetime.now().isoformat(),
            track_id,
            old_path,
            new_path,
            operation_type
        ))

        conn.commit()
        conn.close()

    def get_track_interaction_count(self, track_id: str,
                                    interaction_type: Optional[str] = None) -> int:
        """
        Get number of interactions for a track.

        Args:
            track_id: Track ID
            interaction_type: Filter by interaction type (optional)

        Returns:
            Interaction count
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        if interaction_type:
            cursor.execute('''
                SELECT COUNT(*) FROM track_interactions
                WHERE track_id = ? AND interaction_type = ?
            ''', (track_id, interaction_type))
        else:
            cursor.execute('''
                SELECT COUNT(*) FROM track_interactions
                WHERE track_id = ?
            ''', (track_id,))

        count = cursor.fetchone()[0]
        conn.close()

        return count

    def get_popular_tracks(self, limit: int = 10) -> List[str]:
        """
        Get most interacted-with tracks.

        Args:
            limit: Number of tracks to return

        Returns:
            List of track IDs
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            SELECT track_id, COUNT(*) as interaction_count
            FROM track_interactions
            GROUP BY track_id
            ORDER BY interaction_count DESC
            LIMIT ?
        ''', (limit,))

        results = cursor.fetchall()
        conn.close()

        return [row[0] for row in results]

    def get_suggestion_acceptance_rate(self, suggestion_type: Optional[str] = None) -> float:
        """
        Get acceptance rate for suggestions.

        Args:
            suggestion_type: Filter by suggestion type (optional)

        Returns:
            Acceptance rate (0-1)
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        if suggestion_type:
            cursor.execute('''
                SELECT AVG(accepted) FROM suggestion_feedback
                WHERE suggestion_type = ?
            ''', (suggestion_type,))
        else:
            cursor.execute('SELECT AVG(accepted) FROM suggestion_feedback')

        result = cursor.fetchone()[0]
        conn.close()

        return result if result is not None else 0.0

    def get_common_search_terms(self, limit: int = 10) -> List[Tuple[str, int]]:
        """
        Get most common search terms.

        Args:
            limit: Number of terms to return

        Returns:
            List of (query, count) tuples
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            SELECT query, COUNT(*) as count
            FROM search_queries
            GROUP BY query
            ORDER BY count DESC
            LIMIT ?
        ''', (limit,))

        results = cursor.fetchall()
        conn.close()

        return results

    def save_feature_weights(self, weights: Dict[str, float]):
        """
        Save learned feature weights.

        Args:
            weights: Dict mapping feature names to weights
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        timestamp = datetime.now().isoformat()

        for feature_name, weight in weights.items():
            cursor.execute('''
                INSERT OR REPLACE INTO feature_weights (feature_name, weight, last_updated)
                VALUES (?, ?, ?)
            ''', (feature_name, weight, timestamp))

        conn.commit()
        conn.close()

    def load_feature_weights(self) -> Dict[str, float]:
        """
        Load saved feature weights.

        Returns:
            Dict mapping feature names to weights
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('SELECT feature_name, weight FROM feature_weights')
        results = cursor.fetchall()

        conn.close()

        return dict(results)

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get usage statistics.

        Returns:
            Dict with various statistics
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        stats = {}

        # Total interactions
        cursor.execute('SELECT COUNT(*) FROM track_interactions')
        stats['total_interactions'] = cursor.fetchone()[0]

        # Total suggestions
        cursor.execute('SELECT COUNT(*) FROM suggestion_feedback')
        stats['total_suggestions'] = cursor.fetchone()[0]

        # Acceptance rate
        stats['suggestion_acceptance_rate'] = self.get_suggestion_acceptance_rate()

        # Total searches
        cursor.execute('SELECT COUNT(*) FROM search_queries')
        stats['total_searches'] = cursor.fetchone()[0]

        # Total file operations
        cursor.execute('SELECT COUNT(*) FROM file_operations')
        stats['total_file_operations'] = cursor.fetchone()[0]

        # Most recent activity
        cursor.execute('''
            SELECT timestamp FROM track_interactions
            ORDER BY timestamp DESC LIMIT 1
        ''')
        result = cursor.fetchone()
        stats['last_activity'] = result[0] if result else None

        conn.close()

        return stats

    def clear_all_data(self):
        """Clear all tracked data (use with caution!)."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('DELETE FROM track_interactions')
        cursor.execute('DELETE FROM suggestion_feedback')
        cursor.execute('DELETE FROM search_queries')
        cursor.execute('DELETE FROM file_operations')
        # Note: We don't clear feature_weights as they represent learned knowledge

        conn.commit()
        conn.close()


class PreferenceLearner:
    """
    Learns user preferences from tracked usage data.

    Analyzes patterns in user behavior to adjust feature weights
    and improve recommendations.
    """

    def __init__(self, usage_tracker: UsageTracker):
        self.tracker = usage_tracker

    def analyze_preferences(self) -> Dict[str, Any]:
        """
        Analyze user preferences from usage data.

        Returns:
            Dict with preference insights
        """
        preferences = {}

        # Analyze suggestion acceptance patterns
        acceptance_rate = self.tracker.get_suggestion_acceptance_rate()
        preferences['overall_acceptance'] = acceptance_rate

        # Analyze search behavior
        common_searches = self.tracker.get_common_search_terms(limit=20)
        preferences['common_search_terms'] = common_searches

        # Extract themes from search terms
        themes = self._extract_search_themes(common_searches)
        preferences['search_themes'] = themes

        # Popular tracks
        popular = self.tracker.get_popular_tracks(limit=20)
        preferences['frequently_accessed_tracks'] = popular

        return preferences

    def suggest_feature_weight_adjustments(self) -> Dict[str, float]:
        """
        Suggest adjustments to feature weights based on usage patterns.

        Returns:
            Dict mapping feature categories to suggested importance multipliers
        """
        adjustments = {
            'bpm': 1.0,
            'genre': 1.0,
            'key': 1.0,
            'text': 1.0,
            'playlist': 1.0
        }

        # Analyze search themes
        preferences = self.analyze_preferences()
        themes = preferences.get('search_themes', {})

        # If user frequently searches by BPM, boost BPM weight
        if themes.get('bpm_mentions', 0) > 5:
            adjustments['bpm'] = 1.3

        # If user frequently searches by genre, boost genre weight
        if themes.get('genre_mentions', 0) > 5:
            adjustments['genre'] = 1.3

        # If user frequently searches by key, boost key weight
        if themes.get('key_mentions', 0) > 3:
            adjustments['key'] = 1.2

        # If acceptance rate is low, reduce all weights slightly (be less aggressive)
        acceptance = preferences.get('overall_acceptance', 0.5)
        if acceptance < 0.3:
            # User is rejecting suggestions - be more conservative
            for key in adjustments:
                adjustments[key] *= 0.9

        return adjustments

    def _extract_search_themes(self, search_terms: List[Tuple[str, int]]) -> Dict[str, int]:
        """
        Extract themes from search terms.

        Args:
            search_terms: List of (query, count) tuples

        Returns:
            Dict with theme counts
        """
        themes = {
            'bpm_mentions': 0,
            'genre_mentions': 0,
            'key_mentions': 0,
            'artist_mentions': 0,
        }

        genre_keywords = ['house', 'techno', 'dnb', 'dubstep', 'trance', 'ambient']
        key_keywords = ['key', 'camelot', 'harmonic']
        bpm_keywords = ['bpm', '120', '130', '140', '170']

        for query, count in search_terms:
            query_lower = query.lower()

            # Check for BPM mentions
            if any(kw in query_lower for kw in bpm_keywords):
                themes['bpm_mentions'] += count

            # Check for genre mentions
            if any(kw in query_lower for kw in genre_keywords):
                themes['genre_mentions'] += count

            # Check for key mentions
            if any(kw in query_lower for kw in key_keywords):
                themes['key_mentions'] += count

        return themes

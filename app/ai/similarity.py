"""
Track similarity computation and nearest neighbor search.

Uses cosine similarity on feature vectors to find similar tracks.
"""
import numpy as np
from typing import List, Dict, Tuple, Optional
from sklearn.metrics.pairwise import cosine_similarity
from dataclasses import dataclass

from ..core.models import Library, Track
from .feature_extraction import FeatureExtractor


@dataclass
class SimilarTrack:
    """Represents a similar track with its similarity score."""
    track_id: str
    track: Track
    similarity: float

    def __repr__(self):
        return f"<{self.track.artist} - {self.track.title} (sim={self.similarity:.3f})>"


class SimilarityEngine:
    """
    Computes track similarities using cosine similarity.

    Features can be weighted to adjust importance of different aspects
    (BPM, genre, key, etc.).
    """

    def __init__(self, library: Library, feature_extractor: FeatureExtractor):
        self.library = library
        self.feature_extractor = feature_extractor

        # Feature weight vector (learned from user feedback)
        # Default: all features weighted equally
        self.feature_weights: Optional[np.ndarray] = None

        # Precomputed feature matrix for efficiency
        self.feature_matrix: Optional[np.ndarray] = None
        self.track_ids_ordered: List[str] = []

    def build_feature_matrix(self):
        """
        Precompute feature matrix for all tracks.

        This enables fast similarity computation for the entire library.
        """
        self.track_ids_ordered = list(self.library.tracks.keys())
        features_list = []

        for track_id in self.track_ids_ordered:
            track = self.library.get_track(track_id)
            features = self.feature_extractor.extract_features(track)
            features_list.append(features)

        self.feature_matrix = np.array(features_list)

        # Initialize feature weights (uniform)
        if self.feature_weights is None:
            self.feature_weights = np.ones(self.feature_matrix.shape[1])

    def find_similar(self, track_id: str, top_k: int = 10,
                    exclude_same_artist: bool = False) -> List[SimilarTrack]:
        """
        Find the most similar tracks to a given track.

        Args:
            track_id: Track ID to find similar tracks for
            top_k: Number of similar tracks to return
            exclude_same_artist: If True, exclude tracks by the same artist

        Returns:
            List of SimilarTrack objects, sorted by similarity (descending)
        """
        if self.feature_matrix is None:
            raise RuntimeError("Must call build_feature_matrix() first")

        # Get query track features
        track = self.library.get_track(track_id)
        if not track:
            raise ValueError(f"Track {track_id} not found")

        query_features = self.feature_extractor.extract_features(track)

        # Apply feature weights
        weighted_query = query_features * self.feature_weights
        weighted_matrix = self.feature_matrix * self.feature_weights

        # Reshape for sklearn
        weighted_query = weighted_query.reshape(1, -1)

        # Compute cosine similarity
        similarities = cosine_similarity(weighted_query, weighted_matrix)[0]

        # Get track index in ordered list
        try:
            query_idx = self.track_ids_ordered.index(track_id)
            # Exclude the query track itself
            similarities[query_idx] = -1.0
        except ValueError:
            pass

        # Sort by similarity (descending)
        sorted_indices = np.argsort(similarities)[::-1]

        # Build result list
        results = []
        for idx in sorted_indices:
            if len(results) >= top_k:
                break

            sim_track_id = self.track_ids_ordered[idx]
            sim_track = self.library.get_track(sim_track_id)
            sim_score = similarities[idx]

            # Skip if similarity is negative (excluded) or very low
            if sim_score < 0.01:
                continue

            # Skip same artist if requested
            if exclude_same_artist and sim_track.artist == track.artist:
                continue

            results.append(SimilarTrack(
                track_id=sim_track_id,
                track=sim_track,
                similarity=sim_score
            ))

        return results

    def find_similar_to_group(self, track_ids: List[str],
                             top_k: int = 10) -> List[SimilarTrack]:
        """
        Find tracks similar to a group of tracks.

        Uses average of group features as the query.

        Args:
            track_ids: List of track IDs representing the group
            top_k: Number of similar tracks to return

        Returns:
            List of SimilarTrack objects
        """
        if not track_ids:
            return []

        if self.feature_matrix is None:
            raise RuntimeError("Must call build_feature_matrix() first")

        # Compute average features
        group_features = []
        for track_id in track_ids:
            track = self.library.get_track(track_id)
            if track:
                features = self.feature_extractor.extract_features(track)
                group_features.append(features)

        if not group_features:
            return []

        avg_features = np.mean(group_features, axis=0)

        # Apply weights
        weighted_query = avg_features * self.feature_weights
        weighted_matrix = self.feature_matrix * self.feature_weights

        # Reshape
        weighted_query = weighted_query.reshape(1, -1)

        # Compute similarity
        similarities = cosine_similarity(weighted_query, weighted_matrix)[0]

        # Exclude tracks already in the group
        for track_id in track_ids:
            try:
                idx = self.track_ids_ordered.index(track_id)
                similarities[idx] = -1.0
            except ValueError:
                pass

        # Sort and build results
        sorted_indices = np.argsort(similarities)[::-1]

        results = []
        for idx in sorted_indices[:top_k]:
            sim_track_id = self.track_ids_ordered[idx]
            sim_track = self.library.get_track(sim_track_id)
            sim_score = similarities[idx]

            if sim_score < 0.01:
                break

            results.append(SimilarTrack(
                track_id=sim_track_id,
                track=sim_track,
                similarity=sim_score
            ))

        return results

    def compute_similarity(self, track_id_1: str, track_id_2: str) -> float:
        """
        Compute similarity between two specific tracks.

        Args:
            track_id_1: First track ID
            track_id_2: Second track ID

        Returns:
            Similarity score (0-1)
        """
        track1 = self.library.get_track(track_id_1)
        track2 = self.library.get_track(track_id_2)

        if not track1 or not track2:
            return 0.0

        features1 = self.feature_extractor.extract_features(track1)
        features2 = self.feature_extractor.extract_features(track2)

        # Apply weights
        weighted1 = features1 * self.feature_weights
        weighted2 = features2 * self.feature_weights

        # Compute cosine similarity
        sim = cosine_similarity(weighted1.reshape(1, -1),
                               weighted2.reshape(1, -1))[0][0]

        return float(sim)

    def update_weights(self, feature_importance: Dict[str, float]):
        """
        Update feature weights based on learned importance.

        This allows the similarity engine to adapt to user preferences.

        Args:
            feature_importance: Dict mapping feature names to importance scores
        """
        if self.feature_weights is None:
            return

        feature_names = self.feature_extractor.get_feature_names()

        for i, name in enumerate(feature_names):
            # Check for partial matches (e.g. "bpm" matches "bpm")
            for key, importance in feature_importance.items():
                if key.lower() in name.lower():
                    self.feature_weights[i] *= importance

        # Normalize weights
        self.feature_weights /= np.mean(self.feature_weights)

    def get_current_weights(self) -> Dict[str, float]:
        """
        Get current feature weights.

        Returns:
            Dict mapping feature names to weights
        """
        if self.feature_weights is None:
            return {}

        feature_names = self.feature_extractor.get_feature_names()
        return dict(zip(feature_names, self.feature_weights))


class FeatureWeightLearner:
    """
    Learns feature weights from user feedback.

    Simple online learning approach that adjusts weights based on
    accepted/rejected suggestions.
    """

    def __init__(self, initial_weights: Optional[np.ndarray] = None):
        self.weights = initial_weights
        self.learning_rate = 0.1

        # Track adjustment history
        self.adjustment_history: List[Dict] = []

    def update_from_feedback(self, features1: np.ndarray, features2: np.ndarray,
                            accepted: bool):
        """
        Update weights based on feedback about a similarity judgment.

        If accepted: increase weights for features that are similar
        If rejected: decrease weights for features that are similar

        Args:
            features1: Feature vector of first track
            features2: Feature vector of second track
            accepted: Whether user accepted this as a good match
        """
        if self.weights is None:
            self.weights = np.ones_like(features1)

        # Compute feature-wise similarity
        feature_similarity = 1 - np.abs(features1 - features2)

        # Normalize to 0-1
        feature_similarity = np.clip(feature_similarity, 0, 1)

        # Update: if accepted, boost weights for similar features
        # if rejected, reduce weights for similar features
        adjustment = self.learning_rate * feature_similarity

        if accepted:
            self.weights += adjustment
        else:
            self.weights -= adjustment

        # Keep weights positive
        self.weights = np.maximum(self.weights, 0.1)

        # Normalize
        self.weights /= np.mean(self.weights)

        # Log adjustment
        self.adjustment_history.append({
            'accepted': accepted,
            'adjustment_magnitude': np.mean(np.abs(adjustment))
        })

    def get_weights(self) -> np.ndarray:
        """Get current learned weights."""
        return self.weights.copy() if self.weights is not None else np.array([])

    def reset(self):
        """Reset weights to uniform."""
        if self.weights is not None:
            self.weights = np.ones_like(self.weights)
        self.adjustment_history.clear()

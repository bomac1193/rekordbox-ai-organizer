"""
AI-powered recommendations for folder organization.

Uses clustering to suggest folder groupings and generates
intelligent folder names based on cluster characteristics.
"""
import numpy as np
from typing import List, Dict, Tuple, Optional
from sklearn.cluster import MiniBatchKMeans
from collections import Counter
from dataclasses import dataclass

from ..core.models import Library, Track
from .feature_extraction import FeatureExtractor


@dataclass
class FolderSuggestion:
    """Represents a suggested folder grouping."""
    folder_name: str
    track_ids: List[str]
    characteristics: Dict[str, any]
    confidence: float  # 0-1 score for how cohesive this grouping is

    def __repr__(self):
        return f"<Folder: {self.folder_name} ({len(self.track_ids)} tracks, conf={self.confidence:.2f})>"


class RecommendationEngine:
    """
    Generates AI-powered organizational recommendations.

    Uses clustering on track features to suggest folder groupings,
    then generates intelligent folder names based on cluster characteristics.
    """

    def __init__(self, library: Library, feature_extractor: FeatureExtractor):
        self.library = library
        self.feature_extractor = feature_extractor

        self.clusterer: Optional[MiniBatchKMeans] = None
        self.cluster_labels: Optional[np.ndarray] = None

    def suggest_folder_structure(self, n_folders: int = 20,
                                min_tracks_per_folder: int = 3) -> List[FolderSuggestion]:
        """
        Suggest a complete folder organization structure.

        Args:
            n_folders: Target number of folders to create
            min_tracks_per_folder: Minimum tracks required for a folder

        Returns:
            List of FolderSuggestion objects
        """
        # Get feature matrix
        track_ids = list(self.library.tracks.keys())
        features = []

        for track_id in track_ids:
            track = self.library.get_track(track_id)
            feat = self.feature_extractor.extract_features(track)
            features.append(feat)

        feature_matrix = np.array(features)

        # Cluster tracks
        self.clusterer = MiniBatchKMeans(
            n_clusters=n_folders,
            random_state=42,
            batch_size=100,
            max_iter=100
        )
        self.cluster_labels = self.clusterer.fit_predict(feature_matrix)

        # Build folder suggestions from clusters
        suggestions = []

        for cluster_id in range(n_folders):
            # Get tracks in this cluster
            cluster_track_ids = [track_ids[i] for i in range(len(track_ids))
                                if self.cluster_labels[i] == cluster_id]

            # Skip small clusters
            if len(cluster_track_ids) < min_tracks_per_folder:
                continue

            # Analyze cluster characteristics
            characteristics = self._analyze_cluster(cluster_track_ids)

            # Generate folder name
            folder_name = self._generate_folder_name(characteristics)

            # Compute cluster cohesion (confidence score)
            confidence = self._compute_cluster_cohesion(cluster_track_ids, feature_matrix)

            suggestion = FolderSuggestion(
                folder_name=folder_name,
                track_ids=cluster_track_ids,
                characteristics=characteristics,
                confidence=confidence
            )

            suggestions.append(suggestion)

        # Sort by confidence (best suggestions first)
        suggestions.sort(key=lambda x: x.confidence, reverse=True)

        return suggestions

    def suggest_additions_to_folder(self, existing_track_ids: List[str],
                                   top_k: int = 10) -> List[Tuple[str, float]]:
        """
        Suggest additional tracks to add to an existing folder.

        Args:
            existing_track_ids: Tracks already in the folder
            top_k: Number of suggestions

        Returns:
            List of (track_id, confidence) tuples
        """
        # Compute average features of existing tracks
        existing_features = []
        for track_id in existing_track_ids:
            track = self.library.get_track(track_id)
            feat = self.feature_extractor.extract_features(track)
            existing_features.append(feat)

        centroid = np.mean(existing_features, axis=0)

        # Find closest tracks not in the folder
        suggestions = []

        for track_id, track in self.library.tracks.items():
            if track_id in existing_track_ids:
                continue

            feat = self.feature_extractor.extract_features(track)

            # Compute distance to centroid
            distance = np.linalg.norm(feat - centroid)

            # Convert to confidence (0-1, lower distance = higher confidence)
            confidence = 1.0 / (1.0 + distance)

            suggestions.append((track_id, confidence))

        # Sort by confidence
        suggestions.sort(key=lambda x: x[1], reverse=True)

        return suggestions[:top_k]

    def _analyze_cluster(self, track_ids: List[str]) -> Dict[str, any]:
        """
        Analyze characteristics of a cluster.

        Returns:
            Dict with cluster statistics (genre, BPM, key, etc.)
        """
        tracks = [self.library.get_track(tid) for tid in track_ids]

        # Collect metadata
        genres = [t.genre for t in tracks if t.genre]
        bpms = [t.bpm for t in tracks if t.bpm]
        keys = [t.key for t in tracks if t.key]
        artists = [t.artist for t in tracks if t.artist]

        # Compute statistics
        characteristics = {}

        # Most common genre
        if genres:
            genre_counts = Counter(genres)
            characteristics['dominant_genre'] = genre_counts.most_common(1)[0][0]
            characteristics['genre_diversity'] = len(genre_counts)

        # BPM range and median
        if bpms:
            characteristics['median_bpm'] = int(np.median(bpms))
            characteristics['bpm_min'] = int(min(bpms))
            characteristics['bpm_max'] = int(max(bpms))
            characteristics['bpm_std'] = float(np.std(bpms))

        # Most common key
        if keys:
            key_counts = Counter(keys)
            characteristics['dominant_key'] = key_counts.most_common(1)[0][0]

        # Top artists
        if artists:
            artist_counts = Counter(artists)
            top_artists = artist_counts.most_common(3)
            characteristics['top_artists'] = [a[0] for a in top_artists]

        # Energy level (based on BPM)
        if bpms:
            avg_bpm = np.mean(bpms)
            if avg_bpm < 100:
                characteristics['energy'] = 'low'
            elif avg_bpm < 130:
                characteristics['energy'] = 'medium'
            else:
                characteristics['energy'] = 'high'

        # Total tracks
        characteristics['track_count'] = len(track_ids)

        return characteristics

    def _generate_folder_name(self, characteristics: Dict) -> str:
        """
        Generate an intelligent folder name from cluster characteristics.

        Examples:
        - "DNB_170_HighEnergy"
        - "House_125_DeepVibes"
        - "Techno_135_Dark"

        Args:
            characteristics: Cluster characteristics dict

        Returns:
            Generated folder name
        """
        parts = []

        # Add genre
        genre = characteristics.get('dominant_genre', 'Mixed')
        genre_clean = self._clean_folder_token(genre)
        parts.append(genre_clean)

        # Add BPM
        median_bpm = characteristics.get('median_bpm')
        if median_bpm:
            parts.append(str(median_bpm))

        # Add energy/vibe descriptor
        energy = characteristics.get('energy')
        if energy:
            energy_map = {
                'low': 'Chill',
                'medium': 'Groovy',
                'high': 'Energy'
            }
            parts.append(energy_map.get(energy, ''))

        # If very homogeneous, add dominant artist
        if len(characteristics.get('top_artists', [])) == 1:
            top_artist = characteristics['top_artists'][0]
            artist_clean = self._clean_folder_token(top_artist)
            # Only add if short
            if len(artist_clean) < 15:
                parts.append(artist_clean)

        # Join with underscores
        folder_name = '_'.join(p for p in parts if p)

        # Fallback
        if not folder_name:
            folder_name = f"Cluster_{characteristics.get('track_count', 0)}"

        return folder_name

    def _clean_folder_token(self, token: str) -> str:
        """
        Clean a token for use in folder names.

        Removes special characters, limits length, capitalizes.
        """
        # Remove special characters
        import re
        token = re.sub(r'[^\w\s-]', '', token)

        # Remove extra whitespace
        token = ' '.join(token.split())

        # Limit length
        if len(token) > 20:
            token = token[:20]

        # Capitalize words
        token = ''.join(word.capitalize() for word in token.split())

        return token

    def _compute_cluster_cohesion(self, track_ids: List[str],
                                  feature_matrix: np.ndarray) -> float:
        """
        Compute how cohesive a cluster is.

        Uses within-cluster variance as a measure of cohesion.
        Lower variance = higher cohesion = higher confidence.

        Args:
            track_ids: Tracks in cluster
            feature_matrix: Full feature matrix

        Returns:
            Confidence score (0-1)
        """
        if len(track_ids) < 2:
            return 0.5

        # Get indices of tracks in this cluster
        all_track_ids = list(self.library.tracks.keys())
        indices = [all_track_ids.index(tid) for tid in track_ids
                  if tid in all_track_ids]

        if not indices:
            return 0.5

        # Get features for this cluster
        cluster_features = feature_matrix[indices]

        # Compute variance
        variance = np.var(cluster_features)

        # Convert to confidence (lower variance = higher confidence)
        # Use sigmoid-like transform
        confidence = 1.0 / (1.0 + variance)

        return float(confidence)

    def suggest_smart_naming(self, track: Track) -> str:
        """
        Suggest a smart filename/folder placement for a track.

        Args:
            track: Track to suggest naming for

        Returns:
            Suggested path component (e.g. "DNB/170BPM/ArtistName")
        """
        parts = []

        # Genre
        if track.genre:
            parts.append(self._clean_folder_token(track.genre))

        # BPM range
        if track.bpm:
            bpm_rounded = int(track.bpm)
            # Round to nearest 5
            bpm_rounded = round(bpm_rounded / 5) * 5
            parts.append(f"{bpm_rounded}BPM")

        # Artist (if not too long)
        if track.artist and len(track.artist) < 20:
            parts.append(self._clean_folder_token(track.artist))

        if not parts:
            parts.append("Uncategorized")

        return '/'.join(parts)


class TemplateSuggester:
    """
    Suggests organizational templates based on existing library structure.
    """

    def __init__(self, library: Library):
        self.library = library

    def analyze_existing_structure(self) -> Dict[str, any]:
        """
        Analyze the current folder organization patterns.

        Returns:
            Dict with patterns found in existing structure
        """
        from pathlib import Path
        from collections import Counter

        folder_patterns = []
        folder_depths = []

        for track in self.library.tracks.values():
            if not track.file_path:
                continue

            path = Path(track.file_path)
            parts = path.parts[:-1]  # Exclude filename

            # Track folder depth
            folder_depths.append(len(parts))

            # Extract pattern tokens
            for part in parts:
                # Check for common patterns
                if any(char.isdigit() for char in part):
                    # Might be BPM-based
                    import re
                    bpm_match = re.search(r'(\d{2,3})', part)
                    if bpm_match:
                        folder_patterns.append('bpm_based')

                # Check for genre mentions
                common_genres = ['house', 'techno', 'dnb', 'dubstep', 'trance']
                part_lower = part.lower()
                if any(g in part_lower for g in common_genres):
                    folder_patterns.append('genre_based')

                # Check for artist names
                # Simple heuristic: CamelCase or single word
                if part and part[0].isupper():
                    folder_patterns.append('artist_based')

        # Aggregate results
        analysis = {
            'common_patterns': Counter(folder_patterns).most_common(5),
            'avg_depth': np.mean(folder_depths) if folder_depths else 0,
            'max_depth': max(folder_depths) if folder_depths else 0,
            'total_tracks_analyzed': len([t for t in self.library.tracks.values() if t.file_path])
        }

        return analysis

    def suggest_template(self) -> str:
        """
        Suggest a folder template based on existing structure.

        Returns:
            Template string (e.g. "{genre}/{bpm}BPM/{artist}")
        """
        analysis = self.analyze_existing_structure()

        patterns = dict(analysis['common_patterns'])

        # Build template based on detected patterns
        template_parts = []

        if patterns.get('genre_based', 0) > 5:
            template_parts.append('{genre}')

        if patterns.get('bpm_based', 0) > 5:
            template_parts.append('{bpm}BPM')

        if patterns.get('artist_based', 0) > 3:
            template_parts.append('{artist}')

        # Default template if nothing detected
        if not template_parts:
            template_parts = ['{genre}', '{artist}']

        return '/'.join(template_parts)

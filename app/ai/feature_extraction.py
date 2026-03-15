"""
Feature extraction for track similarity and ML operations.

Converts track metadata into numeric feature vectors that can be used
for similarity computation, clustering, and recommendations.
"""
import numpy as np
from typing import List, Dict, Tuple, Optional
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
import re

from ..core.models import Library, Track


# Camelot wheel mapping for harmonic mixing
# Maps musical keys to positions on the Camelot wheel
CAMELOT_WHEEL = {
    # Major keys (B side)
    'C': '8B', 'G': '9B', 'D': '10B', 'A': '11B', 'E': '12B', 'B': '1B',
    'F#': '2B', 'Gb': '2B', 'Db': '3B', 'C#': '3B', 'Ab': '4B', 'G#': '4B',
    'Eb': '5B', 'D#': '5B', 'Bb': '6B', 'A#': '6B', 'F': '7B',

    # Minor keys (A side)
    'Am': '8A', 'Em': '9A', 'Bm': '10A', 'F#m': '11A', 'Gbm': '11A',
    'C#m': '12A', 'Dbm': '12A', 'G#m': '1A', 'Abm': '1A',
    'D#m': '2A', 'Ebm': '2A', 'Bbm': '3A', 'A#m': '3A', 'Fm': '4A',
    'Cm': '5A', 'Gm': '6A', 'Dm': '7A',

    # Alternative notations
    'Cmaj': '8B', 'Cmin': '5A', 'Amin': '8A', 'Amaj': '11B',
}


class FeatureExtractor:
    """
    Extracts and combines multiple feature types from tracks.

    Features extracted:
    1. Numeric: BPM, duration, rating, play_count
    2. Key: Encoded as position on Camelot wheel (numeric + categorical)
    3. Genre: One-hot or TF-IDF encoded
    4. Text: TF-IDF on artist, title, folder path
    5. Playlists: Multi-hot encoding of playlist membership
    """

    def __init__(self, library: Library):
        self.library = library

        # Fitted transformers (fit once, reuse)
        self.text_vectorizer: Optional[TfidfVectorizer] = None
        self.genre_vectorizer: Optional[TfidfVectorizer] = None
        self.scaler: Optional[StandardScaler] = None

        # Vocabulary mappings
        self.all_playlists: List[str] = []
        self.genre_list: List[str] = []

    def fit(self):
        """
        Fit all feature extractors on the library.

        This must be called before extract_features().
        """
        tracks = self.library.get_all_tracks()

        # 1. Fit text vectorizer on artist/title/folder tokens
        text_corpus = []
        for track in tracks:
            tokens = self._extract_text_tokens(track)
            text_corpus.append(' '.join(tokens))

        self.text_vectorizer = TfidfVectorizer(
            max_features=100,
            min_df=2,
            ngram_range=(1, 2),
            lowercase=True,
            stop_words='english'
        )
        if text_corpus:
            self.text_vectorizer.fit(text_corpus)

        # 2. Fit genre vectorizer
        genre_corpus = [track.genre or 'Unknown' for track in tracks]
        self.genre_vectorizer = TfidfVectorizer(
            max_features=50,
            lowercase=True,
            token_pattern=r'\b\w+\b'
        )
        if genre_corpus:
            self.genre_vectorizer.fit(genre_corpus)

        # 3. Build playlist vocabulary
        all_playlist_ids = set()
        for track in tracks:
            all_playlist_ids.update(track.playlists)
        self.all_playlists = sorted(all_playlist_ids)

        # 4. Build genre list
        self.genre_list = sorted(set(t.genre for t in tracks if t.genre))

        # 5. Fit scaler for numeric features
        numeric_features = np.array([self._extract_numeric_features(t) for t in tracks])
        self.scaler = StandardScaler()
        self.scaler.fit(numeric_features)

    def extract_features(self, track: Track) -> np.ndarray:
        """
        Extract combined feature vector for a single track.

        Args:
            track: Track to extract features from

        Returns:
            1D numpy array of features

        Raises:
            RuntimeError: If fit() hasn't been called yet
        """
        if self.text_vectorizer is None or self.scaler is None:
            raise RuntimeError("FeatureExtractor must be fit() before extracting features")

        features_parts = []

        # 1. Numeric features (scaled)
        numeric = self._extract_numeric_features(track)
        numeric_scaled = self.scaler.transform([numeric])[0]
        features_parts.append(numeric_scaled)

        # 2. Key encoding (both numeric position and one-hot)
        key_features = self._encode_key(track.key)
        features_parts.append(key_features)

        # 3. Genre TF-IDF
        genre_vec = self.genre_vectorizer.transform([track.genre or 'Unknown']).toarray()[0]
        features_parts.append(genre_vec)

        # 4. Text TF-IDF
        text_tokens = ' '.join(self._extract_text_tokens(track))
        text_vec = self.text_vectorizer.transform([text_tokens]).toarray()[0]
        features_parts.append(text_vec)

        # 5. Playlist multi-hot encoding
        playlist_vec = self._encode_playlists(track.playlists)
        features_parts.append(playlist_vec)

        # Concatenate all feature parts
        combined = np.concatenate(features_parts)

        return combined

    def extract_all_features(self) -> Dict[str, np.ndarray]:
        """
        Extract features for all tracks in library.

        Returns:
            Dict mapping track_id -> feature vector
        """
        features = {}
        for track_id, track in self.library.tracks.items():
            features[track_id] = self.extract_features(track)
            # Also store in track object
            track.features = features[track_id]

        return features

    def _extract_numeric_features(self, track: Track) -> np.ndarray:
        """
        Extract numeric features: BPM, duration, rating, play_count.

        Missing values filled with median/default.
        """
        # Use median BPM if missing
        bpm = track.bpm if track.bpm else 120.0

        # Use 0 for missing duration
        duration = track.duration if track.duration else 0.0

        # Rating and play count
        rating = float(track.rating)
        play_count = float(track.play_count)

        return np.array([bpm, duration, rating, play_count])

    def _encode_key(self, key: Optional[str]) -> np.ndarray:
        """
        Encode musical key as numeric features.

        Uses Camelot wheel position (0-23) and one-hot encoding.

        Returns:
            Array of [camelot_position, sin(position), cos(position)]
            The sin/cos encoding captures the circular nature of keys.
        """
        if not key or key not in CAMELOT_WHEEL:
            # Unknown key - use neutral encoding
            return np.array([0.0, 0.0, 0.0])

        camelot = CAMELOT_WHEEL[key]

        # Extract position (1-12) and type (A/B)
        match = re.match(r'(\d+)([AB])', camelot)
        if not match:
            return np.array([0.0, 0.0, 0.0])

        position = int(match.group(1))  # 1-12
        key_type = match.group(2)  # A or B

        # Convert to 0-23 range (0-11 for A, 12-23 for B)
        if key_type == 'A':
            camelot_num = position - 1
        else:
            camelot_num = position - 1 + 12

        # Circular encoding
        angle = (camelot_num / 24.0) * 2 * np.pi
        sin_key = np.sin(angle)
        cos_key = np.cos(angle)

        return np.array([float(camelot_num), sin_key, cos_key])

    def _extract_text_tokens(self, track: Track) -> List[str]:
        """
        Extract text tokens from artist, title, album, folder path.

        Returns:
            List of tokens
        """
        tokens = []

        # Artist and title
        if track.artist:
            tokens.extend(track.artist.lower().split())
        if track.title:
            tokens.extend(track.title.lower().split())

        # Folder path tokens
        if track.file_path:
            # Extract folder names from path
            from pathlib import Path
            path_parts = Path(track.file_path).parts
            for part in path_parts[:-1]:  # Exclude filename
                # Split on common separators
                part_tokens = re.split(r'[_\-\s]+', part.lower())
                tokens.extend(part_tokens)

        return tokens

    def _encode_playlists(self, playlist_ids: List[str]) -> np.ndarray:
        """
        Encode playlist membership as multi-hot vector.

        Args:
            playlist_ids: List of playlist IDs track belongs to

        Returns:
            Binary vector indicating playlist membership
        """
        vec = np.zeros(len(self.all_playlists))

        for i, playlist_id in enumerate(self.all_playlists):
            if playlist_id in playlist_ids:
                vec[i] = 1.0

        return vec

    def get_feature_dimension(self) -> int:
        """Get the total dimensionality of feature vectors."""
        if self.scaler is None:
            raise RuntimeError("Must fit() before getting dimension")

        # Count dimensions
        dim = 0
        dim += 4  # numeric features
        dim += 3  # key encoding
        dim += len(self.genre_vectorizer.get_feature_names_out())
        dim += len(self.text_vectorizer.get_feature_names_out())
        dim += len(self.all_playlists)

        return dim

    def get_feature_names(self) -> List[str]:
        """Get human-readable feature names (for debugging/inspection)."""
        names = []

        # Numeric
        names.extend(['bpm', 'duration', 'rating', 'play_count'])

        # Key
        names.extend(['key_position', 'key_sin', 'key_cos'])

        # Genre
        genre_names = [f'genre_{name}' for name in self.genre_vectorizer.get_feature_names_out()]
        names.extend(genre_names)

        # Text
        text_names = [f'text_{name}' for name in self.text_vectorizer.get_feature_names_out()]
        names.extend(text_names)

        # Playlists
        playlist_names = [f'playlist_{pid}' for pid in self.all_playlists]
        names.extend(playlist_names)

        return names


def normalize_key(key_string: str) -> str:
    """
    Normalize different key notations to standard format.

    Examples:
    - "C major" -> "C"
    - "A minor" -> "Am"
    - "7A" (Camelot) -> "Dm"
    - "Db" -> "Db"

    Args:
        key_string: Raw key string

    Returns:
        Normalized key string
    """
    if not key_string:
        return ""

    key_string = key_string.strip()

    # Check if it's already in Camelot notation
    camelot_match = re.match(r'(\d+)([AB])', key_string)
    if camelot_match:
        # Convert Camelot to standard notation
        camelot_to_key = {v: k for k, v in CAMELOT_WHEEL.items()}
        return camelot_to_key.get(key_string, key_string)

    # Handle "X major" / "X minor" notation
    key_string = key_string.replace('major', '').replace('Major', '')
    key_string = key_string.replace('minor', 'm').replace('Minor', 'm')

    # Clean up
    key_string = key_string.strip()

    return key_string

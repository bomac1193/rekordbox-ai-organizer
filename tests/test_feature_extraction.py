"""
Unit tests for feature extraction.
"""
import unittest
import numpy as np
from app.core.models import Library, Track
from app.ai.feature_extraction import FeatureExtractor, normalize_key, CAMELOT_WHEEL


class TestFeatureExtraction(unittest.TestCase):
    """Test feature extraction functionality."""

    def setUp(self):
        """Set up test library with sample tracks."""
        self.library = Library()

        # Create sample tracks
        self.library.add_track(Track(
            track_id='1',
            title='Test Track 1',
            artist='Artist A',
            genre='House',
            bpm=125.0,
            key='C',
            rating=5,
            play_count=10,
            file_path='/music/house/track1.mp3',
            playlists=['playlist1']
        ))

        self.library.add_track(Track(
            track_id='2',
            title='Test Track 2',
            artist='Artist B',
            genre='Techno',
            bpm=135.0,
            key='Am',
            rating=4,
            play_count=5,
            file_path='/music/techno/track2.mp3',
            playlists=['playlist1', 'playlist2']
        ))

        self.library.add_track(Track(
            track_id='3',
            title='Test Track 3',
            artist='Artist A',
            genre='House',
            bpm=128.0,
            key='G',
            rating=3,
            play_count=2,
            file_path='/music/house/track3.mp3',
            playlists=['playlist2']
        ))

        self.extractor = FeatureExtractor(self.library)

    def test_fit(self):
        """Test fitting the feature extractor."""
        self.extractor.fit()

        # Check that transformers are initialized
        self.assertIsNotNone(self.extractor.text_vectorizer)
        self.assertIsNotNone(self.extractor.genre_vectorizer)
        self.assertIsNotNone(self.extractor.scaler)

    def test_extract_features(self):
        """Test feature extraction for a single track."""
        self.extractor.fit()

        track = self.library.get_track('1')
        features = self.extractor.extract_features(track)

        # Check that features is a numpy array
        self.assertIsInstance(features, np.ndarray)
        self.assertEqual(len(features.shape), 1)  # 1D array

        # Check that features are not all zeros
        self.assertTrue(np.any(features != 0))

    def test_extract_all_features(self):
        """Test extracting features for all tracks."""
        self.extractor.fit()
        all_features = self.extractor.extract_all_features()

        # Check that all tracks have features
        self.assertEqual(len(all_features), 3)

        # Check that features are stored in tracks
        for track in self.library.get_all_tracks():
            self.assertIsNotNone(track.features)

    def test_key_encoding(self):
        """Test musical key encoding."""
        self.extractor.fit()

        # Test with valid key
        key_features = self.extractor._encode_key('C')
        self.assertEqual(len(key_features), 3)

        # Test with invalid key
        key_features = self.extractor._encode_key('Invalid')
        self.assertEqual(len(key_features), 3)
        self.assertEqual(key_features[0], 0.0)

    def test_normalize_key(self):
        """Test key normalization."""
        self.assertEqual(normalize_key('C major'), 'C')
        self.assertEqual(normalize_key('A minor'), 'Am')
        self.assertEqual(normalize_key('  Db  '), 'Db')

    def test_numeric_features(self):
        """Test numeric feature extraction."""
        self.extractor.fit()

        track = self.library.get_track('1')
        numeric = self.extractor._extract_numeric_features(track)

        # Should have 4 features: BPM, duration, rating, play_count
        self.assertEqual(len(numeric), 4)
        self.assertEqual(numeric[0], 125.0)  # BPM
        self.assertEqual(numeric[2], 5.0)  # Rating
        self.assertEqual(numeric[3], 10.0)  # Play count

    def test_text_tokens(self):
        """Test text token extraction."""
        track = self.library.get_track('1')
        tokens = self.extractor._extract_text_tokens(track)

        # Should include artist, title, and folder tokens
        self.assertTrue(any('artist' in t for t in tokens))
        self.assertTrue(any('house' in t for t in tokens))

    def test_playlist_encoding(self):
        """Test playlist multi-hot encoding."""
        self.extractor.fit()

        # Track 1 has playlist1
        playlist_vec = self.extractor._encode_playlists(['playlist1'])
        self.assertTrue(np.any(playlist_vec == 1.0))

    def test_feature_dimension(self):
        """Test getting feature dimension."""
        self.extractor.fit()
        dim = self.extractor.get_feature_dimension()

        # Should be positive integer
        self.assertIsInstance(dim, int)
        self.assertGreater(dim, 0)

    def test_feature_names(self):
        """Test getting feature names."""
        self.extractor.fit()
        names = self.extractor.get_feature_names()

        # Should have names for all features
        self.assertEqual(len(names), self.extractor.get_feature_dimension())

        # Should include expected categories
        self.assertTrue(any('bpm' in name for name in names))
        self.assertTrue(any('genre' in name for name in names))


if __name__ == '__main__':
    unittest.main()

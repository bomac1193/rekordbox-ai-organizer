"""
Unit tests for recommendation engine.
"""
import unittest
from app.core.models import Library, Track
from app.ai.feature_extraction import FeatureExtractor
from app.ai.recommendations import RecommendationEngine, TemplateSuggester


class TestRecommendationEngine(unittest.TestCase):
    """Test recommendation functionality."""

    def setUp(self):
        """Set up test library with diverse tracks."""
        self.library = Library()

        # Create tracks with different characteristics
        for i in range(20):
            if i < 10:
                # House tracks
                self.library.add_track(Track(
                    track_id=f'house_{i}',
                    title=f'House Track {i}',
                    artist='House Artist',
                    genre='House',
                    bpm=125.0 + i,
                    key='C',
                    file_path=f'/music/house{i}.mp3'
                ))
            else:
                # DnB tracks
                self.library.add_track(Track(
                    track_id=f'dnb_{i}',
                    title=f'DnB Track {i}',
                    artist='DnB Artist',
                    genre='Drum & Bass',
                    bpm=170.0 + i,
                    key='Am',
                    file_path=f'/music/dnb{i}.mp3'
                ))

        self.extractor = FeatureExtractor(self.library)
        self.extractor.fit()

        self.engine = RecommendationEngine(self.library, self.extractor)

    def test_suggest_folder_structure(self):
        """Test generating folder suggestions."""
        suggestions = self.engine.suggest_folder_structure(
            n_folders=5, min_tracks_per_folder=2
        )

        # Should return suggestions
        self.assertGreater(len(suggestions), 0)

        # Each suggestion should have required fields
        for suggestion in suggestions:
            self.assertIsNotNone(suggestion.folder_name)
            self.assertGreater(len(suggestion.track_ids), 0)
            self.assertIsNotNone(suggestion.characteristics)
            self.assertGreaterEqual(suggestion.confidence, 0)
            self.assertLessEqual(suggestion.confidence, 1)

    def test_analyze_cluster(self):
        """Test cluster analysis."""
        # Get house tracks
        house_ids = [f'house_{i}' for i in range(10)]

        characteristics = self.engine._analyze_cluster(house_ids)

        # Should identify genre
        self.assertEqual(characteristics.get('dominant_genre'), 'House')

        # Should compute BPM stats
        self.assertIn('median_bpm', characteristics)
        self.assertGreater(characteristics['median_bpm'], 0)

    def test_generate_folder_name(self):
        """Test folder name generation."""
        characteristics = {
            'dominant_genre': 'House',
            'median_bpm': 125,
            'energy': 'medium',
            'track_count': 10
        }

        name = self.engine._generate_folder_name(characteristics)

        # Should include genre and BPM
        self.assertIn('House', name)
        self.assertIn('125', name)

    def test_suggest_smart_naming(self):
        """Test smart naming suggestion."""
        track = self.library.get_track('house_0')
        suggestion = self.engine.suggest_smart_naming(track)

        # Should return a path-like string
        self.assertIsInstance(suggestion, str)
        self.assertGreater(len(suggestion), 0)


class TestTemplateSuggester(unittest.TestCase):
    """Test template suggestion."""

    def setUp(self):
        """Set up test library."""
        self.library = Library()

        # Add tracks with structured paths
        for i in range(10):
            self.library.add_track(Track(
                track_id=str(i),
                title=f'Track {i}',
                artist=f'Artist {i % 3}',
                genre='House',
                bpm=125.0,
                file_path=f'/music/House/125BPM/Artist{i % 3}/track{i}.mp3'
            ))

        self.suggester = TemplateSuggester(self.library)

    def test_analyze_existing_structure(self):
        """Test analyzing existing folder structure."""
        analysis = self.suggester.analyze_existing_structure()

        # Should return analysis dict
        self.assertIn('common_patterns', analysis)
        self.assertIn('avg_depth', analysis)
        self.assertIn('total_tracks_analyzed', analysis)

    def test_suggest_template(self):
        """Test template suggestion."""
        template = self.suggester.suggest_template()

        # Should return a template string
        self.assertIsInstance(template, str)
        self.assertGreater(len(template), 0)


if __name__ == '__main__':
    unittest.main()

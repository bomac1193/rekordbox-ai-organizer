"""
Unit tests for similarity engine.
"""
import unittest
import numpy as np
from app.core.models import Library, Track
from app.ai.feature_extraction import FeatureExtractor
from app.ai.similarity import SimilarityEngine, FeatureWeightLearner


class TestSimilarityEngine(unittest.TestCase):
    """Test similarity computation."""

    def setUp(self):
        """Set up test library."""
        self.library = Library()

        # Create similar tracks
        self.library.add_track(Track(
            track_id='1',
            title='House Track 1',
            artist='DJ House',
            genre='House',
            bpm=125.0,
            key='C',
            file_path='/music/house1.mp3'
        ))

        self.library.add_track(Track(
            track_id='2',
            title='House Track 2',
            artist='DJ House',
            genre='House',
            bpm=126.0,
            key='C',
            file_path='/music/house2.mp3'
        ))

        # Create dissimilar track
        self.library.add_track(Track(
            track_id='3',
            title='DnB Track',
            artist='MC DnB',
            genre='Drum & Bass',
            bpm=170.0,
            key='Am',
            file_path='/music/dnb1.mp3'
        ))

        self.extractor = FeatureExtractor(self.library)
        self.extractor.fit()

        self.engine = SimilarityEngine(self.library, self.extractor)

    def test_build_feature_matrix(self):
        """Test building feature matrix."""
        self.engine.build_feature_matrix()

        # Check matrix shape
        self.assertIsNotNone(self.engine.feature_matrix)
        self.assertEqual(self.engine.feature_matrix.shape[0], 3)  # 3 tracks

        # Check track IDs are ordered
        self.assertEqual(len(self.engine.track_ids_ordered), 3)

    def test_find_similar(self):
        """Test finding similar tracks."""
        self.engine.build_feature_matrix()

        # Find tracks similar to track 1 (House)
        similar = self.engine.find_similar('1', top_k=2)

        # Should return results
        self.assertGreater(len(similar), 0)

        # First result should be track 2 (also House)
        self.assertEqual(similar[0].track_id, '2')

        # Similarity should be positive
        self.assertGreater(similar[0].similarity, 0)

    def test_find_similar_to_group(self):
        """Test finding tracks similar to a group."""
        self.engine.build_feature_matrix()

        # Find tracks similar to house tracks
        similar = self.engine.find_similar_to_group(['1', '2'], top_k=1)

        # Should return track 3 (the only other track)
        self.assertEqual(len(similar), 1)

    def test_compute_similarity(self):
        """Test computing pairwise similarity."""
        self.engine.build_feature_matrix()

        # Similar tracks should have high similarity
        sim_12 = self.engine.compute_similarity('1', '2')
        self.assertGreater(sim_12, 0.5)

        # Dissimilar tracks should have lower similarity
        sim_13 = self.engine.compute_similarity('1', '3')
        self.assertLess(sim_13, sim_12)


class TestFeatureWeightLearner(unittest.TestCase):
    """Test feature weight learning."""

    def test_initialization(self):
        """Test learner initialization."""
        learner = FeatureWeightLearner()
        self.assertIsNone(learner.weights)

        # With initial weights
        initial = np.ones(10)
        learner = FeatureWeightLearner(initial_weights=initial)
        np.testing.assert_array_equal(learner.weights, initial)

    def test_update_from_feedback(self):
        """Test updating weights from feedback."""
        learner = FeatureWeightLearner()

        # Create dummy features
        features1 = np.array([1.0, 0.5, 0.0])
        features2 = np.array([0.9, 0.6, 0.1])

        # Update with positive feedback
        learner.update_from_feedback(features1, features2, accepted=True)

        # Weights should be updated
        self.assertIsNotNone(learner.weights)
        self.assertEqual(len(learner.adjustment_history), 1)

    def test_reset(self):
        """Test resetting weights."""
        learner = FeatureWeightLearner(np.array([1.0, 2.0, 3.0]))

        learner.reset()

        # Weights should be uniform
        np.testing.assert_array_equal(learner.weights, np.ones(3))


if __name__ == '__main__':
    unittest.main()

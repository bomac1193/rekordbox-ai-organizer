# Architecture Documentation

## System Overview

Rekordbox AI Organizer is a desktop application built with a clean separation between:
1. **Core library management** (data models, file operations)
2. **AI/ML components** (feature extraction, similarity, recommendations)
3. **User interface** (PyQt6 GUI)

This modular architecture allows each component to be developed, tested, and improved independently.

## Core Components

### 1. Data Models (`app/core/models.py`)

#### Track
The fundamental data structure representing a single music track.

**Attributes:**
- **Metadata**: `track_id`, `title`, `artist`, `album`, `genre`, `bpm`, `key`, `rating`, `play_count`
- **File info**: `file_path`, `duration`, `bitrate`
- **Organization**: `playlists[]` (list of playlist IDs)
- **ML features**: `features` (numpy array), `embedding` (for future use)

**Methods:**
- `get_folder_path()`: Returns parent directory
- `to_dict()` / `from_dict()`: Serialization

#### Library
Container for the complete music collection.

**Structure:**
- `tracks: Dict[str, Track]` - Fast lookup by track ID
- `playlists: Dict[str, Playlist]` - Playlist management
- `metadata: Dict` - Library-level info

**Methods:**
- `add_track()`, `get_track()`: Track management
- `search_tracks(query)`: Full-text search
- `get_statistics()`: Library analytics

### 2. Library Loader (`app/core/library_loader.py`)

#### RekordboxXMLLoader
Parses Rekordbox XML exports into Library objects.

**XML Structure:**
```xml
<DJ_PLAYLISTS>
  <COLLECTION>
    <TRACK TrackID="1" Name="Title" Artist="Artist" .../>
  </COLLECTION>
  <PLAYLISTS>
    <NODE Type="0" Name="ROOT">
      <NODE Type="1" Name="PlaylistName">
        <TRACK Key="1"/>
      </NODE>
    </NODE>
  </PLAYLISTS>
</DJ_PLAYLISTS>
```

**Key Features:**
- URL decoding of file paths
- Rating conversion (0-255 → 0-5)
- Recursive playlist tree parsing
- Bidirectional playlist-track linking

**Export Function:**
- `save_library_to_xml()`: Converts Library back to XML format
- Preserves original metadata via `Track.metadata` dict

### 3. File Operations (`app/core/file_ops.py`)

#### FileOrganizer
Plans and executes file operations without risking data loss.

**Design Pattern:**
1. **Plan** operations (dry-run mode)
2. **Preview** what will happen
3. **Execute** with error handling

**FileOperation:**
- Represents a planned operation: `old_path → new_path`
- Types: `move`, `rename`, `copy`

**Safety Features:**
- Parent directory existence checks
- Destination conflict detection
- Operation batching with rollback capability

#### TemplateOrganizer
Applies user-defined templates to generate file paths.

**Template Syntax:**
```
{genre}/{bpm}BPM/{artist} - {title}
```

**Supported Variables:**
- `{artist}`, `{title}`, `{album}`
- `{genre}`, `{bpm}`, `{key}`
- `{year}` (from metadata)

## AI/ML Components

### 4. Feature Extraction (`app/ai/feature_extraction.py`)

#### FeatureExtractor
Converts tracks into machine-learning-ready feature vectors.

**Feature Pipeline:**
```
Track → [Numeric, Key, Genre, Text, Playlists] → Combined Vector
```

**Feature Types:**

1. **Numeric Features** (4 dims)
   - BPM, duration, rating, play_count
   - Scaled with `StandardScaler`

2. **Key Encoding** (3 dims)
   - Camelot wheel position (0-23)
   - Circular encoding: `sin(θ)`, `cos(θ)`
   - Captures harmonic relationships

3. **Genre Features** (50 dims, TF-IDF)
   - Handles multi-genre tags
   - Lower-dimensional than one-hot

4. **Text Features** (100 dims, TF-IDF)
   - Artist, title, folder path tokens
   - Bi-grams (1-2 word phrases)
   - Stop words removed

5. **Playlist Features** (N dims, multi-hot)
   - Binary vector indicating playlist membership
   - Captures organizational context

**Total Dimensionality:** ~160-200 dimensions (varies by library)

#### Camelot Wheel Mapping
Musical keys encoded for harmonic mixing compatibility:
- Major keys: 1B-12B
- Minor keys: 1A-12A
- Compatible keys are adjacent on the wheel

**Why Circular Encoding?**
Keys wrap around (12A → 1A), so linear encoding would incorrectly distance them. Sin/cos encoding preserves circular topology.

### 5. Similarity Engine (`app/ai/similarity.py`)

#### SimilarityEngine
Computes track similarities using cosine similarity.

**Process:**
1. Build feature matrix (N tracks × D features)
2. Apply learned feature weights
3. Compute cosine similarity between query and all tracks
4. Return top-K ranked results

**Formula:**
```
similarity(A, B) = (w ⊙ A) · (w ⊙ B) / (||w ⊙ A|| × ||w ⊙ B||)
```
where `w` = feature weight vector, `⊙` = element-wise product

**Optimizations:**
- Precomputed feature matrix for O(1) similarity lookups
- Batch processing with NumPy/scikit-learn
- Weighted features for personalization

#### FeatureWeightLearner
Online learning algorithm for feature weights.

**Algorithm:**
```python
for each feedback (track_A, track_B, accepted):
    feature_similarity = 1 - |features_A - features_B|

    if accepted:
        weights += learning_rate × feature_similarity
    else:
        weights -= learning_rate × feature_similarity

    weights = max(weights, 0.1)  # Keep positive
    weights /= mean(weights)      # Normalize
```

**Intuition:**
- If user accepts a match, boost weights of features that were similar
- If user rejects a match, reduce weights of features that were similar
- Over time, weights align with user preferences

### 6. Recommendations (`app/ai/recommendations.py`)

#### RecommendationEngine
Generates intelligent folder organization suggestions.

**Clustering Approach:**
```
1. Extract features for all tracks
2. Run MiniBatchKMeans clustering (K = n_folders)
3. Analyze each cluster:
   - Dominant genre
   - Median BPM
   - BPM range and variance
   - Top artists
   - Energy level (BPM-based)
4. Generate folder name from cluster characteristics
5. Compute confidence score (cluster cohesion)
6. Return sorted by confidence
```

**Folder Naming Logic:**
```python
# Example cluster characteristics
{
    'dominant_genre': 'House',
    'median_bpm': 125,
    'energy': 'medium',
    'top_artists': ['Artist A']
}

# Generated name
"House_125_Groovy"
```

**Confidence Score:**
```
confidence = 1 / (1 + cluster_variance)
```
Lower variance = tighter cluster = higher confidence

#### TemplateSuggester
Analyzes existing folder structure to suggest templates.

**Pattern Detection:**
- Searches for common folder naming patterns
- Detects BPM-based organization
- Identifies genre-based hierarchies
- Recognizes artist-based grouping

### 7. Usage Tracking (`app/ai/usage_tracking.py`)

#### UsageTracker
SQLite-backed event logging system.

**Tables:**

1. **track_interactions**
   - Logs: previews, selections, searches
   - Schema: `(timestamp, track_id, interaction_type, metadata)`

2. **suggestion_feedback**
   - Logs: accepted/rejected suggestions
   - Schema: `(timestamp, suggestion_type, accepted, track_ids, folder_name, metadata)`

3. **search_queries**
   - Logs: search terms, result counts, selected tracks
   - Schema: `(timestamp, query, result_count, selected_track_id)`

4. **feature_weights**
   - Stores: learned weights
   - Schema: `(feature_name, weight, last_updated)`

5. **file_operations**
   - Logs: file moves/renames
   - Schema: `(timestamp, track_id, old_path, new_path, operation_type)`

#### PreferenceLearner
Analyzes usage patterns to extract insights.

**Preference Indicators:**
- High-frequency searches → boost text/genre weights
- Accepted similar tracks → boost BPM/key weights
- Playlist interactions → boost playlist weights

### 8. Issues Detection (`app/ai/issues.py`)

#### IssueDetector
Identifies library problems.

**Detection Methods:**

1. **Duplicate Detection**
   - Exact path matches
   - Same artist+title with similar BPM/duration

2. **Inconsistent Naming**
   - Levenshtein distance on genre/artist strings
   - Threshold: 20-30% similarity
   - Example: "Drum & Bass" vs "DnB" vs "Drum and Bass"

3. **Missing Metadata**
   - Tracks without BPM/genre/key
   - Severity based on percentage missing

4. **File Naming Issues**
   - Paths exceeding 200 characters
   - Special characters that may cause problems

#### InsightGenerator
Computes library statistics.

**Metrics:**
- Genre distribution (top 10)
- BPM ranges and statistics
- Key distribution
- Rating distribution
- Playlist analytics
- Folder organization metrics

## User Interface

### 9. Qt Models (`app/ui/models.py`)

#### TrackTableModel
Qt's Model-View architecture adapter for track display.

**Responsibilities:**
- Convert Track objects to table rows
- Format BPM, rating (stars), file paths
- Support sorting, filtering
- Highlight similar tracks

### 10. Main Window (`app/ui/main_window.py`)

#### MainWindow
PyQt6 application with three tabs.

**Tab 1: Library Browser**
- Track table with search
- Similar tracks sidebar
- Real-time search with usage logging

**Tab 2: AI Suggestions**
- Cluster-based folder suggestions
- Configurable number of groups
- Accept/reject feedback

**Tab 3: Issues & Insights**
- Detected problems list
- Library statistics
- Issue details panel

**Threading:**
- AI initialization runs in background (`QThread`)
- Progress updates via signals
- Prevents UI freezing during computation

## Data Flow

### Loading a Library
```
User selects XML
    ↓
RekordboxXMLLoader.load_from_file()
    ↓
Parse COLLECTION → Create Track objects
Parse PLAYLISTS → Create Playlist objects
Link tracks ↔ playlists
    ↓
Library object
    ↓
Display in TrackTableModel
```

### Initializing AI
```
User clicks "Initialize AI"
    ↓
AIProcessingThread starts
    ↓
FeatureExtractor.fit()
  - Fit TfidfVectorizer on text/genres
  - Fit StandardScaler on numeric features
  - Build vocabulary (playlists, genres)
    ↓
FeatureExtractor.extract_all_features()
  - Extract features for every track
  - Store in Track.features
    ↓
SimilarityEngine.build_feature_matrix()
  - Stack all feature vectors
  - Precompute for fast lookup
    ↓
AI ready!
```

### Finding Similar Tracks
```
User selects track(s) → clicks "Find Similar"
    ↓
SimilarityEngine.find_similar(track_id)
    ↓
Get query track features
Apply feature weights
Compute cosine similarity with all tracks
Sort by similarity
    ↓
Return top-K SimilarTrack objects
    ↓
Display in sidebar
Highlight in table
Log interaction
```

### Generating Suggestions
```
User sets n_folders → clicks "Generate"
    ↓
RecommendationEngine.suggest_folder_structure(n_folders)
    ↓
Get feature matrix
Run MiniBatchKMeans(n_clusters=n_folders)
    ↓
For each cluster:
  - Get track IDs in cluster
  - Analyze characteristics (genre, BPM, etc.)
  - Generate folder name
  - Compute confidence
    ↓
Sort by confidence
    ↓
Return FolderSuggestion objects
    ↓
Display in list
```

## Extension Points

### Adding New Features
1. Extend `FeatureExtractor._extract_X_features()`
2. Update `extract_features()` to include new features
3. Update `get_feature_names()` for debugging

### Custom Similarity Metrics
1. Implement new similarity function in `similarity.py`
2. Replace `cosine_similarity()` with custom metric
3. Adjust `compute_similarity()` accordingly

### Alternative Clustering
1. Import new clustering algorithm from scikit-learn
2. Replace `MiniBatchKMeans` in `recommendations.py`
3. Adjust `_analyze_cluster()` if cluster semantics differ

### Audio Features (Future)
```python
# In FeatureExtractor
def extract_audio_features(self, track):
    import librosa

    y, sr = librosa.load(track.file_path, duration=30)

    # Spectral features
    spectral_centroid = librosa.feature.spectral_centroid(y=y, sr=sr)
    spectral_rolloff = librosa.feature.spectral_rolloff(y=y, sr=sr)

    # Rhythm features
    tempo, beats = librosa.beat.beat_track(y=y, sr=sr)

    # MFCCs (timbre)
    mfccs = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13)

    # Aggregate to single vector
    features = np.concatenate([
        [tempo],
        np.mean(spectral_centroid),
        np.mean(spectral_rolloff),
        np.mean(mfccs, axis=1)
    ])

    return features
```

## Performance Considerations

### Scalability
- **Small libraries** (<1000 tracks): Instant performance
- **Medium libraries** (1000-5000 tracks): 10-30s initialization
- **Large libraries** (5000-20000 tracks): 30-120s initialization

### Optimization Strategies
1. **Caching**: Features computed once per session
2. **Batch Processing**: NumPy vectorization
3. **Sparse Matrices**: TF-IDF uses sparse representation
4. **Incremental Clustering**: MiniBatchKMeans for large datasets

### Memory Usage
- Feature matrix: ~N × 200 × 8 bytes (float64)
- For 10,000 tracks: ~16 MB
- Acceptable for modern systems

## Testing Strategy

### Unit Tests
- **Feature extraction**: Verify dimensions, encoding correctness
- **Similarity**: Test ranking, symmetry
- **Recommendations**: Cluster quality, naming logic
- **Usage tracking**: Database operations

### Integration Tests
- **End-to-end**: Load XML → Extract features → Find similar → Generate suggestions
- **Data integrity**: Round-trip XML export/import

### Manual Testing
- **UI responsiveness**: Long operations in background threads
- **Edge cases**: Empty libraries, missing metadata
- **Cross-platform**: Windows, macOS, Linux

## Future Enhancements

### Short-term
1. **Audio feature extraction** with librosa
2. **Playlist-based organization** suggestions
3. **Export folder structure** to file system
4. **Undo/redo** for operations

### Medium-term
1. **Deep learning embeddings** (track2vec)
2. **Collaborative filtering** (recommend based on other DJs)
3. **Real-time monitoring** of folder changes
4. **Integration with Rekordbox** via database

### Long-term
1. **Cloud sync** for multi-device usage
2. **Community features** (share folder templates)
3. **Advanced visualizations** (t-SNE of library)
4. **Automated tagging** with MusicBrainz/Discogs APIs

---

This architecture is designed to be **modular**, **extensible**, and **testable**. Each component has clear responsibilities and can be improved independently.

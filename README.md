# Rekordbox AI Organizer

An intelligent music library organizer for DJs that learns from your behavior and helps you manage your Rekordbox collection with AI-powered recommendations.

![Version](https://img.shields.io/badge/version-1.0.0-blue)
![Python](https://img.shields.io/badge/python-3.8+-green)
![License](https://img.shields.io/badge/license-MIT-orange)

## 🎧 Features

### Core Functionality
- **Load & Manage Rekordbox Libraries**: Import your Rekordbox XML export and browse your entire collection
- **Smart Search**: Full-text search across tracks, artists, albums, and genres
- **File Organization**: Plan and execute bulk file moves and renames
- **XML Export**: Export updated libraries back to Rekordbox-compatible XML

### AI-Powered Intelligence

#### 🔍 **Similar Track Discovery**
- Find tracks similar to any song or group of songs
- Uses machine learning to analyze BPM, key, genre, playlists, and text features
- Helps you discover forgotten tracks in your collection

#### 📁 **Smart Folder Suggestions**
- Automatically suggests folder organization structures using clustering
- Generates intelligent folder names based on track characteristics
  - Example: `DNB_170_HighEnergy`, `House_125_Groovy`
- Configurable number of groups and minimum tracks per folder

#### 🧠 **Learns from Your Behavior**
- Tracks which suggestions you accept or reject
- Adapts similarity weights based on your preferences
- Logs search patterns to improve recommendations over time
- Personalizes to match your DJ workflow

#### 🔎 **Library Issues Detection**
- **Duplicate Detection**: Finds identical file paths and similar metadata
- **Inconsistent Naming**: Detects genre/artist variations (e.g., "DnB" vs "Drum & Bass")
- **Missing Metadata**: Identifies tracks lacking BPM, genre, or key information
- **File Naming Problems**: Flags overly long paths or problematic characters

#### 📊 **Library Insights**
- Genre distribution analysis
- BPM statistics and ranges
- Top artists and keys
- Playlist analytics
- Overall collection health metrics

## 🚀 Installation

### Requirements
- Python 3.8 or higher
- PyQt6
- pandas, numpy, scikit-learn
- python-Levenshtein

### Setup

1. Clone or download this repository:
```bash
cd rekordbox-ai-organizer
```

2. Create a virtual environment (recommended):
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Run the application:
```bash
python -m app.main
```

## 📖 Quick Start

### 1. Export Your Rekordbox Library
1. Open Rekordbox
2. Go to **File → Export Collection in XML format**
3. Save the XML file somewhere accessible

### 2. Load Your Library
1. Launch Rekordbox AI Organizer
2. Click **Load XML**
3. Select your exported XML file
4. Wait for the library to load

### 3. Initialize AI
1. Click **Initialize AI** (this takes a few seconds)
2. The app will:
   - Extract features from all tracks
   - Build similarity index
   - Prepare clustering models

### 4. Explore Features

#### Find Similar Tracks
1. Go to the **Library** tab
2. Select a track in the table
3. Click **Find Similar**
4. View similar tracks in the sidebar (sorted by similarity score)

#### Generate Folder Suggestions
1. Go to the **AI Suggestions** tab
2. Set the number of folder groups (default: 20)
3. Click **Generate Suggestions**
4. Browse suggested groupings
5. Click a suggestion to see details
6. Accept or reject suggestions

#### Detect Issues
1. Go to the **Issues & Insights** tab
2. Click **Detect Issues**
3. Review detected problems
4. Check library insights and statistics

## 🏗️ Architecture

### Project Structure

```
rekordbox-ai-organizer/
├── app/
│   ├── main.py              # Application entry point
│   ├── core/                # Core business logic
│   │   ├── models.py        # Data models (Track, Library, etc.)
│   │   ├── library_loader.py # Rekordbox XML parser
│   │   └── file_ops.py      # File operations
│   ├── ai/                  # AI/ML components
│   │   ├── feature_extraction.py  # Feature engineering
│   │   ├── similarity.py    # Similarity computation
│   │   ├── recommendations.py # Clustering & suggestions
│   │   ├── usage_tracking.py # User behavior tracking
│   │   └── issues.py        # Problem detection
│   └── ui/                  # User interface
│       ├── models.py        # Qt table models
│       └── main_window.py   # Main application window
├── tests/                   # Unit tests
├── requirements.txt
└── README.md
```

### How It Works

#### Feature Extraction
Tracks are converted into numeric feature vectors combining:
- **Numeric**: BPM, duration, rating, play count
- **Key**: Camelot wheel encoding (circular, supports harmonic mixing)
- **Genre**: TF-IDF encoding
- **Text**: TF-IDF on artist/title/folder tokens
- **Playlists**: Multi-hot encoding of playlist membership

#### Similarity Engine
- Uses **cosine similarity** on weighted feature vectors
- Configurable feature weights (learned from user feedback)
- Fast nearest-neighbor search with precomputed feature matrix

#### Recommendations
- **MiniBatchKMeans** clustering to group similar tracks
- Cluster analysis identifies dominant genre, BPM range, energy level
- Intelligent folder name generation from cluster characteristics
- Confidence scoring based on cluster cohesion

#### Usage Tracking
- Local SQLite database stores all interactions
- Tracks searches, selections, previews, accepted/rejected suggestions
- Used to learn preferences and adjust feature weights over time

## 🔧 Customization & Extension

### Adjusting Feature Weights
The similarity engine uses weighted features. You can manually adjust these in code:

```python
# In your code or interactive session
similarity_engine.update_weights({
    'bpm': 1.5,      # Increase BPM importance
    'genre': 1.2,    # Increase genre importance
    'key': 0.8       # Decrease key importance
})
```

### Adding Custom Features
To add audio-based features (requires `librosa`):

1. Install librosa:
```bash
pip install librosa
```

2. Extend `FeatureExtractor` in `app/ai/feature_extraction.py`:
```python
def extract_audio_features(self, track):
    import librosa
    y, sr = librosa.load(track.file_path)

    # Extract features
    spectral_centroid = librosa.feature.spectral_centroid(y=y, sr=sr)
    # ... add more features

    return features
```

### Changing Clustering Algorithm
Swap out MiniBatchKMeans in `app/ai/recommendations.py`:

```python
from sklearn.cluster import DBSCAN

# In RecommendationEngine.suggest_folder_structure()
self.clusterer = DBSCAN(eps=0.5, min_samples=5)
```

## 🧪 Testing

Run unit tests:
```bash
python -m unittest discover tests
```

Run specific test:
```bash
python -m unittest tests.test_feature_extraction
```

## 📝 Usage Notes & Tips

### Performance
- Initial AI setup takes 10-30 seconds for large libraries (5000+ tracks)
- Feature extraction is cached - only computed once per session
- Similarity search is fast after initialization (<100ms)

### Best Practices
1. **Export Clean Data**: Ensure your Rekordbox library has good metadata before exporting
2. **Start Small**: Test with folder suggestions of 10-20 groups before scaling up
3. **Review Suggestions**: Always preview AI suggestions before applying file operations
4. **Iterative Organization**: Organize in batches, accept/reject suggestions to teach the AI

### Limitations
- **File Operations**: This version plans operations but doesn't execute actual file moves (safety feature)
- **Audio Analysis**: Optional - requires manual setup of librosa
- **One-Way Sync**: Changes aren't automatically synced back to Rekordbox (use XML export)

## 🤝 Contributing

This is a reference implementation. Feel free to:
- Add audio feature extraction
- Implement advanced clustering algorithms
- Add visualization of library statistics
- Integrate with other DJ software
- Improve the UI/UX

## 📄 License

MIT License - feel free to use and modify for your needs.

## 🙏 Acknowledgments

Inspired by:
- **SOMA Enner** - Touch plate interface concept
- **Elektron Digitakt** - Pattern-based workflow
- **Rekordbox** - Professional DJ library management

Built with:
- **PyQt6** - Modern Python GUI framework
- **scikit-learn** - Machine learning toolkit
- **pandas** - Data manipulation

---

**Note**: This software is designed for personal music library management. Always maintain backups of your music collection before performing bulk file operations.

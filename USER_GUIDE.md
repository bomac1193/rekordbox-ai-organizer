# User Guide - Rekordbox AI Organizer

## Table of Contents
1. [Getting Started](#getting-started)
2. [Library Management](#library-management)
3. [AI Features](#ai-features)
4. [Issues & Insights](#issues--insights)
5. [Tips & Tricks](#tips--tricks)
6. [Troubleshooting](#troubleshooting)

## Getting Started

### First-Time Setup

#### 1. Export Your Rekordbox Library
Before using the AI Organizer, you need to export your Rekordbox library:

1. Open **Rekordbox**
2. Click **File** → **Export Collection in XML format**
3. Choose a location (e.g., `Desktop/rekordbox-export.xml`)
4. Click **Save**

**Note:** This creates a snapshot of your library. Any changes in Rekordbox after export won't be reflected until you export again.

#### 2. Launch the Application
```bash
python -m app.main
```

The main window will open with three tabs:
- **Library**: Browse and search your tracks
- **AI Suggestions**: Get smart folder organization ideas
- **Issues & Insights**: Detect and fix library problems

#### 3. Load Your Library
1. Click **Load XML** in the top toolbar
2. Select your exported XML file
3. Wait for loading to complete
4. You'll see your track count and library stats in the status bar

#### 4. Initialize AI
1. Click **Initialize AI** (this is required before using AI features)
2. Wait 10-60 seconds while the app:
   - Analyzes your tracks
   - Extracts features (BPM, genre, key, etc.)
   - Builds similarity index
   - Prepares clustering models
3. When complete, you'll see "AI ready!" in the status bar

**Pro tip:** Initialize AI immediately after loading to start exploring while the system processes.

## Library Management

### Browsing Your Collection

The **Library** tab shows all your tracks in a sortable table.

#### Table Columns
- **Title**: Track name
- **Artist**: Artist name
- **Album**: Album name
- **Genre**: Genre tag
- **BPM**: Beats per minute
- **Key**: Musical key (Camelot or standard notation)
- **Rating**: Star rating (★★★★★)
- **Plays**: Play count
- **File Path**: Location on disk (hover to see full path)

#### Sorting
Click any column header to sort by that field:
- Click once: Ascending order
- Click twice: Descending order
- Click third time: Return to original order

### Searching Tracks

The search box at the top performs **live search** across all metadata:
- Artist names
- Track titles
- Album names
- Genres
- File paths

**Example searches:**
- `"house"` - All house tracks
- `"artist:Solomun"` - Tracks by Solomun
- `"170"` - Tracks around 170 BPM (or with "170" in name/path)
- `"dnb roller"` - DnB tracks with "roller" in title

**Search tip:** The app learns from your searches! Frequently searched terms influence AI recommendations.

### Track Selection

Click a row to select a track:
- **Single click**: Select one track
- **Ctrl+Click**: Add to selection (multi-select)
- **Shift+Click**: Select range

Selected tracks can be used for:
- Finding similar tracks
- Bulk operations (future feature)

## AI Features

### Finding Similar Tracks

The similarity engine helps you discover tracks that go well together.

#### How to Use
1. Select one or more tracks in the table
2. Click **Find Similar** in the sidebar
3. View similar tracks ranked by similarity score

#### Understanding Similarity Scores
- **0.90-1.00**: Extremely similar (almost identical characteristics)
- **0.70-0.90**: Very similar (great for same folder/playlist)
- **0.50-0.70**: Somewhat similar (related genre/style)
- **Below 0.50**: Loosely related

#### What Makes Tracks Similar?
The AI considers multiple factors:
- **BPM proximity** (±5 BPM is very similar)
- **Musical key compatibility** (harmonic mixing)
- **Genre match** (same or related genres)
- **Playlist co-occurrence** (tracks in same playlists)
- **Text similarity** (artist names, folder structure)

#### Use Cases
- **Building playlists**: Find tracks that flow well together
- **Rediscovering music**: Find forgotten tracks similar to your favorites
- **Organization**: Group similar tracks into folders
- **DJ sets**: Build track lists with harmonic/tempo compatibility

### Smart Folder Suggestions

The recommendation engine automatically organizes your library into folders.

#### How to Use
1. Go to the **AI Suggestions** tab
2. Set the number of folder groups (default: 20)
   - Fewer groups (5-10): Broad categories
   - More groups (30-50): Specific subcategories
3. Click **Generate Suggestions**
4. Wait while the AI clusters your tracks
5. Browse the suggested groupings

#### Understanding Suggestions

Each suggestion shows:
- **Folder name**: Auto-generated based on cluster characteristics
- **Track count**: Number of tracks in this group
- **Confidence score**: How cohesive this grouping is (0.0-1.0)

Click a suggestion to see:
- **Characteristics**: Dominant genre, BPM range, energy level, top artists
- **Sample tracks**: Preview of what's in this folder

#### Folder Naming Examples
The AI generates names like:
- `House_125_Groovy` - House tracks around 125 BPM
- `DNB_170_HighEnergy` - Fast drum & bass
- `Techno_135_Dark` - Dark techno around 135 BPM
- `AfroHouse_120_Percussive` - Afro house with percussion focus

#### Accepting/Rejecting Suggestions

**Accept:**
- Click **Accept Suggestion** to mark it as good
- The AI learns from this and will make similar suggestions in the future

**Reject:**
- Click **Reject** to remove it from the list
- The AI learns to avoid similar groupings

**Important:** Currently, accepting a suggestion only logs your preference. Actual file moving is not implemented in this version (safety feature).

#### Tips for Better Suggestions
1. **Start with more groups** (30-40) then narrow down
2. **Review characteristics** - do they make sense for this cluster?
3. **Check confidence scores** - prioritize high-confidence suggestions
4. **Rename folders** - auto-generated names are starting points
5. **Merge/split clusters** - combine similar groups or break up large ones

### Learning from Your Behavior

The AI adapts to your preferences over time:

#### What It Learns From
- **Search patterns**: Frequent genre/BPM searches boost those features
- **Similar track clicks**: Accepted similar tracks teach the AI your taste
- **Suggestion feedback**: Accepted/rejected folder suggestions
- **Track interactions**: Previews, selections, frequent tracks

#### How It Adapts
- **Feature weights**: BPM, genre, key, etc. are weighted based on your usage
- **Similarity rankings**: More relevant tracks appear higher
- **Folder suggestions**: Groupings match your organizational style

#### Viewing Learning Data
The app stores usage data in `app/data/usage.db`. You can:
- Check total interactions
- View suggestion acceptance rate
- See common search terms

**Privacy note:** All data is stored locally on your machine. Nothing is sent to external servers.

## Issues & Insights

### Detecting Library Issues

The **Issues & Insights** tab helps you find and fix library problems.

#### How to Use
1. Go to **Issues & Insights** tab
2. Click **Detect Issues**
3. Review the list of detected problems
4. Click an issue to see details and suggested fixes

#### Issue Types

##### 🔴 High Severity

**Duplicate File Paths**
- Multiple tracks pointing to the same file
- **Fix**: Remove duplicate library entries

**Problematic Filenames**
- Files with special characters `< > : " | ? *`
- **Fix**: Rename files to use safe characters

##### 🟡 Medium Severity

**Possible Duplicate Tracks**
- Different files with identical artist + title + BPM
- **Fix**: Review and keep only one version

**Inconsistent Artist Names**
- Same artist spelled differently ("Solomun" vs "Solomon")
- **Fix**: Standardize to most common spelling

**Missing Genre Tags**
- Many tracks without genre information
- **Fix**: Add genre tags manually or use auto-tagging tools

##### 🔵 Low Severity

**Inconsistent Genre Naming**
- Similar genres spelled differently ("DnB", "Drum & Bass", "Drum and Bass")
- **Fix**: Pick one standard spelling

**Missing BPM/Key**
- Tracks without BPM or key data
- **Fix**: Use Rekordbox's analysis feature or manual tagging

**Long File Paths**
- Paths exceeding 200 characters (can cause issues on Windows)
- **Fix**: Reorganize with shorter folder structure

### Library Insights

The insights panel shows statistics about your collection:

#### Genre Distribution
- Top 10 genres by track count
- Helps identify your main musical focus

#### BPM Statistics
- **Range**: Slowest to fastest track
- **Median**: Middle BPM value
- **BPM Ranges**: Distribution across tempo categories
  - Slow (<100 BPM): Downtempo, ambient, hip-hop
  - Medium (100-130): House, disco, garage
  - Fast (130-150): Techno, trance, hard house
  - Very Fast (150+): DnB, hardstyle, footwork

#### Top Artists
- Artists with the most tracks in your library
- Useful for creating artist-focused folders

#### Top Keys
- Most common musical keys
- Helps plan harmonic mixing sets

#### Playlist Analytics
- Total playlists
- Average tracks per playlist
- Largest playlist

#### File Organization
- Total unique folders
- Average tracks per folder
- Indicates organization level (many folders = well-organized, few = needs work)

### Using Insights for Organization

**Example workflow:**
1. Check **Genre Distribution** - see you have 500 House tracks
2. Check **BPM Stats** for House - ranges from 120-128 BPM
3. Generate **AI Suggestions** with 5 groups
4. AI creates:
   - `House_120_Chill`
   - `House_123_DeepVibes`
   - `House_125_Groovy`
   - `House_128_Peak`
   - `House_130_Energy`
5. Review and accept suggestions that match your needs

## Tips & Tricks

### Organization Best Practices

#### Before You Start
1. **Back up your music library** - always have a copy!
2. **Export fresh XML** - ensure Rekordbox data is up-to-date
3. **Clean obvious issues first** - fix duplicates and missing tags
4. **Start small** - test with a subset before reorganizing everything

#### Folder Structure Ideas

**By Genre + BPM:**
```
/Electronic/House/120-125BPM/
/Electronic/House/125-130BPM/
/Electronic/Techno/130-135BPM/
/Electronic/DnB/170-175BPM/
```

**By Energy Level:**
```
/Warmup/  (90-110 BPM)
/Building/  (110-125 BPM)
/Peak/  (125-135 BPM)
/Energy/  (135+ BPM)
```

**By Playlist Function:**
```
/Opening Tracks/
/Transitions/
/Bangers/
/Closing Tracks/
```

### Workflow Suggestions

#### Weekly Maintenance
1. Export updated Rekordbox XML
2. Load into AI Organizer
3. Check for new duplicates or issues
4. Review tracks added since last session
5. Update folder suggestions

#### Before a Gig
1. Search for tracks in your set's BPM range
2. Use "Find Similar" to discover alternatives
3. Check for tracks in compatible keys
4. Build playlist from suggestions

#### Deep Dive Organization
1. Generate AI suggestions with 30-40 groups
2. Review each suggestion's characteristics
3. Merge similar clusters (e.g., two House_125 groups)
4. Rename folders to match your naming convention
5. Accept/reject to teach the AI

### Maximizing AI Learning

To help the AI learn your preferences faster:

1. **Use search frequently** - this teaches genre/BPM priorities
2. **Click similar tracks** - refines similarity algorithm
3. **Give feedback on suggestions** - accept/reject explicitly
4. **Be consistent** - organize in batches with similar logic

### Keyboard Shortcuts

While the app doesn't have formal shortcuts, you can:
- **Tab** through fields
- **Enter** to submit searches
- **Arrow keys** to navigate table
- **Ctrl+Click** for multi-select

## Troubleshooting

### Common Issues

#### "Failed to load library"
- **Cause**: Malformed XML or unsupported Rekordbox version
- **Fix**: Re-export XML from Rekordbox; ensure it's a Collection export, not a playlist

#### "AI initialization failed"
- **Cause**: Library has no tracks or missing required data
- **Fix**: Ensure library has tracks with at least some metadata (title, artist)

#### "No similar tracks found"
- **Cause**: Track has insufficient metadata or is completely unique
- **Fix**: Add more metadata (genre, BPM, key) or try a different track

#### "Suggestions are not relevant"
- **Cause**: AI hasn't learned your preferences yet
- **Fix**: Accept/reject more suggestions; use the app more to build history

#### Slow performance on large libraries
- **Cause**: Feature extraction is computationally intensive
- **Fix**: Be patient during initialization; subsequent operations are fast

#### UI freezing during AI operations
- **Cause**: Background thread stalled
- **Fix**: Restart app; ensure you have sufficient RAM (4GB+ recommended for large libraries)

### Error Messages

#### "Must fit() before extracting features"
- **Solution**: Click "Initialize AI" before using AI features

#### "Track X not found"
- **Solution**: Reload the library; possibly corrupted data

#### "Insufficient tracks for clustering"
- **Solution**: Reduce number of suggested folders or add more tracks to library

### Getting Help

If you encounter issues:
1. Check this guide's troubleshooting section
2. Review `ARCHITECTURE.md` for technical details
3. Check the logs (if implemented) in `app/data/`
4. Ensure your Python environment meets requirements

### Reporting Bugs

When reporting issues, include:
- Your Rekordbox version
- Library size (number of tracks)
- Python version (`python --version`)
- Error message or screenshot
- Steps to reproduce

## Advanced Usage

### Custom Feature Weights

For advanced users who want manual control:

```python
# In Python shell or script
from app.ai.similarity import SimilarityEngine

# Adjust weights
engine.update_weights({
    'bpm': 2.0,      # 2x importance to BPM matching
    'genre': 1.5,    # 1.5x importance to genre
    'key': 0.5,      # 0.5x importance to key
    'playlist': 0.8  # 0.8x importance to playlist overlap
})
```

### Exporting Data

To export usage statistics or learned weights:

```python
from app.ai.usage_tracking import UsageTracker

tracker = UsageTracker()
stats = tracker.get_statistics()
print(stats)

# Export common searches
searches = tracker.get_common_search_terms(limit=50)
with open('search_terms.txt', 'w') as f:
    for query, count in searches:
        f.write(f"{query}: {count}\n")
```

### Batch Processing

For power users with massive libraries:

```python
# Process library in chunks
extractor.fit()

for i in range(0, len(library.tracks), 1000):
    chunk = list(library.tracks.values())[i:i+1000]
    for track in chunk:
        extractor.extract_features(track)
    print(f"Processed {i+1000} tracks...")
```

---

**Enjoy organizing your music library with AI! 🎵🤖**

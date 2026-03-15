# Quick Start Guide

## Installation (5 minutes)

```bash
# 1. Navigate to project directory
cd rekordbox-ai-organizer

# 2. Create virtual environment
python -m venv venv

# 3. Activate virtual environment
# On macOS/Linux:
source venv/bin/activate
# On Windows:
venv\Scripts\activate

# 4. Install dependencies
pip install -r requirements.txt

# 5. Run the app
python -m app.main
```

## First Use (10 minutes)

### Step 1: Export from Rekordbox
1. Open Rekordbox
2. **File** → **Export Collection in XML format**
3. Save to Desktop (e.g., `rekordbox-library.xml`)

### Step 2: Load in AI Organizer
1. Click **Load XML**
2. Select your exported file
3. Wait for loading (~5-30 seconds)

### Step 3: Initialize AI
1. Click **Initialize AI**
2. Wait for processing (~10-60 seconds depending on library size)
3. When done, you'll see "AI ready!"

### Step 4: Explore!

#### Find Similar Tracks
1. **Library** tab → Select a track
2. Click **Find Similar**
3. View ranked similar tracks in sidebar

#### Get Folder Suggestions
1. **AI Suggestions** tab
2. Set number of groups (try 20)
3. Click **Generate Suggestions**
4. Browse and accept/reject suggestions

#### Check Library Health
1. **Issues & Insights** tab
2. Click **Detect Issues**
3. Review detected problems
4. Check library statistics

## Key Features at a Glance

| Feature | Tab | What It Does |
|---------|-----|--------------|
| **Search** | Library | Find tracks by any metadata |
| **Find Similar** | Library | Discover related tracks |
| **AI Suggestions** | AI Suggestions | Get smart folder groupings |
| **Issue Detection** | Issues & Insights | Find duplicates, missing data |
| **Library Stats** | Issues & Insights | View genre/BPM distribution |

## Tips for Success

1. **Clean your library first** - Fix obvious duplicates in Rekordbox before exporting
2. **Start small** - Test with 10-20 folder suggestions initially
3. **Give feedback** - Accept/reject suggestions to teach the AI
4. **Search often** - The AI learns from your search patterns
5. **Export regularly** - Update the XML weekly to keep data fresh

## What the AI Learns

The system tracks and learns from:
- ✅ Your search queries
- ✅ Which similar tracks you preview
- ✅ Which suggestions you accept/reject
- ✅ Which tracks you interact with most

Over time, it personalizes to **your** DJ style!

## Common Questions

**Q: Will this move my files?**
A: Not in this version - it only suggests and plans operations for safety.

**Q: How big can my library be?**
A: Tested with up to 20,000 tracks. Larger libraries work but take longer to initialize.

**Q: Does it work with Serato/Traktor?**
A: Currently only Rekordbox XML exports are supported.

**Q: Can I export the organized structure?**
A: You can export updated XML back to Rekordbox. File system organization coming in future versions.

**Q: Is my data private?**
A: Yes! Everything is stored locally on your machine. No cloud sync or data sharing.

## Next Steps

- Read the full [User Guide](USER_GUIDE.md) for detailed instructions
- Check [Architecture](ARCHITECTURE.md) for technical details
- Run tests: `python -m unittest discover tests`
- Customize feature weights (see USER_GUIDE.md → Advanced Usage)

## Getting Help

- Review troubleshooting in [USER_GUIDE.md](USER_GUIDE.md#troubleshooting)
- Check logs in `app/data/usage.db`
- Ensure dependencies are installed correctly

---

**Ready to organize your library intelligently? Let's go! 🚀**

"""
Library issues detection and insights.

Detects and reports problems in the music library:
- Duplicate tracks
- Inconsistent naming/tagging
- Hard-to-find tracks
- Missing metadata
"""
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from collections import defaultdict, Counter
from pathlib import Path
import Levenshtein

from ..core.models import Library, Track


@dataclass
class Issue:
    """Represents a detected library issue."""
    issue_type: str
    severity: str  # 'low', 'medium', 'high'
    title: str
    description: str
    affected_tracks: List[str]  # Track IDs
    suggested_fix: Optional[str] = None


class IssueDetector:
    """
    Detects various issues in the music library.
    """

    def __init__(self, library: Library):
        self.library = library

    def detect_all_issues(self) -> List[Issue]:
        """
        Run all issue detectors.

        Returns:
            List of detected issues
        """
        issues = []

        # Run all detection methods
        issues.extend(self.detect_duplicates())
        issues.extend(self.detect_inconsistent_genres())
        issues.extend(self.detect_inconsistent_artists())
        issues.extend(self.detect_missing_metadata())
        issues.extend(self.detect_naming_issues())

        # Sort by severity
        severity_order = {'high': 0, 'medium': 1, 'low': 2}
        issues.sort(key=lambda x: severity_order.get(x.severity, 3))

        return issues

    def detect_duplicates(self) -> List[Issue]:
        """
        Detect possible duplicate tracks.

        Looks for:
        - Identical file paths
        - Same artist + title with similar BPM/duration
        """
        issues = []

        # Group by file path
        path_groups = defaultdict(list)
        for track_id, track in self.library.tracks.items():
            if track.file_path:
                path_groups[track.file_path].append(track_id)

        # Find exact duplicates (same path)
        for path, track_ids in path_groups.items():
            if len(track_ids) > 1:
                issues.append(Issue(
                    issue_type='duplicate_path',
                    severity='high',
                    title=f'Duplicate file path: {Path(path).name}',
                    description=f'{len(track_ids)} tracks point to the same file',
                    affected_tracks=track_ids,
                    suggested_fix='Remove duplicate entries or verify file paths'
                ))

        # Find potential duplicates (same metadata)
        metadata_groups = defaultdict(list)
        for track_id, track in self.library.tracks.items():
            # Create key from artist + title
            if track.artist and track.title:
                key = (track.artist.lower().strip(), track.title.lower().strip())
                metadata_groups[key].append(track_id)

        for (artist, title), track_ids in metadata_groups.items():
            if len(track_ids) > 1:
                # Check if BPMs/durations are similar
                tracks = [self.library.get_track(tid) for tid in track_ids]
                bpms = [t.bpm for t in tracks if t.bpm]
                durations = [t.duration for t in tracks if t.duration]

                # If BPMs and durations are similar, likely duplicate
                if bpms and len(set(round(b) for b in bpms)) == 1:
                    issues.append(Issue(
                        issue_type='duplicate_metadata',
                        severity='medium',
                        title=f'Possible duplicate: {artist} - {title}',
                        description=f'{len(track_ids)} tracks with identical metadata',
                        affected_tracks=track_ids,
                        suggested_fix='Review and remove duplicates'
                    ))

        return issues

    def detect_inconsistent_genres(self) -> List[Issue]:
        """
        Detect inconsistent genre tagging.

        Finds genres that are likely the same but spelled differently.
        """
        issues = []

        # Get all unique genres
        genres = [t.genre for t in self.library.tracks.values() if t.genre]
        genre_counter = Counter(genres)

        # Find similar genres (fuzzy matching)
        genre_list = list(genre_counter.keys())
        similar_groups = []

        for i, genre1 in enumerate(genre_list):
            group = [genre1]
            for genre2 in genre_list[i+1:]:
                # Use Levenshtein distance for fuzzy matching
                distance = Levenshtein.distance(genre1.lower(), genre2.lower())
                max_len = max(len(genre1), len(genre2))

                # If distance is small relative to length, consider similar
                if max_len > 0 and distance / max_len < 0.3:
                    group.append(genre2)

            if len(group) > 1:
                similar_groups.append(group)

        # Create issues for each group
        for group in similar_groups:
            # Get tracks for each genre in group
            all_track_ids = []
            for genre in group:
                track_ids = [tid for tid, t in self.library.tracks.items()
                           if t.genre == genre]
                all_track_ids.extend(track_ids)

            # Suggest most common variant as standard
            most_common = max(group, key=lambda g: genre_counter[g])

            issues.append(Issue(
                issue_type='inconsistent_genre',
                severity='low',
                title=f'Inconsistent genre naming: {", ".join(group)}',
                description=f'Multiple similar genre tags detected',
                affected_tracks=all_track_ids,
                suggested_fix=f'Standardize to: {most_common}'
            ))

        return issues

    def detect_inconsistent_artists(self) -> List[Issue]:
        """
        Detect inconsistent artist naming.

        Finds artist names that are likely the same but spelled differently.
        """
        issues = []

        # Get all artists
        artists = [t.artist for t in self.library.tracks.values() if t.artist]
        artist_counter = Counter(artists)

        # Find similar artists
        artist_list = list(artist_counter.keys())
        similar_groups = []

        for i, artist1 in enumerate(artist_list):
            group = [artist1]
            for artist2 in artist_list[i+1:]:
                distance = Levenshtein.distance(artist1.lower(), artist2.lower())
                max_len = max(len(artist1), len(artist2))

                # Stricter threshold for artists (20%)
                if max_len > 0 and distance / max_len < 0.2:
                    group.append(artist2)

            if len(group) > 1:
                similar_groups.append(group)

        # Create issues
        for group in similar_groups:
            all_track_ids = []
            for artist in group:
                track_ids = [tid for tid, t in self.library.tracks.items()
                           if t.artist == artist]
                all_track_ids.extend(track_ids)

            most_common = max(group, key=lambda a: artist_counter[a])

            issues.append(Issue(
                issue_type='inconsistent_artist',
                severity='medium',
                title=f'Inconsistent artist naming: {", ".join(group)}',
                description=f'Artist name appears in multiple forms',
                affected_tracks=all_track_ids,
                suggested_fix=f'Standardize to: {most_common}'
            ))

        return issues

    def detect_missing_metadata(self) -> List[Issue]:
        """
        Detect tracks with missing important metadata.
        """
        issues = []

        # Tracks missing BPM
        missing_bpm = [tid for tid, t in self.library.tracks.items()
                      if not t.bpm]

        if missing_bpm:
            issues.append(Issue(
                issue_type='missing_bpm',
                severity='low',
                title=f'{len(missing_bpm)} tracks missing BPM',
                description='BPM is useful for DJ mixing and organization',
                affected_tracks=missing_bpm,
                suggested_fix='Analyze tracks to detect BPM'
            ))

        # Tracks missing genre
        missing_genre = [tid for tid, t in self.library.tracks.items()
                        if not t.genre]

        if missing_genre:
            issues.append(Issue(
                issue_type='missing_genre',
                severity='medium',
                title=f'{len(missing_genre)} tracks missing genre',
                description='Genre tags help with organization and discovery',
                affected_tracks=missing_genre,
                suggested_fix='Add genre tags manually or use auto-tagging'
            ))

        # Tracks missing key
        missing_key = [tid for tid, t in self.library.tracks.items()
                      if not t.key]

        if missing_key and len(missing_key) > len(self.library.tracks) * 0.5:
            # Only report if > 50% missing (many libraries don't have keys)
            issues.append(Issue(
                issue_type='missing_key',
                severity='low',
                title=f'{len(missing_key)} tracks missing musical key',
                description='Keys enable harmonic mixing',
                affected_tracks=missing_key,
                suggested_fix='Analyze tracks for key detection'
            ))

        return issues

    def detect_naming_issues(self) -> List[Issue]:
        """
        Detect problematic file/folder naming.
        """
        issues = []

        # Tracks with very long file paths
        long_paths = []
        for track_id, track in self.library.tracks.items():
            if track.file_path and len(track.file_path) > 200:
                long_paths.append(track_id)

        if long_paths:
            issues.append(Issue(
                issue_type='long_paths',
                severity='low',
                title=f'{len(long_paths)} tracks with very long file paths',
                description='Long paths can cause issues on some systems',
                affected_tracks=long_paths,
                suggested_fix='Consider reorganizing with shorter folder structure'
            ))

        # Tracks with special characters that might cause issues
        problematic_chars = ['<', '>', ':', '"', '|', '?', '*']
        problematic_paths = []

        for track_id, track in self.library.tracks.items():
            if track.file_path:
                filename = Path(track.file_path).name
                if any(char in filename for char in problematic_chars):
                    problematic_paths.append(track_id)

        if problematic_paths:
            issues.append(Issue(
                issue_type='problematic_filenames',
                severity='medium',
                title=f'{len(problematic_paths)} tracks with problematic filenames',
                description='Filenames contain characters that may cause issues',
                affected_tracks=problematic_paths,
                suggested_fix='Rename files to use only safe characters'
            ))

        return issues


class SearchabilityAnalyzer:
    """
    Analyzes how searchable tracks are and suggests improvements.
    """

    def __init__(self, library: Library, usage_tracker=None):
        self.library = library
        self.usage_tracker = usage_tracker

    def analyze_searchability(self) -> List[Issue]:
        """
        Analyze which tracks are hard to find via search.

        If usage_tracker is available, uses search history to identify
        tracks that are searched for but have poor metadata.

        Returns:
            List of searchability issues
        """
        issues = []

        if self.usage_tracker:
            # Get common search terms
            common_searches = self.usage_tracker.get_common_search_terms(limit=50)

            # For each search term, check if there are tracks that should match
            # but don't have the term in their metadata
            hard_to_find = self._find_hard_to_search_tracks(common_searches)

            if hard_to_find:
                for query, track_ids in hard_to_find.items():
                    issues.append(Issue(
                        issue_type='hard_to_search',
                        severity='medium',
                        title=f'Tracks hard to find with search: "{query}"',
                        description=f'{len(track_ids)} tracks don\'t contain search terms in metadata',
                        affected_tracks=track_ids,
                        suggested_fix=f'Add "{query}" to filename, genre, or comments'
                    ))

        return issues

    def _find_hard_to_search_tracks(self, search_terms: List[Tuple[str, int]]) -> Dict[str, List[str]]:
        """
        Find tracks that users search for but are hard to find.

        Args:
            search_terms: List of (query, count) tuples

        Returns:
            Dict mapping query -> list of problematic track IDs
        """
        hard_to_find = {}

        for query, count in search_terms:
            query_lower = query.lower()

            # Find tracks that match the search (current behavior)
            matching_tracks = self.library.search_tracks(query)

            if not matching_tracks:
                continue

            # Check if these tracks actually contain the search term
            # in their easily searchable metadata
            for track in matching_tracks:
                searchable_text = f"{track.title} {track.artist} {track.genre}".lower()
                filename = Path(track.file_path).name.lower() if track.file_path else ""

                # If query is NOT in the obvious places, it's hard to find
                if query_lower not in searchable_text and query_lower not in filename:
                    if query not in hard_to_find:
                        hard_to_find[query] = []
                    hard_to_find[query].append(track.track_id)

        return hard_to_find


class InsightGenerator:
    """
    Generates insights and statistics about the library.
    """

    def __init__(self, library: Library):
        self.library = library

    def generate_insights(self) -> Dict[str, any]:
        """
        Generate interesting insights about the library.

        Returns:
            Dict with various insights
        """
        insights = {}

        # Genre distribution
        genres = [t.genre for t in self.library.tracks.values() if t.genre]
        genre_dist = Counter(genres).most_common(10)
        insights['top_genres'] = genre_dist

        # BPM distribution
        bpms = [t.bpm for t in self.library.tracks.values() if t.bpm]
        if bpms:
            import numpy as np
            insights['bpm_stats'] = {
                'min': min(bpms),
                'max': max(bpms),
                'median': np.median(bpms),
                'mean': np.mean(bpms),
                'std': np.std(bpms)
            }

            # BPM ranges
            ranges = {
                'slow (<100)': len([b for b in bpms if b < 100]),
                'medium (100-130)': len([b for b in bpms if 100 <= b < 130]),
                'fast (130-150)': len([b for b in bpms if 130 <= b < 150]),
                'very fast (150+)': len([b for b in bpms if b >= 150])
            }
            insights['bpm_ranges'] = ranges

        # Top artists
        artists = [t.artist for t in self.library.tracks.values() if t.artist]
        artist_dist = Counter(artists).most_common(10)
        insights['top_artists'] = artist_dist

        # Rating distribution
        ratings = [t.rating for t in self.library.tracks.values()]
        rating_dist = Counter(ratings)
        insights['rating_distribution'] = dict(rating_dist)

        # Key distribution
        keys = [t.key for t in self.library.tracks.values() if t.key]
        if keys:
            key_dist = Counter(keys).most_common(10)
            insights['top_keys'] = key_dist

        # Playlist statistics
        insights['playlist_count'] = len(self.library.playlists)
        playlist_sizes = [len(p.track_ids) for p in self.library.playlists.values()]
        if playlist_sizes:
            import numpy as np
            insights['playlist_stats'] = {
                'avg_size': np.mean(playlist_sizes),
                'largest': max(playlist_sizes)
            }

        # File organization
        all_folders = set()
        for track in self.library.tracks.values():
            if track.file_path:
                folder = str(Path(track.file_path).parent)
                all_folders.add(folder)

        insights['total_folders'] = len(all_folders)
        insights['avg_tracks_per_folder'] = len(self.library.tracks) / len(all_folders) if all_folders else 0

        return insights

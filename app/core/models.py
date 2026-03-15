"""
Core data models for Rekordbox library management.
"""
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from pathlib import Path
import numpy as np


@dataclass
class Track:
    """
    Represents a single track in the Rekordbox library.

    Attributes:
        track_id: Unique identifier from Rekordbox
        title: Track title
        artist: Artist name
        album: Album name
        genre: Genre tag
        bpm: Beats per minute
        key: Musical key (e.g. "7A", "Cm", etc.)
        rating: User rating (0-5)
        play_count: Number of plays
        last_played: Last play timestamp (ISO format string)
        file_path: Absolute path to audio file
        playlists: List of playlist IDs this track belongs to
        duration: Track duration in seconds
        bitrate: Audio bitrate
        comment: User comment/notes

        # Computed features (populated by feature extraction)
        features: Numeric feature vector for ML
        embedding: Learned embedding vector

        # Metadata
        metadata: Additional metadata from XML
    """
    track_id: str
    title: str
    artist: str
    album: str = ""
    genre: str = ""
    bpm: Optional[float] = None
    key: Optional[str] = None
    rating: int = 0
    play_count: int = 0
    last_played: Optional[str] = None
    file_path: str = ""
    playlists: List[str] = field(default_factory=list)
    duration: Optional[float] = None
    bitrate: Optional[int] = None
    comment: str = ""

    # ML features
    features: Optional[np.ndarray] = None
    embedding: Optional[np.ndarray] = None

    # Additional metadata
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        """Ensure playlists is always a list."""
        if self.playlists is None:
            self.playlists = []

    def get_folder_path(self) -> Path:
        """Get the folder containing this track."""
        return Path(self.file_path).parent if self.file_path else Path()

    def get_filename(self) -> str:
        """Get the filename of this track."""
        return Path(self.file_path).name if self.file_path else ""

    def to_dict(self) -> Dict[str, Any]:
        """Convert track to dictionary (for serialization)."""
        return {
            'track_id': self.track_id,
            'title': self.title,
            'artist': self.artist,
            'album': self.album,
            'genre': self.genre,
            'bpm': self.bpm,
            'key': self.key,
            'rating': self.rating,
            'play_count': self.play_count,
            'last_played': self.last_played,
            'file_path': self.file_path,
            'playlists': self.playlists,
            'duration': self.duration,
            'bitrate': self.bitrate,
            'comment': self.comment,
            'metadata': self.metadata
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Track':
        """Create track from dictionary."""
        return cls(**{k: v for k, v in data.items()
                     if k not in ['features', 'embedding']})


@dataclass
class Playlist:
    """Represents a Rekordbox playlist."""
    playlist_id: str
    name: str
    parent_id: Optional[str] = None
    track_ids: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Library:
    """
    Represents the complete Rekordbox library.

    Attributes:
        tracks: Dictionary mapping track_id -> Track
        playlists: Dictionary mapping playlist_id -> Playlist
        metadata: Library-level metadata from XML
    """
    tracks: Dict[str, Track] = field(default_factory=dict)
    playlists: Dict[str, Playlist] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def add_track(self, track: Track):
        """Add a track to the library."""
        self.tracks[track.track_id] = track

    def get_track(self, track_id: str) -> Optional[Track]:
        """Get a track by ID."""
        return self.tracks.get(track_id)

    def add_playlist(self, playlist: Playlist):
        """Add a playlist to the library."""
        self.playlists[playlist.playlist_id] = playlist

    def get_playlist(self, playlist_id: str) -> Optional[Playlist]:
        """Get a playlist by ID."""
        return self.playlists.get(playlist_id)

    def get_all_tracks(self) -> List[Track]:
        """Get all tracks as a list."""
        return list(self.tracks.values())

    def get_tracks_in_playlist(self, playlist_id: str) -> List[Track]:
        """Get all tracks in a specific playlist."""
        playlist = self.get_playlist(playlist_id)
        if not playlist:
            return []
        return [self.tracks[tid] for tid in playlist.track_ids
                if tid in self.tracks]

    def search_tracks(self, query: str) -> List[Track]:
        """
        Simple text search across track metadata.

        Args:
            query: Search string

        Returns:
            List of matching tracks
        """
        query_lower = query.lower()
        results = []

        for track in self.tracks.values():
            searchable = f"{track.title} {track.artist} {track.album} {track.genre}".lower()
            if query_lower in searchable:
                results.append(track)

        return results

    def get_statistics(self) -> Dict[str, Any]:
        """Get library statistics."""
        return {
            'total_tracks': len(self.tracks),
            'total_playlists': len(self.playlists),
            'total_genres': len(set(t.genre for t in self.tracks.values() if t.genre)),
            'total_artists': len(set(t.artist for t in self.tracks.values() if t.artist)),
            'avg_bpm': np.mean([t.bpm for t in self.tracks.values() if t.bpm]),
            'total_duration_hours': sum(t.duration or 0 for t in self.tracks.values()) / 3600,
        }

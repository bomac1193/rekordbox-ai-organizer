"""
Qt table models for displaying library data.
"""
from PyQt6.QtCore import Qt, QAbstractTableModel, QModelIndex, QVariant
from PyQt6.QtGui import QColor
from typing import List, Optional

from ..core.models import Track


class TrackTableModel(QAbstractTableModel):
    """
    Table model for displaying tracks in a QTableView.
    """

    # Column definitions
    COLUMNS = [
        ('Title', 'title'),
        ('Artist', 'artist'),
        ('Album', 'album'),
        ('Genre', 'genre'),
        ('BPM', 'bpm'),
        ('Key', 'key'),
        ('Rating', 'rating'),
        ('Plays', 'play_count'),
        ('File Path', 'file_path'),
    ]

    def __init__(self, tracks: Optional[List[Track]] = None):
        super().__init__()
        self.tracks = tracks or []
        self.highlighted_track_ids = set()  # For highlighting similar tracks

    def set_tracks(self, tracks: List[Track]):
        """Update the tracks displayed in the table."""
        self.beginResetModel()
        self.tracks = tracks
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        """Return number of rows."""
        return len(self.tracks)

    def columnCount(self, parent=QModelIndex()):
        """Return number of columns."""
        return len(self.COLUMNS)

    def data(self, index: QModelIndex, role=Qt.ItemDataRole.DisplayRole):
        """Return data for a cell."""
        if not index.isValid():
            return QVariant()

        row = index.row()
        col = index.column()

        if row >= len(self.tracks) or col >= len(self.COLUMNS):
            return QVariant()

        track = self.tracks[row]
        _, attr_name = self.COLUMNS[col]

        # Display role - show text
        if role == Qt.ItemDataRole.DisplayRole:
            value = getattr(track, attr_name, '')

            # Format specific columns
            if attr_name == 'bpm' and value:
                return f"{value:.1f}"
            elif attr_name == 'rating':
                return '★' * value if value else ''
            elif attr_name == 'file_path' and value:
                # Show just filename for brevity
                from pathlib import Path
                return Path(value).name

            return str(value) if value else ''

        # Tooltip role - show full file path
        elif role == Qt.ItemDataRole.ToolTipRole:
            if attr_name == 'file_path':
                return track.file_path
            return None

        # Background role - highlight certain rows
        elif role == Qt.ItemDataRole.BackgroundRole:
            if track.track_id in self.highlighted_track_ids:
                return QColor(255, 255, 200)  # Light yellow

        return QVariant()

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        """Return header data."""
        if role == Qt.ItemDataRole.DisplayRole:
            if orientation == Qt.Orientation.Horizontal:
                if section < len(self.COLUMNS):
                    return self.COLUMNS[section][0]
            else:
                return str(section + 1)

        return QVariant()

    def get_track(self, row: int) -> Optional[Track]:
        """Get track at a specific row."""
        if 0 <= row < len(self.tracks):
            return self.tracks[row]
        return None

    def get_selected_tracks(self, selected_rows: List[int]) -> List[Track]:
        """Get tracks for selected rows."""
        return [self.tracks[row] for row in selected_rows
                if 0 <= row < len(self.tracks)]

    def highlight_tracks(self, track_ids: List[str]):
        """Highlight specific tracks in the table."""
        self.highlighted_track_ids = set(track_ids)
        self.layoutChanged.emit()

    def clear_highlights(self):
        """Clear all highlights."""
        self.highlighted_track_ids.clear()
        self.layoutChanged.emit()

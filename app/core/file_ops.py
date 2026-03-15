"""
File operations for organizing music library.

Handles moving, renaming, and organizing audio files.
"""
import shutil
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass

from .models import Library, Track


@dataclass
class FileOperation:
    """Represents a planned file operation."""
    track_id: str
    old_path: str
    new_path: str
    operation_type: str  # 'move', 'rename', 'copy'

    def preview_string(self) -> str:
        """Get a human-readable preview of this operation."""
        return f"{self.operation_type.upper()}: {self.old_path}\n  -> {self.new_path}"


class FileOrganizer:
    """
    Handles file operations for organizing music library.
    """

    def __init__(self, library: Library):
        self.library = library
        self.pending_operations: List[FileOperation] = []
        self.operation_history: List[FileOperation] = []

    def plan_operation(self, track_id: str, new_path: str,
                      operation_type: str = 'move') -> FileOperation:
        """
        Plan a file operation without executing it.

        Args:
            track_id: Track ID
            new_path: New file path
            operation_type: Type of operation ('move', 'rename', 'copy')

        Returns:
            FileOperation object
        """
        track = self.library.get_track(track_id)
        if not track:
            raise ValueError(f"Track {track_id} not found")

        operation = FileOperation(
            track_id=track_id,
            old_path=track.file_path,
            new_path=new_path,
            operation_type=operation_type
        )

        self.pending_operations.append(operation)
        return operation

    def plan_batch_move(self, track_ids: List[str], target_folder: str,
                       preserve_filenames: bool = True) -> List[FileOperation]:
        """
        Plan moving multiple tracks to a target folder.

        Args:
            track_ids: List of track IDs to move
            target_folder: Target folder path
            preserve_filenames: If True, keep original filenames

        Returns:
            List of planned operations
        """
        operations = []
        target_path = Path(target_folder)

        for track_id in track_ids:
            track = self.library.get_track(track_id)
            if not track:
                continue

            if preserve_filenames:
                filename = Path(track.file_path).name
            else:
                # Generate new filename from metadata
                filename = self._generate_filename(track)

            new_path = str(target_path / filename)
            op = self.plan_operation(track_id, new_path, 'move')
            operations.append(op)

        return operations

    def plan_folder_structure(self, groupings: Dict[str, List[str]],
                            base_path: str) -> List[FileOperation]:
        """
        Plan organizing tracks into folder structure.

        Args:
            groupings: Dict mapping folder_name -> list of track_ids
            base_path: Base path for the folder structure

        Returns:
            List of planned operations
        """
        operations = []
        base = Path(base_path)

        for folder_name, track_ids in groupings.items():
            target_folder = base / folder_name
            ops = self.plan_batch_move(track_ids, str(target_folder))
            operations.extend(ops)

        return operations

    def preview_operations(self) -> str:
        """Get a preview of all pending operations."""
        if not self.pending_operations:
            return "No pending operations."

        lines = [f"Pending operations ({len(self.pending_operations)}):"]
        for i, op in enumerate(self.pending_operations, 1):
            lines.append(f"\n{i}. {op.preview_string()}")

        return "\n".join(lines)

    def execute_operations(self, dry_run: bool = False) -> Tuple[int, List[str]]:
        """
        Execute all pending operations.

        Args:
            dry_run: If True, don't actually move files

        Returns:
            Tuple of (success_count, list of error messages)
        """
        success_count = 0
        errors = []

        for op in self.pending_operations:
            try:
                if not dry_run:
                    self._execute_operation(op)

                # Update track path in library
                track = self.library.get_track(op.track_id)
                if track:
                    track.file_path = op.new_path

                self.operation_history.append(op)
                success_count += 1

            except Exception as e:
                errors.append(f"Error processing {op.old_path}: {str(e)}")

        # Clear pending operations
        self.pending_operations.clear()

        return success_count, errors

    def _execute_operation(self, operation: FileOperation):
        """
        Execute a single file operation.

        Args:
            operation: FileOperation to execute

        Raises:
            FileNotFoundError: If source file doesn't exist
            FileExistsError: If destination already exists
        """
        old_path = Path(operation.old_path)
        new_path = Path(operation.new_path)

        # Validate source exists
        if not old_path.exists():
            raise FileNotFoundError(f"Source file not found: {old_path}")

        # Create target directory if needed
        new_path.parent.mkdir(parents=True, exist_ok=True)

        # Check if destination exists
        if new_path.exists():
            raise FileExistsError(f"Destination already exists: {new_path}")

        # Execute operation
        if operation.operation_type == 'move':
            shutil.move(str(old_path), str(new_path))
        elif operation.operation_type == 'copy':
            shutil.copy2(str(old_path), str(new_path))
        elif operation.operation_type == 'rename':
            old_path.rename(new_path)
        else:
            raise ValueError(f"Unknown operation type: {operation.operation_type}")

    def clear_pending(self):
        """Clear all pending operations."""
        self.pending_operations.clear()

    def _generate_filename(self, track: Track) -> str:
        """
        Generate a clean filename from track metadata.

        Format: Artist - Title.ext

        Args:
            track: Track to generate filename for

        Returns:
            Generated filename
        """
        # Get file extension
        ext = Path(track.file_path).suffix

        # Clean metadata
        artist = self._sanitize_filename(track.artist or "Unknown")
        title = self._sanitize_filename(track.title or "Untitled")

        return f"{artist} - {title}{ext}"

    @staticmethod
    def _sanitize_filename(s: str) -> str:
        """
        Sanitize a string for use in filenames.

        Args:
            s: String to sanitize

        Returns:
            Sanitized string
        """
        # Remove/replace invalid characters
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            s = s.replace(char, '_')

        # Trim and limit length
        s = s.strip()
        if len(s) > 100:
            s = s[:100]

        return s


class TemplateOrganizer:
    """
    Organizes files based on template patterns.

    Template syntax:
    - {artist} - Artist name
    - {title} - Track title
    - {album} - Album name
    - {genre} - Genre
    - {bpm} - BPM (rounded)
    - {key} - Musical key
    - {year} - Year (from metadata)

    Example: "{genre}/{bpm}BPM/{artist} - {title}"
    """

    def __init__(self, library: Library):
        self.library = library

    def apply_template(self, track: Track, template: str, base_path: str) -> str:
        """
        Apply template to generate new file path.

        Args:
            track: Track to organize
            template: Template string
            base_path: Base directory path

        Returns:
            New file path
        """
        # Get file extension
        ext = Path(track.file_path).suffix

        # Build replacement dict
        replacements = {
            'artist': track.artist or 'Unknown',
            'title': track.title or 'Untitled',
            'album': track.album or 'Unknown Album',
            'genre': track.genre or 'Unknown',
            'bpm': str(int(track.bpm)) if track.bpm else '000',
            'key': track.key or 'Unknown',
            'year': track.metadata.get('Year', 'Unknown'),
        }

        # Sanitize all values
        replacements = {k: FileOrganizer._sanitize_filename(v)
                       for k, v in replacements.items()}

        # Apply template
        path_str = template.format(**replacements)

        # Combine with base path and add extension
        full_path = Path(base_path) / path_str
        return str(full_path.parent / (full_path.name + ext))

    def preview_template(self, template: str, base_path: str,
                        sample_size: int = 5) -> List[Tuple[str, str]]:
        """
        Preview what template would generate for sample tracks.

        Args:
            template: Template string
            base_path: Base directory
            sample_size: Number of sample tracks

        Returns:
            List of (original_path, new_path) tuples
        """
        previews = []
        tracks = list(self.library.tracks.values())[:sample_size]

        for track in tracks:
            new_path = self.apply_template(track, template, base_path)
            previews.append((track.file_path, new_path))

        return previews

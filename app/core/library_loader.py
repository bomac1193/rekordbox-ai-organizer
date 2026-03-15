"""
Rekordbox XML library loader.

Parses Rekordbox XML export files and builds the Library data structure.
"""
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Optional
import urllib.parse

from .models import Library, Track, Playlist


class RekordboxXMLLoader:
    """
    Loads Rekordbox library data from XML export.

    Rekordbox XML structure (typical):
    <DJ_PLAYLISTS Version="1.0.0">
        <PRODUCT Name="rekordbox" Version="6.x" Company="Pioneer"/>
        <COLLECTION Entries="1234">
            <TRACK TrackID="1" Name="Title" Artist="Artist" .../>
            ...
        </COLLECTION>
        <PLAYLISTS>
            <NODE Type="0" Name="ROOT" Count="X">
                <NODE Type="1" Name="PlaylistName" KeyType="0" Entries="Y">
                    <TRACK Key="123"/>
                    ...
                </NODE>
            </NODE>
        </PLAYLISTS>
    </DJ_PLAYLISTS>
    """

    def __init__(self):
        self.library = Library()

    def load_from_file(self, xml_path: str) -> Library:
        """
        Load Rekordbox library from XML file.

        Args:
            xml_path: Path to Rekordbox XML export

        Returns:
            Loaded Library object

        Raises:
            FileNotFoundError: If XML file doesn't exist
            ET.ParseError: If XML is malformed
        """
        xml_path = Path(xml_path)
        if not xml_path.exists():
            raise FileNotFoundError(f"XML file not found: {xml_path}")

        tree = ET.parse(xml_path)
        root = tree.getroot()

        # Extract product info
        product = root.find('PRODUCT')
        if product is not None:
            self.library.metadata['product'] = product.attrib

        # Parse collection (tracks)
        collection = root.find('COLLECTION')
        if collection is not None:
            self._parse_collection(collection)

        # Parse playlists
        playlists_root = root.find('PLAYLISTS')
        if playlists_root is not None:
            self._parse_playlists(playlists_root)

        # Link playlist IDs to tracks
        self._link_playlists_to_tracks()

        return self.library

    def _parse_collection(self, collection_elem: ET.Element):
        """Parse the COLLECTION element containing all tracks."""
        for track_elem in collection_elem.findall('TRACK'):
            track = self._parse_track(track_elem)
            if track:
                self.library.add_track(track)

    def _parse_track(self, track_elem: ET.Element) -> Optional[Track]:
        """
        Parse a single TRACK element.

        Common attributes:
        - TrackID: Unique ID
        - Name: Title
        - Artist: Artist name
        - Album: Album name
        - Genre: Genre
        - Kind: File type
        - Size: File size
        - TotalTime: Duration in seconds
        - DiscNumber: Disc number
        - TrackNumber: Track number
        - Year: Release year
        - AverageBpm: BPM (can be float)
        - DateAdded: Date added to library
        - BitRate: Bitrate in kbps
        - SampleRate: Sample rate in Hz
        - Comments: User comments
        - PlayCount: Number of plays
        - Rating: Rating (0-5, stored as 0-255 in XML)
        - Location: File path (URL-encoded)
        - Tonality: Musical key
        - LastPlayed: Last played timestamp
        """
        attrib = track_elem.attrib

        # Required fields
        track_id = attrib.get('TrackID')
        if not track_id:
            return None

        # Decode file location (usually URL-encoded)
        location = attrib.get('Location', '')
        if location:
            # Remove file:// prefix if present
            if location.startswith('file://localhost'):
                location = location[16:]
            elif location.startswith('file://'):
                location = location[7:]
            # URL decode
            location = urllib.parse.unquote(location)

        # Parse BPM (can be float or missing)
        bpm = None
        bpm_str = attrib.get('AverageBpm', '') or attrib.get('Tempo', '')
        if bpm_str:
            try:
                bpm = float(bpm_str)
            except ValueError:
                pass

        # Parse rating (stored as 0-255 in XML, convert to 0-5)
        rating_str = attrib.get('Rating', '0')
        try:
            rating = int(rating_str) // 51  # 255 / 5 = 51
        except ValueError:
            rating = 0

        # Parse duration
        duration = None
        duration_str = attrib.get('TotalTime')
        if duration_str:
            try:
                duration = float(duration_str)
            except ValueError:
                pass

        # Parse play count
        play_count = 0
        play_count_str = attrib.get('PlayCount', '0')
        try:
            play_count = int(play_count_str)
        except ValueError:
            pass

        # Parse bitrate
        bitrate = None
        bitrate_str = attrib.get('BitRate')
        if bitrate_str:
            try:
                bitrate = int(bitrate_str)
            except ValueError:
                pass

        track = Track(
            track_id=track_id,
            title=attrib.get('Name', ''),
            artist=attrib.get('Artist', ''),
            album=attrib.get('Album', ''),
            genre=attrib.get('Genre', ''),
            bpm=bpm,
            key=attrib.get('Tonality', attrib.get('Key', '')),
            rating=rating,
            play_count=play_count,
            last_played=attrib.get('LastPlayed'),
            file_path=location,
            duration=duration,
            bitrate=bitrate,
            comment=attrib.get('Comments', ''),
            metadata={k: v for k, v in attrib.items()}  # Store all attributes
        )

        return track

    def _parse_playlists(self, playlists_elem: ET.Element):
        """Parse the PLAYLISTS tree structure."""
        # Find ROOT node
        root_node = playlists_elem.find(".//NODE[@Type='0'][@Name='ROOT']")
        if root_node is None:
            return

        # Recursively parse playlist nodes
        self._parse_playlist_node(root_node, parent_id=None)

    def _parse_playlist_node(self, node: ET.Element, parent_id: Optional[str]):
        """
        Recursively parse playlist nodes.

        Type="0" = Folder
        Type="1" = Playlist
        """
        node_type = node.get('Type')
        node_name = node.get('Name', 'Unnamed')

        # Generate unique playlist ID
        playlist_id = f"{parent_id}_{node_name}" if parent_id else node_name

        if node_type == '1':  # Actual playlist
            # Extract track IDs
            track_ids = []
            for track_elem in node.findall('TRACK'):
                track_key = track_elem.get('Key')
                if track_key:
                    track_ids.append(track_key)

            playlist = Playlist(
                playlist_id=playlist_id,
                name=node_name,
                parent_id=parent_id,
                track_ids=track_ids,
                metadata=dict(node.attrib)
            )
            self.library.add_playlist(playlist)

        # Recursively process child nodes
        for child_node in node.findall('NODE'):
            self._parse_playlist_node(child_node, parent_id=playlist_id)

    def _link_playlists_to_tracks(self):
        """
        Update each track with the list of playlists it belongs to.
        """
        for playlist_id, playlist in self.library.playlists.items():
            for track_id in playlist.track_ids:
                track = self.library.get_track(track_id)
                if track and playlist_id not in track.playlists:
                    track.playlists.append(playlist_id)


def save_library_to_xml(library: Library, output_path: str):
    """
    Save library back to Rekordbox XML format.

    This creates a new XML file with updated file paths and metadata.

    Args:
        library: Library to save
        output_path: Output XML file path
    """
    # Create root element
    root = ET.Element('DJ_PLAYLISTS', Version='1.0.0')

    # Add product info
    product_data = library.metadata.get('product', {
        'Name': 'rekordbox',
        'Version': '6.0.0',
        'Company': 'Pioneer'
    })
    ET.SubElement(root, 'PRODUCT', **product_data)

    # Create COLLECTION
    collection = ET.SubElement(root, 'COLLECTION', Entries=str(len(library.tracks)))

    for track in library.tracks.values():
        # Encode file location
        location = track.file_path
        if location and not location.startswith('file://'):
            location = 'file://localhost' + urllib.parse.quote(location)

        # Convert rating back to 0-255 scale
        rating_255 = track.rating * 51

        track_attrib = {
            'TrackID': track.track_id,
            'Name': track.title,
            'Artist': track.artist,
            'Album': track.album,
            'Genre': track.genre,
            'Location': location,
            'Rating': str(rating_255),
            'PlayCount': str(track.play_count),
        }

        # Add optional fields
        if track.bpm is not None:
            track_attrib['AverageBpm'] = str(track.bpm)
        if track.key:
            track_attrib['Tonality'] = track.key
        if track.duration is not None:
            track_attrib['TotalTime'] = str(track.duration)
        if track.bitrate is not None:
            track_attrib['BitRate'] = str(track.bitrate)
        if track.last_played:
            track_attrib['LastPlayed'] = track.last_played
        if track.comment:
            track_attrib['Comments'] = track.comment

        # Merge with original metadata (preserves fields we didn't parse)
        if track.metadata:
            track_attrib.update({k: v for k, v in track.metadata.items()
                               if k not in track_attrib})

        ET.SubElement(collection, 'TRACK', **track_attrib)

    # Create PLAYLISTS (simplified - just create ROOT with all playlists)
    playlists_root = ET.SubElement(root, 'PLAYLISTS')
    root_node = ET.SubElement(playlists_root, 'NODE',
                             Type='0', Name='ROOT',
                             Count=str(len(library.playlists)))

    for playlist in library.playlists.values():
        playlist_node = ET.SubElement(root_node, 'NODE',
                                     Type='1',
                                     Name=playlist.name,
                                     KeyType='0',
                                     Entries=str(len(playlist.track_ids)))

        for track_id in playlist.track_ids:
            ET.SubElement(playlist_node, 'TRACK', Key=track_id)

    # Write to file with pretty formatting
    tree = ET.ElementTree(root)
    ET.indent(tree, space='  ')  # Python 3.9+
    tree.write(output_path, encoding='utf-8', xml_declaration=True)

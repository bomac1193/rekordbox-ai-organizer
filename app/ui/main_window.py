"""
Main application window for Rekordbox AI Organizer.
"""
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QTableView,
    QPushButton, QLabel, QLineEdit, QTabWidget, QTextEdit,
    QListWidget, QListWidgetItem, QSplitter, QMessageBox,
    QFileDialog, QSpinBox, QProgressBar, QGroupBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from pathlib import Path

from ..core.models import Library
from ..core.library_loader import RekordboxXMLLoader, save_library_to_xml
from ..core.file_ops import FileOrganizer
from ..ai.feature_extraction import FeatureExtractor
from ..ai.similarity import SimilarityEngine
from ..ai.recommendations import RecommendationEngine
from ..ai.usage_tracking import UsageTracker, PreferenceLearner
from ..ai.issues import IssueDetector, InsightGenerator
from .models import TrackTableModel


class AIProcessingThread(QThread):
    """Background thread for AI processing."""
    progress = pyqtSignal(str)
    finished = pyqtSignal()

    def __init__(self, library, feature_extractor, similarity_engine):
        super().__init__()
        self.library = library
        self.feature_extractor = feature_extractor
        self.similarity_engine = similarity_engine

    def run(self):
        """Run AI processing."""
        try:
            self.progress.emit("Fitting feature extractor...")
            self.feature_extractor.fit()

            self.progress.emit("Extracting features...")
            self.feature_extractor.extract_all_features()

            self.progress.emit("Building similarity matrix...")
            self.similarity_engine.build_feature_matrix()

            self.progress.emit("AI processing complete!")
            self.finished.emit()
        except Exception as e:
            self.progress.emit(f"Error: {str(e)}")


class MainWindow(QMainWindow):
    """
    Main application window.
    """

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Rekordbox AI Organizer")
        self.setGeometry(100, 100, 1400, 900)

        # Data
        self.library: Library = Library()
        self.file_organizer: FileOrganizer = None
        self.feature_extractor: FeatureExtractor = None
        self.similarity_engine: SimilarityEngine = None
        self.recommendation_engine: RecommendationEngine = None
        self.usage_tracker = UsageTracker()
        self.preference_learner = PreferenceLearner(self.usage_tracker)

        # AI ready flag
        self.ai_ready = False

        # Setup UI
        self.setup_ui()

    def setup_ui(self):
        """Setup the user interface."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)

        # Top toolbar
        toolbar = self.create_toolbar()
        main_layout.addLayout(toolbar)

        # Progress bar (hidden by default)
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        main_layout.addWidget(self.progress_bar)

        # Status label
        self.status_label = QLabel("Load a Rekordbox XML file to begin")
        main_layout.addWidget(self.status_label)

        # Tab widget
        self.tabs = QTabWidget()

        # Tab 1: Library Browser
        self.library_tab = self.create_library_tab()
        self.tabs.addTab(self.library_tab, "Library")

        # Tab 2: AI Suggestions
        self.suggestions_tab = self.create_suggestions_tab()
        self.tabs.addTab(self.suggestions_tab, "AI Suggestions")

        # Tab 3: Issues & Insights
        self.issues_tab = self.create_issues_tab()
        self.tabs.addTab(self.issues_tab, "Issues & Insights")

        main_layout.addWidget(self.tabs)

    def create_toolbar(self):
        """Create top toolbar with load/save buttons."""
        layout = QHBoxLayout()

        # Load XML button
        self.load_btn = QPushButton("Load XML")
        self.load_btn.clicked.connect(self.load_library)
        layout.addWidget(self.load_btn)

        # Save XML button
        self.save_btn = QPushButton("Save XML")
        self.save_btn.clicked.connect(self.save_library)
        self.save_btn.setEnabled(False)
        layout.addWidget(self.save_btn)

        # Initialize AI button
        self.init_ai_btn = QPushButton("Initialize AI")
        self.init_ai_btn.clicked.connect(self.initialize_ai)
        self.init_ai_btn.setEnabled(False)
        layout.addWidget(self.init_ai_btn)

        layout.addStretch()

        # Stats label
        self.stats_label = QLabel("No library loaded")
        layout.addWidget(self.stats_label)

        return layout

    def create_library_tab(self):
        """Create the main library browser tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # Search bar
        search_layout = QHBoxLayout()
        search_layout.addWidget(QLabel("Search:"))
        self.search_input = QLineEdit()
        self.search_input.textChanged.connect(self.search_tracks)
        self.search_input.returnPressed.connect(self.on_search_submitted)
        search_layout.addWidget(self.search_input)
        layout.addLayout(search_layout)

        # Splitter for table and sidebar
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Track table
        self.track_table = QTableView()
        self.track_model = TrackTableModel()
        self.track_table.setModel(self.track_model)
        self.track_table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.track_table.selectionModel().selectionChanged.connect(self.on_track_selected)

        # Enable sorting
        self.track_table.setSortingEnabled(True)

        # Resize columns
        self.track_table.resizeColumnsToContents()

        splitter.addWidget(self.track_table)

        # Sidebar for similar tracks
        sidebar = QWidget()
        sidebar_layout = QVBoxLayout(sidebar)

        sidebar_layout.addWidget(QLabel("<b>Similar Tracks</b>"))

        self.similar_btn = QPushButton("Find Similar")
        self.similar_btn.clicked.connect(self.find_similar_tracks)
        self.similar_btn.setEnabled(False)
        sidebar_layout.addWidget(self.similar_btn)

        self.similar_list = QListWidget()
        self.similar_list.itemDoubleClicked.connect(self.on_similar_track_clicked)
        sidebar_layout.addWidget(self.similar_list)

        splitter.addWidget(sidebar)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 1)

        layout.addWidget(splitter)

        return widget

    def create_suggestions_tab(self):
        """Create the AI suggestions tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # Controls
        controls = QHBoxLayout()
        controls.addWidget(QLabel("Number of folder groups:"))

        self.n_folders_spin = QSpinBox()
        self.n_folders_spin.setMinimum(5)
        self.n_folders_spin.setMaximum(50)
        self.n_folders_spin.setValue(20)
        controls.addWidget(self.n_folders_spin)

        self.generate_btn = QPushButton("Generate Suggestions")
        self.generate_btn.clicked.connect(self.generate_suggestions)
        self.generate_btn.setEnabled(False)
        controls.addWidget(self.generate_btn)

        controls.addStretch()
        layout.addLayout(controls)

        # Suggestions list
        layout.addWidget(QLabel("<b>Suggested Folder Groupings</b>"))

        self.suggestions_list = QListWidget()
        self.suggestions_list.itemClicked.connect(self.on_suggestion_clicked)
        layout.addWidget(self.suggestions_list)

        # Details panel
        details_group = QGroupBox("Suggestion Details")
        details_layout = QVBoxLayout()

        self.suggestion_details = QTextEdit()
        self.suggestion_details.setReadOnly(True)
        self.suggestion_details.setMaximumHeight(200)
        details_layout.addWidget(self.suggestion_details)

        # Action buttons
        action_layout = QHBoxLayout()

        self.accept_suggestion_btn = QPushButton("Accept Suggestion")
        self.accept_suggestion_btn.clicked.connect(self.accept_suggestion)
        self.accept_suggestion_btn.setEnabled(False)
        action_layout.addWidget(self.accept_suggestion_btn)

        self.reject_suggestion_btn = QPushButton("Reject")
        self.reject_suggestion_btn.clicked.connect(self.reject_suggestion)
        self.reject_suggestion_btn.setEnabled(False)
        action_layout.addWidget(self.reject_suggestion_btn)

        details_layout.addLayout(action_layout)
        details_group.setLayout(details_layout)
        layout.addWidget(details_group)

        # Store suggestions
        self.current_suggestions = []

        return widget

    def create_issues_tab(self):
        """Create the issues and insights tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # Detect button
        self.detect_issues_btn = QPushButton("Detect Issues")
        self.detect_issues_btn.clicked.connect(self.detect_issues)
        self.detect_issues_btn.setEnabled(False)
        layout.addWidget(self.detect_issues_btn)

        # Splitter for issues and insights
        splitter = QSplitter(Qt.Orientation.Vertical)

        # Issues list
        issues_group = QGroupBox("Detected Issues")
        issues_layout = QVBoxLayout()

        self.issues_list = QListWidget()
        self.issues_list.itemClicked.connect(self.on_issue_clicked)
        issues_layout.addWidget(self.issues_list)

        self.issue_details = QTextEdit()
        self.issue_details.setReadOnly(True)
        self.issue_details.setMaximumHeight(150)
        issues_layout.addWidget(self.issue_details)

        issues_group.setLayout(issues_layout)
        splitter.addWidget(issues_group)

        # Insights panel
        insights_group = QGroupBox("Library Insights")
        insights_layout = QVBoxLayout()

        self.insights_text = QTextEdit()
        self.insights_text.setReadOnly(True)
        insights_layout.addWidget(self.insights_text)

        insights_group.setLayout(insights_layout)
        splitter.addWidget(insights_group)

        layout.addWidget(splitter)

        # Store detected issues
        self.detected_issues = []

        return widget

    # === Event Handlers ===

    def load_library(self):
        """Load Rekordbox XML library."""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Load Rekordbox XML", "", "XML Files (*.xml)"
        )

        if not file_path:
            return

        try:
            self.status_label.setText("Loading library...")
            loader = RekordboxXMLLoader()
            self.library = loader.load_from_file(file_path)

            # Initialize organizer
            self.file_organizer = FileOrganizer(self.library)

            # Update UI
            self.track_model.set_tracks(self.library.get_all_tracks())
            self.track_table.resizeColumnsToContents()

            # Update stats
            stats = self.library.get_statistics()
            self.stats_label.setText(
                f"{stats['total_tracks']} tracks | {stats['total_playlists']} playlists | "
                f"{stats['total_genres']} genres"
            )

            self.status_label.setText(f"Loaded: {Path(file_path).name}")

            # Enable buttons
            self.save_btn.setEnabled(True)
            self.init_ai_btn.setEnabled(True)
            self.detect_issues_btn.setEnabled(True)

            QMessageBox.information(self, "Success",
                                  f"Loaded {stats['total_tracks']} tracks successfully!")

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load library:\n{str(e)}")

    def save_library(self):
        """Save library to XML."""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save Rekordbox XML", "", "XML Files (*.xml)"
        )

        if not file_path:
            return

        try:
            save_library_to_xml(self.library, file_path)
            QMessageBox.information(self, "Success",
                                  f"Library saved to:\n{file_path}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to save library:\n{str(e)}")

    def initialize_ai(self):
        """Initialize AI components."""
        if not self.library.tracks:
            QMessageBox.warning(self, "No Library", "Load a library first!")
            return

        self.status_label.setText("Initializing AI...")
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # Indeterminate

        # Create AI components
        self.feature_extractor = FeatureExtractor(self.library)
        self.similarity_engine = SimilarityEngine(self.library, self.feature_extractor)
        self.recommendation_engine = RecommendationEngine(self.library, self.feature_extractor)

        # Run in background thread
        self.ai_thread = AIProcessingThread(
            self.library, self.feature_extractor, self.similarity_engine
        )
        self.ai_thread.progress.connect(self.on_ai_progress)
        self.ai_thread.finished.connect(self.on_ai_finished)
        self.ai_thread.start()

    def on_ai_progress(self, message: str):
        """Handle AI processing progress."""
        self.status_label.setText(message)

    def on_ai_finished(self):
        """Handle AI processing completion."""
        self.progress_bar.setVisible(False)
        self.ai_ready = True

        # Enable AI features
        self.similar_btn.setEnabled(True)
        self.generate_btn.setEnabled(True)

        self.status_label.setText("AI ready!")
        QMessageBox.information(self, "AI Ready",
                              "AI components initialized successfully!")

    def search_tracks(self):
        """Search tracks based on input."""
        query = self.search_input.text()

        if not query:
            # Show all tracks
            self.track_model.set_tracks(self.library.get_all_tracks())
        else:
            # Search
            results = self.library.search_tracks(query)
            self.track_model.set_tracks(results)

        self.track_table.resizeColumnsToContents()

    def on_search_submitted(self):
        """Handle search submission (Enter key)."""
        query = self.search_input.text()
        results = self.library.search_tracks(query)

        # Log search
        self.usage_tracker.log_search(query, len(results))

    def on_track_selected(self):
        """Handle track selection."""
        selected = self.track_table.selectionModel().selectedRows()

        if selected:
            row = selected[0].row()
            track = self.track_model.get_track(row)

            if track:
                # Log interaction
                self.usage_tracker.log_track_interaction(
                    track.track_id, 'select'
                )

    def find_similar_tracks(self):
        """Find tracks similar to selected track(s)."""
        if not self.ai_ready:
            QMessageBox.warning(self, "AI Not Ready",
                              "Initialize AI first!")
            return

        selected = self.track_table.selectionModel().selectedRows()
        if not selected:
            QMessageBox.warning(self, "No Selection",
                              "Select a track first!")
            return

        # Get selected tracks
        track_ids = [self.track_model.get_track(row.row()).track_id
                    for row in selected]

        # Find similar
        if len(track_ids) == 1:
            similar = self.similarity_engine.find_similar(track_ids[0], top_k=10)
        else:
            similar = self.similarity_engine.find_similar_to_group(track_ids, top_k=10)

        # Display in sidebar
        self.similar_list.clear()
        similar_track_ids = []

        for sim_track in similar:
            item_text = f"{sim_track.track.artist} - {sim_track.track.title} ({sim_track.similarity:.2f})"
            item = QListWidgetItem(item_text)
            item.setData(Qt.ItemDataRole.UserRole, sim_track.track_id)
            self.similar_list.addItem(item)
            similar_track_ids.append(sim_track.track_id)

        # Highlight similar tracks in table
        self.track_model.highlight_tracks(similar_track_ids)

        # Log interaction
        self.usage_tracker.log_track_interaction(
            track_ids[0], 'find_similar'
        )

    def on_similar_track_clicked(self, item):
        """Handle clicking on a similar track."""
        track_id = item.data(Qt.ItemDataRole.UserRole)

        # Log interaction
        self.usage_tracker.log_track_interaction(track_id, 'preview')

    def generate_suggestions(self):
        """Generate AI folder suggestions."""
        if not self.ai_ready:
            QMessageBox.warning(self, "AI Not Ready",
                              "Initialize AI first!")
            return

        n_folders = self.n_folders_spin.value()

        self.status_label.setText("Generating suggestions...")
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)

        try:
            suggestions = self.recommendation_engine.suggest_folder_structure(
                n_folders=n_folders, min_tracks_per_folder=3
            )

            self.current_suggestions = suggestions

            # Display in list
            self.suggestions_list.clear()

            for i, suggestion in enumerate(suggestions):
                item_text = f"{suggestion.folder_name} ({len(suggestion.track_ids)} tracks, {suggestion.confidence:.2f})"
                item = QListWidgetItem(item_text)
                item.setData(Qt.ItemDataRole.UserRole, i)
                self.suggestions_list.addItem(item)

            self.status_label.setText(f"Generated {len(suggestions)} suggestions")

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to generate suggestions:\n{str(e)}")

        finally:
            self.progress_bar.setVisible(False)

    def on_suggestion_clicked(self, item):
        """Handle suggestion selection."""
        idx = item.data(Qt.ItemDataRole.UserRole)
        suggestion = self.current_suggestions[idx]

        # Display details
        details = f"<b>{suggestion.folder_name}</b><br>"
        details += f"Tracks: {len(suggestion.track_ids)}<br>"
        details += f"Confidence: {suggestion.confidence:.2f}<br><br>"

        # Characteristics
        details += "<b>Characteristics:</b><br>"
        for key, value in suggestion.characteristics.items():
            details += f"{key}: {value}<br>"

        # Sample tracks
        details += "<br><b>Sample tracks:</b><br>"
        for track_id in suggestion.track_ids[:5]:
            track = self.library.get_track(track_id)
            details += f"• {track.artist} - {track.title}<br>"

        self.suggestion_details.setHtml(details)

        # Enable action buttons
        self.accept_suggestion_btn.setEnabled(True)
        self.reject_suggestion_btn.setEnabled(True)

    def accept_suggestion(self):
        """Accept the selected suggestion."""
        item = self.suggestions_list.currentItem()
        if not item:
            return

        idx = item.data(Qt.ItemDataRole.UserRole)
        suggestion = self.current_suggestions[idx]

        # Log feedback
        self.usage_tracker.log_suggestion_feedback(
            'folder_grouping', True, suggestion.track_ids,
            folder_name=suggestion.folder_name
        )

        QMessageBox.information(self, "Accepted",
                              f"Suggestion '{suggestion.folder_name}' accepted!\n"
                              "File operations not implemented in this demo.")

    def reject_suggestion(self):
        """Reject the selected suggestion."""
        item = self.suggestions_list.currentItem()
        if not item:
            return

        idx = item.data(Qt.ItemDataRole.UserRole)
        suggestion = self.current_suggestions[idx]

        # Log feedback
        self.usage_tracker.log_suggestion_feedback(
            'folder_grouping', False, suggestion.track_ids,
            folder_name=suggestion.folder_name
        )

        # Remove from list
        self.suggestions_list.takeItem(self.suggestions_list.currentRow())
        QMessageBox.information(self, "Rejected", "Suggestion rejected")

    def detect_issues(self):
        """Detect library issues."""
        if not self.library.tracks:
            return

        self.status_label.setText("Detecting issues...")

        detector = IssueDetector(self.library)
        issues = detector.detect_all_issues()

        self.detected_issues = issues

        # Display issues
        self.issues_list.clear()

        for issue in issues:
            severity_icon = {"high": "❗", "medium": "⚠️", "low": "ℹ️"}
            item_text = f"{severity_icon.get(issue.severity, '')} {issue.title}"
            item = QListWidgetItem(item_text)
            item.setData(Qt.ItemDataRole.UserRole, issue)
            self.issues_list.addItem(item)

        # Generate insights
        insight_gen = InsightGenerator(self.library)
        insights = insight_gen.generate_insights()

        # Display insights
        insights_html = "<h3>Library Statistics</h3>"

        insights_html += f"<p><b>Top Genres:</b><br>"
        for genre, count in insights.get('top_genres', [])[:5]:
            insights_html += f"  {genre}: {count}<br>"

        insights_html += f"</p><p><b>Top Artists:</b><br>"
        for artist, count in insights.get('top_artists', [])[:5]:
            insights_html += f"  {artist}: {count}<br>"

        if 'bpm_stats' in insights:
            insights_html += f"</p><p><b>BPM Stats:</b><br>"
            stats = insights['bpm_stats']
            insights_html += f"  Range: {stats['min']:.0f} - {stats['max']:.0f}<br>"
            insights_html += f"  Median: {stats['median']:.0f}<br>"

        insights_html += "</p>"

        self.insights_text.setHtml(insights_html)
        self.status_label.setText(f"Found {len(issues)} issues")

    def on_issue_clicked(self, item):
        """Handle issue selection."""
        issue = item.data(Qt.ItemDataRole.UserRole)

        details = f"<b>{issue.title}</b><br><br>"
        details += f"<b>Severity:</b> {issue.severity.upper()}<br>"
        details += f"<b>Description:</b> {issue.description}<br>"
        details += f"<b>Affected tracks:</b> {len(issue.affected_tracks)}<br><br>"

        if issue.suggested_fix:
            details += f"<b>Suggested fix:</b> {issue.suggested_fix}"

        self.issue_details.setHtml(details)

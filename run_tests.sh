#!/bin/bash
# Run all unit tests for Rekordbox AI Organizer

echo "🧪 Running Rekordbox AI Organizer Tests..."
echo ""

# Run tests with verbose output
python -m unittest discover tests -v

echo ""
echo "✅ Tests complete!"

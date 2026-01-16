#!/bin/bash
# FitCoach AI - Local Development Script

set -e

echo "🏋️ FitCoach AI - Local Development"
echo "=================================="

# Check for Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is required but not installed."
    exit 1
fi

# Check for virtual environment
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "🔄 Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "📥 Installing dependencies..."
pip install -r requirements.txt --quiet

# Set environment variables for local development
export ENVIRONMENT=development
export USE_MOCK_LLM=true
export MOCK_LLM_DELAY_MS=500
export GOOGLE_CLOUD_PROJECT=demo-fitcoach

# Check if Firebase emulator is needed
if [ "$1" == "--with-firebase" ]; then
    echo "🔥 Starting Firebase emulator..."
    if command -v firebase &> /dev/null; then
        firebase emulators:start --only firestore --project demo-fitcoach &
        FIREBASE_PID=$!
        export FIRESTORE_EMULATOR_HOST=localhost:8080
        sleep 5
    else
        echo "⚠️ Firebase CLI not installed. Running without emulator."
    fi
fi

# Start Streamlit
echo ""
echo "🚀 Starting FitCoach AI..."
echo "   Open http://localhost:8501 in your browser"
echo ""
echo "   Press Ctrl+C to stop"
echo ""

streamlit run ui/app.py --server.port 8501

# Cleanup
if [ ! -z "$FIREBASE_PID" ]; then
    echo "🛑 Stopping Firebase emulator..."
    kill $FIREBASE_PID 2>/dev/null || true
fi

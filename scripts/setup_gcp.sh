#!/bin/bash
# FitCoach AI - GCP Setup Script

set -e

echo "🏋️ FitCoach AI - GCP Setup"
echo "=========================="

# Check for gcloud
if ! command -v gcloud &> /dev/null; then
    echo "❌ gcloud CLI is required. Install from: https://cloud.google.com/sdk/docs/install"
    exit 1
fi

# Get project ID
PROJECT_ID=$(gcloud config get-value project)
if [ -z "$PROJECT_ID" ]; then
    echo "❌ No GCP project selected. Run: gcloud config set project YOUR_PROJECT_ID"
    exit 1
fi

echo "📋 Using project: $PROJECT_ID"

# Enable required APIs
echo ""
echo "🔌 Enabling required APIs..."

apis=(
    "run.googleapis.com"
    "aiplatform.googleapis.com"
    "firestore.googleapis.com"
    "cloudbuild.googleapis.com"
    "containerregistry.googleapis.com"
)

for api in "${apis[@]}"; do
    echo "   Enabling $api..."
    gcloud services enable $api --quiet
done

# Create service account
echo ""
echo "👤 Creating service account..."

SA_NAME="fitcoach-sa"
SA_EMAIL="$SA_NAME@$PROJECT_ID.iam.gserviceaccount.com"

gcloud iam service-accounts create $SA_NAME \
    --display-name="FitCoach AI Service Account" \
    --quiet 2>/dev/null || echo "   Service account already exists"

# Assign roles
echo ""
echo "🔐 Assigning IAM roles..."

roles=(
    "roles/aiplatform.user"
    "roles/datastore.user"
    "roles/logging.logWriter"
    "roles/monitoring.metricWriter"
)

for role in "${roles[@]}"; do
    echo "   Adding $role..."
    gcloud projects add-iam-policy-binding $PROJECT_ID \
        --member="serviceAccount:$SA_EMAIL" \
        --role="$role" \
        --quiet
done

# Initialize Firestore
echo ""
echo "🔥 Setting up Firestore..."
echo "   Note: Manually create Firestore database in GCP Console if not exists"
echo "   https://console.cloud.google.com/firestore"

# Create .env file
echo ""
echo "📝 Creating .env file..."

cat > .env << EOF
# FitCoach AI - Environment Configuration
# Generated on $(date)

ENVIRONMENT=development
GOOGLE_CLOUD_PROJECT=$PROJECT_ID
VERTEX_AI_LOCATION=us-central1
GEMINI_MODEL=gemini-2.0-flash-exp

# Firebase/Firestore
FIREBASE_PROJECT_ID=$PROJECT_ID
# Uncomment for local emulator:
# FIRESTORE_EMULATOR_HOST=localhost:8080

# LLM Settings
USE_MOCK_LLM=false
LLM_TEMPERATURE=0.7
LLM_MAX_OUTPUT_TOKENS=4096

# For local development, download service account key and set:
# GOOGLE_APPLICATION_CREDENTIALS=./config/firebase-service-account.json
EOF

echo ""
echo "✅ GCP setup complete!"
echo ""
echo "Next steps:"
echo "1. Create Firestore database in Native mode (if not exists)"
echo "2. Download service account key for local development:"
echo "   gcloud iam service-accounts keys create config/firebase-service-account.json \\"
echo "     --iam-account=$SA_EMAIL"
echo ""
echo "3. Run locally with: ./scripts/run_local.sh"
echo "4. Deploy with: gcloud builds submit --config deployment/cloudbuild.yaml"

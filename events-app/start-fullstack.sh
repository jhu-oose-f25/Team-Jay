#!/bin/bash

# Baltimore Events App - Full Stack Development Script

echo "🚀 Starting Baltimore Events Full Stack Application"
echo "=================================================="

# Check if we're in the right directory
if [ ! -f "package.json" ]; then
    echo "❌ Error: Please run this script from the events-app root directory"
    exit 1
fi

# Function to cleanup on exit
cleanup() {
    echo ""
    echo "🛑 Stopping all services..."
    kill $BACKEND_PID 2>/dev/null
    kill $FRONTEND_PID 2>/dev/null
    echo "✅ All services stopped"
    exit 0
}

# Set trap to cleanup on script exit
trap cleanup SIGINT SIGTERM

echo "🐍 Starting Python backend..."
# Ensure the repo root is importable so `import backend` works
export PYTHONPATH="$(pwd):${PYTHONPATH:-}"
# Use the venv's python to launch uvicorn
python3 -m uvicorn backend.api:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

# Wait for backend to start
echo "⏳ Waiting for backend to start..."
for i in {1..20}; do
  if curl -sSf http://127.0.0.1:8000/healthz >/dev/null; then
    echo "✅ Backend is running at http://localhost:8000"
    break
  fi
  sleep 0.5
done

# If healthcheck still fails, bail
if ! curl -sSf http://127.0.0.1:8000/healthz >/dev/null; then
  echo "❌ Backend failed to start"
  exit 1
fi

echo ""
echo "⚛️  Starting Next.js frontend..."
cd frontend
npm run dev &
FRONTEND_PID=$!
cd ..

# Wait for frontend to start
echo "⏳ Waiting for frontend to start..."
sleep 5

echo ""
echo "🎉 Full stack application is running!"
echo ""
echo "🌐 Frontend: http://localhost:3000 (or next available port)"
echo "🔧 Backend API: http://localhost:8000"
echo "📚 API Documentation: http://localhost:8000/docs"
echo ""
echo "The frontend will automatically connect to the backend API."
echo "You'll see a status indicator showing 'Connected to live data' when working."
echo ""
echo "Press Ctrl+C to stop all services"

# Wait for user to stop
wait

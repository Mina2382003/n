"""Allow: python -m restaurant_ai  →  starts the web server."""
from .server import app
import os

port = int(os.environ.get("PORT", 5050))
print(f"\n{'='*55}")
print("  Restaurant Decision Intelligence — Chat Server")
print(f"{'='*55}")
print(f"  Open in your browser:  http://localhost:{port}")
print(f"  Enter your Anthropic API key in the top-right box.")
print(f"{'='*55}\n")
app.run(host="0.0.0.0", port=port, debug=False)

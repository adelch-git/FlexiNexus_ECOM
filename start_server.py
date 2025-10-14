"""
Simple server starter for testing.
"""
import uvicorn

if __name__ == "__main__":
    print("=" * 80)
    print("🚀 Starting FlexiNexus Backend")
    print("=" * 80)

    uvicorn.run(
        "flexinexus.main:app",
        host="0.0.0.0",
        port=8000,
        reload=False,  # No reload for testing
        log_level="info"
    )

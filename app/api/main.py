from app.core.config import get_settings
from app.agent.graph import BootSearchAgent

settings = get_settings()

class AppState:
    agent: BootSearchAgent
    

def main():
    print("Hello, World!")


if __name__ == "__main__":
    main()
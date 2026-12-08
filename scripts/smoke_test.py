import sys
from dataclasses import replace
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from app import create_app  # noqa: E402
from config import settings  # noqa: E402


def send(client, text, phone="+263771000001"):
    response = client.post("/api/message", json={"phone": phone, "text": text})
    assert response.status_code == 200, response.get_json()
    data = response.get_json()
    print(f"\nUSER: {text}\nBOT: {data['reply']}")
    return data["reply"]


def main():
    app = create_app(replace(settings, environment="development", enable_demo_api=True))
    client = app.test_client()

    print("Health:", client.get("/health").get_json())
    print("CBZ API:", client.get("/api/prices/CBZ").get_json()["data"]["symbol"])
    print(
        "Starter instrument API:",
        client.get("/api/prices/ZANACO").get_json()["data"]["symbol"],
    )

    send(client, "Hi")
    send(client, "market today")
    send(client, "How much is CBZ trading at?")
    send(client, "show me the price of ZANACO")
    send(client, "Show my portfolio")
    send(client, "How much money do I have?")
    send(client, "Show my last five transactions")
    send(client, "Buy Econet")
    send(client, "100")
    assert "Cancelled" in send(client, "NO")
    print(
        "\nSmoke test completed. No trade was executed because the pending buy was cancelled."
    )


if __name__ == "__main__":
    main()

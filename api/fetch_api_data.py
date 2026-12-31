import requests
import os

# API base URL
BASE_URL = "https://api.tacticusgame.com"

# API endpoints to fetch data
ENDPOINTS = {
    "player": "/api/v1/player",
    "guild": "/api/v1/guild",
    "guild_raid": "/api/v1/guildRaid",
    "guild_raid_season": "/api/v1/guildRaid/{season}"
}

# API token file path
TOKEN_FILE = os.path.join(os.path.dirname(__file__), "../secrets/api-token")

# Output directory
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "sample")

# Ensure output directory exists
os.makedirs(OUTPUT_DIR, exist_ok=True)

def load_api_token():
    """Load API token from the token file."""
    with open(TOKEN_FILE, "r") as file:
        return file.read().strip()

def fetch_and_save(endpoint, filename, params=None):
    """Fetch data from the API and save it to a file."""
    url = BASE_URL + endpoint
    headers = {"X-API-KEY": load_api_token()}

    response = requests.get(url, headers=headers, params=params)

    print(f"Fetching data from: {url}")
    print(f"Headers: {headers}")

    if response.status_code == 200:
        output_path = os.path.join(OUTPUT_DIR, filename)
        with open(output_path, "w", encoding="utf-8") as file:
            file.write(response.text)
        print(f"Data saved to {output_path}")
    else:
        print(f"Failed to fetch {endpoint}: {response.status_code} - {response.text}")

def main():
    """Main function to fetch data from all endpoints."""
    fetch_and_save(ENDPOINTS["player"], "player.json")
    fetch_and_save(ENDPOINTS["guild"], "guild.json")
    fetch_and_save(ENDPOINTS["guild_raid"], "guild_raid.json")

    # Example for fetching guild raid data for a specific season
    season = 69  # Replace with the desired season
    fetch_and_save(ENDPOINTS["guild_raid_season"].format(season=season), f"guild_raid_season_{season}.json")

if __name__ == "__main__":
    print("Starting script execution...")
    main()
    print("Script execution completed.")

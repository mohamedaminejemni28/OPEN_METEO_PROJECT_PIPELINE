import requests


def fetch_data(url):
    print("Fetching data from Open-Meteo API")
    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        print("API request successful")
        return response.json()
    except requests.RequestException as e:
        print(f"Error fetching data from {url}: {e}")
        raise

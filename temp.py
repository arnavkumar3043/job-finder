import requests

def get_greenhouse_jobs(board_token):
    """
    Fetches job listings from the Greenhouse Boards API.
    """
    url = f"https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs"
    
    try:
        response = requests.get(url)
        
        # Raise an exception if the request was unsuccessful
        response.raise_for_status()
        
        # Parse and return the JSON response
        return response.json()
        
    except requests.exceptions.HTTPError as http_err:
        print(f"HTTP error occurred: {http_err}")
    except Exception as err:
        print(f"An error occurred: {err}")
    
    return None

# Example usage:
if __name__ == "__main__":
    # Replace 'your_board_token' with the actual token (e.g., 'companyname')
    token = "coinbase"
    jobs_data = get_greenhouse_jobs(token)
    
    if jobs_data:
        print(jobs_data)

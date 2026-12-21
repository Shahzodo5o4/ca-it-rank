import urllib.request
import json
import os

FIGMA_FILE_KEY = "U9jhkTnkNL4lvuMWuU1RU0"

def main():
    print("=== Figma API Sync ===")
    print(f"Targeting File: {FIGMA_FILE_KEY}")
    
    # Securely ask for the token at runtime
    token = input("\nPlease paste your Figma Personal Access Token and press Enter:\n> ").strip()
    
    if not token:
        print("Error: Token cannot be empty!")
        return

    print("\nConnecting to Figma API...")
    req = urllib.request.Request(f"https://api.figma.com/v1/files/{FIGMA_FILE_KEY}")
    req.add_header("X-Figma-Token", token)
    
    try:
        with urllib.request.urlopen(req) as response:
            data = json.loads(response.read().decode('utf-8'))
            
        out_path = "figma_export.json"
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
            
        print(f"\nSUCCESS! Figma design data has been securely downloaded and saved to: {out_path}")
        print("You can now return to the chat, and the AI will analyze the downloaded design!")
        
    except urllib.error.HTTPError as e:
        print(f"\nHTTP Error {e.code}: {e.reason}")
        if e.code == 403:
            print("Hint: The token might be invalid or expired. Please check your Figma settings.")
    except Exception as e:
        print(f"\nAn unexpected error occurred: {e}")

if __name__ == "__main__":
    main()

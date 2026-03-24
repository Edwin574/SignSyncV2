import requests
import re

url = "https://www.ksldictionary.com/dictionary/sign/7000"
try:
    response = requests.get(url)
    response.raise_for_status()
    
    print(f"Status Code: {response.status_code}")
    
    # Search for video tags or mp4 links
    video_matches = re.findall(r'<video[^>]*>', response.text)
    mp4_matches = re.findall(r'["\']([^"\']+\.mp4)["\']', response.text)
    
    print("\nVideo Tags Found:")
    for tag in video_matches:
        print(tag)
        
    # Search for the word label
    # Based on previous view, it might be in an <h1> tag or similar
    h1_matches = re.findall(r'<h1[^>]*>(.*?)</h1>', response.text)
    
    print("\nH1 Tags Found:")
    for h1 in h1_matches:
        print(h1)

except Exception as e:
    print(f"Error: {e}")

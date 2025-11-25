import os
import requests
import pandas as pd
from urllib.parse import quote

# --- CONFIGURATION ---
USERNAME = "ece22163@iiitkalyani.ac.in"
PASSWORD = "1234567890Qwertyuiop@"
DOWNLOAD_DIR = "sih_data_raw"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

# Delhi Bounding Box (Long/Lat)
AOI_POLYGON = "POLYGON((76.84 28.40, 77.34 28.40, 77.34 28.89, 76.84 28.89, 76.84 28.40))"

# --- 1. GET ACCESS TOKEN ---
def get_token(username, password):
    token_url = "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token"
    data = {
        "client_id": "cdse-public",
        "username": username,
        "password": password,
        "grant_type": "password",
    }
    r = requests.post(token_url, data=data)
    r.raise_for_status()
    return r.json()["access_token"]

# --- 2. SEARCH FOR DATA (OData API) ---
def search_s5p_no2(token):
    # Filter: Sentinel-5P, NO2 Level 2, Over Delhi, Last few days
    # ProductType 'L2__NO2___' is critical (3 underscores)
    filter_query = (
        "Collection/Name eq 'SENTINEL-5P' and "
        "Attributes/OData.CSC.StringAttribute/any(att:att/Name eq 'productType' and att/Value eq 'L2__NO2___') and "
        f"OData.CSC.Intersects(area=geography'SRID=4326;{AOI_POLYGON}') and "
        "ContentDate/Start gt 2024-11-20T00:00:00.000Z"
    )
    
    base_url = "https://catalogue.dataspace.copernicus.eu/odata/v1/Products"
    # Using 'top=5' to keep it small for testing. Increase this later.
    query_url = f"{base_url}?$filter={quote(filter_query)}&$top=5&$orderby=ContentDate/Start desc"
    
    print("Searching for files...")
    headers = {"Authorization": f"Bearer {token}"}
    r = requests.get(query_url, headers=headers)
    r.raise_for_status()
    return r.json()['value']

# --- 3. DOWNLOAD FILES ---
# def download_file(product_id, product_name, token):
#     url = f"https://catalogue.dataspace.copernicus.eu/odata/v1/Products({product_id})/$value"
#     headers = {"Authorization": f"Bearer {token}"}
#     filepath = os.path.join(DOWNLOAD_DIR, f"{product_name}.nc")
    
#     if os.path.exists(filepath):
#         print(f"Skipping {product_name}, already exists.")
#         return

#     print(f"Downloading {product_name}...")
#     with requests.get(url, headers=headers, stream=True) as r:
#         r.raise_for_status()
#         with open(filepath, 'wb') as f:
#             for chunk in r.iter_content(chunk_size=8192):
#                 f.write(chunk)
#     print("Download complete.")

def download_file(product_id, product_name, token):
    # Initial URL (The Catalogue)
    url = f"https://catalogue.dataspace.copernicus.eu/odata/v1/Products({product_id})/$value"
    headers = {"Authorization": f"Bearer {token}"}
    filepath = os.path.join(DOWNLOAD_DIR, f"{product_name}.nc")
    
    if os.path.exists(filepath):
        print(f"Skipping {product_name}, already exists.")
        return

    print(f"Downloading {product_name}...")
    
    # 1. Request the URL but STOP before following the redirect (allow_redirects=False)
    with requests.get(url, headers=headers, stream=True, allow_redirects=False) as r:
        
        # 2. Check if we got a redirect (Status 301, 302, 303, 307)
        if r.status_code in (301, 302, 303, 307):
            redirect_url = r.headers['Location']
            
            # 3. Request the NEW URL with the token re-attached
            with requests.get(redirect_url, headers=headers, stream=True) as r_download:
                r_download.raise_for_status() # Check for errors
                with open(filepath, 'wb') as f:
                    for chunk in r_download.iter_content(chunk_size=8192):
                        f.write(chunk)
                        
        # 4. If it worked directly without redirect (Rare, but possible)
        elif r.status_code == 200:
             with open(filepath, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
        else:
            # If it failed with another error (e.g. 404, 500)
            r.raise_for_status()
            
    print("Download complete.")

# --- EXECUTION ---
token = get_token(USERNAME, PASSWORD)
products = search_s5p_no2(token)
print(f"Found {len(products)} files.")

for p in products:
    download_file(p['Id'], p['Name'], token)
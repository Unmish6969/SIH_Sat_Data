# import xarray as xr
# import matplotlib.pyplot as plt
# import numpy as np
# import os

# # 1. Update this to the EXACT filename you see in your 'sih_data_raw' folder
# # I copied this from your previous terminal output:
# filename = "S5P_NRTI_L2__NO2____20251121T081435_20251121T081935_42008_03_020800_20251121T085314.nc.nc"
# file_path = os.path.join("sih_data_raw", filename)

# # --- 1. OPEN DATA ---
# print(f"Opening {filename}...")
# ds = xr.open_dataset(file_path, group='PRODUCT')

# # --- 2. EXTRACT VARIABLES ---
# # Yes, you MUST keep these lines because we use 'lat' and 'lon' later.
# no2 = ds['nitrogendioxide_tropospheric_column']
# lat = ds['latitude']
# lon = ds['longitude']

# # --- 3. FILTERING (QA > 0.75) ---
# # 0.75 is the official ESA recommendation to remove clouds/errors
# qa = ds['qa_value']
# no2_clean = no2.where(qa > 0.75)

# # --- 4. VISUALIZATION ---
# plt.figure(figsize=(10, 6))
# # We use [0, :, :] because the data has 3 dims: (Time, X, Y). We want the first time slice.
# no2_clean[0, :, :].plot(cmap='jet', vmin=0, vmax=0.0002) 
# plt.title(f'NO2 Levels - {filename}')
# plt.savefig('no2_preview.png')
# print("Saved preview image to 'no2_preview.png'")

# # --- 5. EXPORT TO CSV ---
# # We create a new temporary dataset to align the Latitude, Longitude, and NO2 values correctly
# # We select [0] to get the 2D grid (Scanline x Ground_Pixel)
# data_structure = xr.Dataset({
#     'no2': no2_clean[0], 
#     'lat': lat[0], 
#     'lon': lon[0]
# })

# # Convert to Table (DataFrame) and remove empty rows (NaN)
# df = data_structure.to_dataframe().dropna().reset_index(drop=True)

# # Save
# csv_name = 'processed_no2_features.csv'
# df.to_csv(csv_name, index=False)
# print(f"Success! Saved {len(df)} rows of data to '{csv_name}'.")

import xarray as xr
import pandas as pd
import numpy as np
import os

# 1. Update this filename to your actual downloaded file
filename = "S5P_NRTI_L2__NO2____20251121T081435_20251121T081935_42008_03_020800_20251121T085314.nc.nc" # <--- PUT YOUR EXACT FILENAME HERE
file_path = os.path.join("sih_data_raw", filename)

print(f"Processing {filename}...")

# --- 1. OPEN DATA ---
ds = xr.open_dataset(file_path, group='PRODUCT')

# --- 2. EXTRACT RAW ARRAYS ---
# We use .values to get them as simple numpy arrays immediately
no2_data = ds['nitrogendioxide_tropospheric_column'].values[0, :, :] # Get first time slice
lat_data = ds['latitude'].values[0, :, :]
lon_data = ds['longitude'].values[0, :, :]
qa_data = ds['qa_value'].values[0, :, :]

# --- 3. FLATTEN TO TABLE ---
# Satellite data is a grid (2D). We flatten it to a long list (1D) to make a CSV.
df = pd.DataFrame({
    'lat': lat_data.flatten(),
    'lon': lon_data.flatten(),
    'no2': no2_data.flatten(),
    'qa_value': qa_data.flatten()
})

# --- 4. FILTERING (CRITICAL STEP) ---

# A. Clean bad data (QA > 0.75 is standard)
df_clean = df[df['qa_value'] > 0.75].copy()

# B. CLIP TO DELHI COORDINATES
# This throws away data from Russia/Ocean and keeps only Delhi
# Bounds: roughly (Lat 28.4 to 28.9) and (Lon 76.8 to 77.4)
delhi_data = df_clean[
    (df_clean['lat'] >= 28.40) & (df_clean['lat'] <= 28.90) &
    (df_clean['lon'] >= 76.84) & (df_clean['lon'] <= 77.34)
]

# --- 5. EXTRACT SPECIFIC LOCATIONS (Optional) ---
# If you have specific points you need (e.g., India Gate), use this helper:
def get_nearest_val(target_lat, target_lon, data_df):
    # Calculate distance to every point in our data
    # (Simplified distance formula is fine for this scale)
    dist = (data_df['lat'] - target_lat)**2 + (data_df['lon'] - target_lon)**2
    nearest_idx = dist.idxmin()
    return data_df.loc[nearest_idx]

# Example: Get data for Connaught Place (28.6304, 77.2177)
try:
    cp_val = get_nearest_val(28.6304, 77.2177, delhi_data)
    print("\n--- Spot Check: Connaught Place ---")
    print(f"NO2 Level: {cp_val['no2']} mol/m^2")
except:
    print("\nConnaught Place not found in this specific satellite pass (maybe it was cloudy?)")

# --- 6. SAVE FINAL CSV ---
if not delhi_data.empty:
    output_filename = "delhi_filtered_no2.csv"
    delhi_data.to_csv(output_filename, index=False)
    print(f"\nSuccess! Saved {len(delhi_data)} data points for Delhi to '{output_filename}'.")
else:
    print("\nWarning: No data found for Delhi in this file (it might be empty or cloudy).")


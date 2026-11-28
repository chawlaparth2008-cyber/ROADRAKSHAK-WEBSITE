RoadRakshak is a Streamlit web app prototype for community road safety reporting. People can report road hazards, explore mapped reports, view issue summaries, and prepare an SOS message for a trusted contact.

## Features

- **Report a road issue:** Submit a name, location, issue type, and description for potholes, damaged roads, waterlogging, broken streetlights, or another problem.
- **Map reports:** The app tries to find coordinates for each location and displays mapped reports on an OpenStreetMap-based map.
- **View insights:** See submitted reports grouped by road issue.
- **Prepare an SOS message:** Create a WhatsApp message with the entered location and, when available, a map link. The user chooses whether to send it.

## Requirements

- Python 3
- The packages listed in [`requirements.txt`](requirements.txt)

## Run locally

1. Save the supplied app code in this folder as `app.py`.
2. Open a terminal in this folder.
3. Install the dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Start the app:

   ```bash
   streamlit run app.py
   ```

5. Open the local address printed in the terminal, usually `http://localhost:8501`.

## Data and privacy

The app creates a local SQLite database named `roadrakshak.db` and stores submitted reports and prepared SOS records there. The app displays recent road reports, including the reporter's name, location, issue, and description. Use demo information while testing. Before making the app public, review privacy, access control, and persistent database storage. A hosted service may not keep a local database file after restarts or redeployments.

Location lookup uses the Nominatim geocoder, so internet access is needed. Enter a detailed location, such as road, city, state, and country, for better results.

## Emergency note

The SOS feature only prepares a WhatsApp message; it does not send the message automatically or contact emergency services. If you are in immediate danger in India, call **112**.


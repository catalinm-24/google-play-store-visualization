# Understanding the Google Play Store Marketplace

An interactive data visualization project exploring the Google Play Store marketplace through app categories, ratings, review activity, and install patterns.

## Project Overview

This project uses an interactive Dash web application to help explore and compare Google Play Store applications. Users can filter the visualizations, interact with charts, and upload their own CSV datasets.

## Visualizations

The application includes four interactive visualizations:

1. **App Counts Across Categories:** Compares the number of applications in each category.
2. **Rating Distributions:** Explores how app ratings vary across categories using box-and-whisker plots.
3. **Reviews vs. Ratings:** Examines the relationship between review volume and app ratings.
4. **Free vs. Paid Install Patterns:** Compares approximate median install counts for free and paid applications using a custom D3 visualization.

## Interactive Features

- Filter applications by category.
- Filter applications by app type (All, Free, or Paid).
- Select a category in the first chart to highlight it in the rating chart and focus the reviews chart.
- Upload CSV files to explore other datasets.

## Dataset

The project uses the Google Play Store applications dataset.

The repository includes:
- `googleplaystore_cleaned.csv`: The primary dataset.
- `google_play_test_dataset.csv`: A small synthetic dataset for demonstrating CSV upload functionality.

Uploaded CSV files must include the following columns:

`App`, `Category`, `Rating`, `Reviews`, `Installs`, and `Type`.

## Technologies Used

- Python
- Dash
- Pandas
- Plotly
- D3.js

## Running Locally

1. Clone this repository.
2. Create and activate a Python virtual environment.
3. Install the required dependencies:

   `pip install -r requirements.txt`

4. Run the application:

   `python app.py`

5. Open `http://127.0.0.1:8050/` in your browser.

## Project Structure

```text
google-play-store-visualization/
├── app.py
├── assets/
│   └── chart4.js
├── data/
│   ├── googleplaystore_cleaned.csv
│   └── google_play_test_dataset.csv
├── requirements.txt
└── README.md
```

import pdfplumber
import csv

def pdf_table_to_csv(pdf_path, csv_path):

    pdf_path = "../../data/player_prices_2018.pdf"
    csv_path = "../../data/player_prices_2018.csv"
    rows = []

    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables()
            for table in tables:
                for row in table:
                    # Ensure row has enough columns
            
                    rows.append([row[0], row[1], row[3]])

    # Write to CSV
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["col1", "col2", "col4"])
        writer.writerows(rows)

    print(f"CSV saved to: {"../data/player_prices_2018.csv"}")


pdf_table_to_csv("../../data/player_prices_2018.pdf", "../../data/player_prices_2018.csv")
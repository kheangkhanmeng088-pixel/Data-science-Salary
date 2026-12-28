# Data Science Salary Explorer

Flask web interface for the MySQL salary database: search and filter records,
and compare median and average pay by year, experience, category, company size,
work arrangement, job title and country.

## Run (Windows PowerShell)

Load the data into MySQL first (ETL step), then:

    py -m pip install -r requirements.txt
    $env:DB_PASSWORD="your MySQL password"
    $env:DB_NAME="ds_salary"
    py app.py

Open http://127.0.0.1:5000

## Notes for reading the results

- Groups differ a lot in size; record counts are shown on each chart.
- Differences are associations, not proof of cause.
- Job categories are estimated from title keywords.

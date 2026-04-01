⚜ Geetha Gold - Jewelry Showroom Dashboard

A production-ready, multi-page luxury bullion trading web application built with Flask + Tailwind CSS.


Quick Start

1. Navigate to project folder
cd geetha_gold

2. Install dependencies
pip install -r requirements.txt
or
pip install flask 
pip install requests
pip install pymongo
pip install python-dotenv


You’ll see:
(venv) C:\your-project>

-- (Optional but recommended later)
pip install python-dotenv

3. Run the app
python app.py

4. Open in browser
http://localhost:8080

Note ash: 
5. Create virtual environment
python -m venv venv

6. Activate it
venv\Scripts\activate

7. run app.py
```

python -m pip install "pymongo[srv]==3.12"

Login Credentials

| Role  | Username | Password  |
|-------|----------|-----------|
| Admin | admin    | admin123  |
| User  | user     | user123   |


API Endpoints

| Route            | Method | Description                    |
|------------------|--------|--------------------------------|
| /api/rates       | GET    | Live gold/silver prices        |
| /api/currency    | GET    | USD → INR exchange rate        |
| /api/update      | POST   | Admin: update fallback rates   |

Project Structure

geetha_gold/
├── app.py                 # Flask application
├── requirements.txt       
├── data/
│   ├── rates.json         # Live/fallback rate data
│   ├── products.json      # Product catalog
│   └── users.json         # User credentials
├── templates/
│   ├── base.html          # Navbar + footer layout
│   ├── index.html         # Home page
│   ├── live.html          # Live rates board
│   ├── products.html      # Product catalog
│   ├── tools.html         # Financial tools
│   ├── pledge.html        # Gold loan calculator
│   ├── about.html         # About + bank details
│   ├── contact.html       # Contact + map
│   ├── login.html         # Login page
│   └── admin.html         # Admin dashboard
└── static/
    └── images/            # Upload product images here

"# gold-project" 

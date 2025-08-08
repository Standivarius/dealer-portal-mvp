# Dealer Portal MVP (auto-seed)

This project is Render-ready and automatically seeds the database on first request.

## Quick steps to deploy on Render

1. Create a new GitHub repository and push the project files.
2. On Render, create a new Web Service and connect the GitHub repo.
3. Ensure you have a managed PostgreSQL database on Render, or allow Render to create one via `render.yaml`.
4. In Render service settings, make sure `DATABASE_URL` is set (Render will usually provide this).
5. Deploy. After the first successful deploy, open the app URL and log in.

## Default seeded accounts
- Admin: username **admin**, password **admin123**
- Dealer: username **dealer_test**, password **dealer123**

## Local testing
- If `DATABASE_URL` is not set, the app uses `sqlite:///dev.db`.
- Install dependencies: `pip install -r requirements.txt`
- Run: `python app.py`
- Open http://localhost:5000 and log in.

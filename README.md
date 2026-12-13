# Vineet Kumar – Full-Stack Personal Portfolio

This project preserves the original dark purple/blue portfolio design and adds profile content from the supplied resume, a Flask API, and MySQL storage for contact form messages.

## Technology stack

- Frontend: HTML5, CSS3, Vanilla JavaScript
- Backend: Python, Flask
- Database: MySQL
- Hosting plan: frontend on Vercel or GitHub Pages; backend on Render; MySQL on a managed MySQL host

## Project structure

```text
Vineet_Kumar_Portfolio/
├── frontend/
│   ├── index.html
│   ├── style.css
│   ├── script.js
│   ├── config.js
│   └── assets/
│       ├── vineet-profile.webp
│       └── Vineet_Kumar_Resume.pdf
├── backend/
│   ├── app.py
│   ├── database.py
│   ├── requirements.txt
│   ├── schema.sql
│   └── .env.example
├── ORIGINAL_README.txt
└── README.md
```

## 1. Set up MySQL

Create a MySQL database and table by running `backend/schema.sql` in MySQL Workbench or the MySQL command line.

Example command in PowerShell (adjust the MySQL username if needed):

```powershell
mysql -u root -p < backend/schema.sql
```

## 2. Run the Flask backend locally (Windows PowerShell)

Open a terminal in the `backend` folder:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `backend/.env` and set the actual MySQL password, database details, a long random `ADMIN_API_KEY`, and the frontend origin. Do not upload `.env` to GitHub.

Start the API:

```powershell
python app.py
```

Check the API in a browser: `http://127.0.0.1:5000/api/health`. It should return `status: ok` and `database: connected`.

## 3. Run the frontend locally

Open `frontend` in VS Code and start it with the Live Server extension. The default `config.js` has an empty API base URL, so the form expects the API to be served from the same origin. For local Live Server, edit `frontend/config.js` to:

```javascript
window.PORTFOLIO_API_BASE = "http://127.0.0.1:5000";
```

Make sure the Live Server origin (usually `http://127.0.0.1:5500`) is listed in `CORS_ORIGINS` in `backend/.env`.

## 4. API endpoints

- `GET /api/health` – checks API and database connectivity.
- `POST /api/contact` – validates and stores contact form messages in MySQL.
- `GET /api/admin/messages` – returns recent messages. Requires the `X-Admin-API-Key` request header. Never place this key in frontend JavaScript.

Example contact request:

```json
{
  "name": "Visitor Name",
  "email": "visitor@example.com",
  "message": "I would like to discuss an opportunity."
}
```

## 5. Deployment outline

### Backend on Render

1. Push this project to your GitHub repository.
2. Create a Render **Web Service** and set its Root Directory to `backend`.
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn app:app`
5. Add the environment variables from `.env.example` in Render. Use a managed MySQL database reachable from Render; do not assume Render's local filesystem is a persistent database.
6. Set `CORS_ORIGINS` to the exact deployed frontend URL(s).
7. Deploy and test `https://YOUR-BACKEND.onrender.com/api/health`.

### Frontend on Vercel

1. Import the same GitHub repository into Vercel.
2. Set the Root Directory to `frontend`.
3. Before deploying, update `frontend/config.js` with your actual backend URL:

```javascript
window.PORTFOLIO_API_BASE = "https://YOUR-BACKEND.onrender.com";
```

4. Deploy and test the contact form. If you change the frontend domain, update `CORS_ORIGINS` on Render and redeploy the backend.

## Security notes

- `.env` is intentionally not included; create it from `.env.example`.
- Keep `ADMIN_API_KEY` private. Use it only from a trusted admin tool or server-side client.
- Contact messages contain visitor-provided personal information. Restrict access to the database and admin endpoint.
- The included in-memory rate limiter is a basic abuse guard. For multiple backend instances, use a shared limiter such as Redis.
- The contact form stores messages in MySQL; it does not send email notifications. Add a server-side email provider later if you want inbox notifications.

## Profile content notes

The education, project, certification and achievement details were updated using the supplied resume and profile export. Project GitHub buttons currently point to the GitHub profile because individual repository URLs were not supplied. Replace them with direct repository URLs when ready.

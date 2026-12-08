# Student Assignment Tracker

A Flask + MySQL application using the original seven HTML pages, Jinja, CSS, Bootstrap 5 (CDN), and JavaScript. Intended for local coursework demonstration.

## Windows setup (XAMPP and VS Code)
1. Extract this ZIP and open the StudentTaskManager folder in VS Code.
2. Start MySQL and Apache in XAMPP. Apache serves phpMyAdmin only; Flask serves the application. If using standalone MySQL, use that server instead of starting a second one.
3. Open http://localhost/phpmyadmin in your browser. Use Import to run `database/schema.sql`. It creates the database and both tables. In the SQL tab, run `database/create_user.sql` after replacing `replace_me` with a password you choose. If the account already exists, set its password separately with ALTER USER. Use the same password in .env. If your MySQL port is not 3306, adjust DB_PORT.
4. In a PowerShell terminal at the project root, run:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
```

5. Edit `.env` with your database password and the generated SECRET_KEY. Do not commit .env. For local XAMPP troubleshooting only, you may use your existing database admin credentials temporarily; use the dedicated account normally.
6. Run from the project root:

```powershell
.\.venv\Scripts\python.exe -m backend.app
```

7. Visit http://127.0.0.1:5000/ (not a file:// HTML URL). Create an account, sign in, add an assignment. The dashboard lists up to 10 assignments due today or later, and the task list contains all assignments. No sample rows are automatically inserted.

## Files
- backend/app.py: routes, sessions, CSRF, validation, account and assignment logic.
- backend/db.py: database connection, parameterized SQL helpers and connection cleanup.
- database/schema.sql: users and assignments tables, primary/foreign keys, index.
- database/create_user.sql: restricted application database account.
- frontend/templates/: the original pages converted to dynamic Jinja templates.
- frontend/static/: original CSS with small additions, JavaScript validation and deletion confirmation.
- .env.example: configuration template.

## Manual integration test checklist
- Register a user; verify `users` in phpMyAdmin contains a password hash, not plaintext.
- Attempt duplicate registration and an invalid sign-in.
- Sign in, create two assignments in distinct courses; verify rows in `assignments`.
- Search, filter, sort; edit one assignment, then delete it.
- Try a negative points value and a due date before date assigned; ensure server rejects these.
- Update profile, change password, sign out, sign in using new credentials.
- Register another user; confirm first user's tasks are not visible. Try opening the first user's edit URL and confirm 404.
- Stop and restart Flask; confirm saved tasks still exist.

Local development only: before public hosting add HTTPS, secure cookies, a production WSGI server, login rate limiting and deployment configuration. Bootstrap CDN requires internet; local CSS still provides the original layout offline.

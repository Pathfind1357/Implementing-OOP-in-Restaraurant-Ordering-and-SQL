# Restaurant Ordering (OOP + SQL)

Desktop restaurant ordering app built with Python (Tkinter) and PostgreSQL.

## Requirements

- Python 3.10 or newer (Tkinter is included with the Windows installer)
- PostgreSQL 14 or newer, with a user that can create databases (default: `postgres`)
- DBeaver (optional, for viewing the database)

## 1. Install the Python libraries

```powershell
python -m pip install psycopg2-binary pillow
```

- `psycopg2-binary` connects Python to PostgreSQL.
- `pillow` shows the menu photos in `images/`. Without it the app still runs, but photos are replaced by a text message.

Or install from a file: put the two names on separate lines in `requirements.txt`, then run:

```powershell
python -m pip install -r requirements.txt
```

## 2. Create the database

In DBeaver (or psql), connected to the `postgres` database, run:

```sql
CREATE DATABASE restaurant_ordering TEMPLATE template0 ENCODING 'UTF8';
```

Use lowercase `restaurant_ordering`. PostgreSQL treats `Restaurant_Ordering` as a different database.

## 3. Create the tables and sample data

Open `sql/restaurant_ordering.sql` in DBeaver, set the active database to `restaurant_ordering`, and run the whole script (Alt+X). It drops and recreates every table, so running it again resets all data.

## 4. Set the database password

The password is not stored in the code. Set it in the same terminal you run the app from:

```powershell
$env:DB_PASSWORD = "your_postgres_password"
```

Replace `your_postgres_password` with your own PostgreSQL password. Optional variables, if your setup differs: `DB_HOST` (default `localhost`), `DB_PORT` (default `5432`), `DB_NAME` (default `restaurant_ordering`), `DB_USER` (default `postgres`).

## 5. Give the sample users a real password (once)

```powershell
python user.py
```

This sets the password `password123` for the sample accounts.

## 6. Run the app

```powershell
python main.py
```

Sample logins (password `password123`):

| Role | Email / Username |
|---|---|
| Customer | `budi@mail.com`, `siti@mail.com`, `andi@mail.com` |
| Manager | `doni.manager` |
| Cashier | `rina.kasir` |
| Worker | `wawan.worker` |

Run the cart test with `python test_cart.py`.

## Troubleshooting

| Error | Fix |
|---|---|
| `password authentication failed` | `DB_PASSWORD` is not set in this terminal, or it is wrong. Set it again (step 4). |
| `database "restaurant_ordering" does not exist` | Do step 2. |
| `relation "User" does not exist` | The SQL script ran on the wrong database. Repeat step 3 on the lowercase one. |
| `No module named 'psycopg2'` | Run step 1 with the same Python you use for `main.py`. |
| Menu shows `(pip install pillow)` | Install `pillow` (step 1) and restart the app. |
| Login fails for sample users | Run `python user.py` (step 5). |

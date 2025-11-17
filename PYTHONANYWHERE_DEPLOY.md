# PythonAnywhere Deployment Commands

## Step 1: Upload Your Files
Use the Files tab in PythonAnywhere to upload your project files to:
- `/home/yourusername/mysite/` (or your preferred directory name)

Upload:
- `app.py`
- `requirements.txt`
- `templates/` folder (all HTML files)
- `static/` folder (CSS files)

## Step 2: Open a Bash Console
Click on the "Consoles" tab and start a new Bash console.

## Step 3: Set Up Virtual Environment and Install Dependencies
Copy and paste these commands one by one:

```bash
python3.11 -m venv ~/.virtualenvs/vocalatlas
```

```bash
source ~/.virtualenvs/vocalatlas/bin/activate
```

```bash
pip install --upgrade pip
```

```bash
pip install -r ~/mysite/requirements.txt
```

**Note:** If your project is in a different directory (not `mysite`), replace `~/mysite` with your actual project path.

## Step 4: Initialize Database
With the virtual environment activated, run:

```bash
cd ~/mysite && python -c "from app import app, db; app.app_context().push(); db.create_all(); from app import seed_demo_posts; seed_demo_posts()"
```

## Step 5: Create WSGI Configuration File
In the Files tab, navigate to `/var/www/yourusername_pythonanywhere_com_wsgi.py` (replace `yourusername` with your actual username) and replace its contents with:

```python
import sys
import os

# Add your project directory to the path
path = '/home/yourusername/mysite'  # Change 'yourusername' to your PythonAnywhere username
if path not in sys.path:
    sys.path.insert(0, path)

# Activate virtual environment
activate_this = '/home/yourusername/.virtualenvs/vocalatlas/bin/activate_this.py'
with open(activate_this) as file_:
    exec(file_.read(), dict(__file__=activate_this))

# Set environment variable for secret key
os.environ['VOCAL_BLOG_SECRET'] = 'your-secret-key-here'  # Change this to a secure random string

from app import app as application

if __name__ == "__main__":
    application.run()
```

**Important:** Replace `yourusername` with your actual PythonAnywhere username in both paths.

## Step 6: Configure Web App
1. Go to the **Web** tab in PythonAnywhere
2. Click on your web app (or create a new one)
3. Set:
   - **Source code:** `/home/yourusername/mysite`
   - **Working directory:** `/home/yourusername/mysite`
   - **WSGI configuration file:** `/var/www/yourusername_pythonanywhere_com_wsgi.py`
   - **Python version:** 3.11
4. Click **Reload** button

## Quick Copy-Paste Commands (All in One)

```bash
python3.11 -m venv ~/.virtualenvs/vocalatlas
```

```bash
source ~/.virtualenvs/vocalatlas/bin/activate
```

```bash
pip install --upgrade pip
```

```bash
pip install -r ~/mysite/requirements.txt
```

```bash
cd ~/mysite && python -c "from app import app, db; app.app_context().push(); db.create_all(); from app import seed_demo_posts; seed_demo_posts()"
```

## Notes:
- Replace `yourusername` with your actual PythonAnywhere username everywhere
- Replace `mysite` with your actual project directory name if different
- The database file will be created at `/home/yourusername/mysite/instance/vocal_blog.db`
- You may need to create the `instance` directory: `mkdir -p ~/mysite/instance`
- The virtual environment will be at `~/.virtualenvs/vocalatlas/`


# MarkPresent

MarkPresent compiles `.mdp` slide sources into HTML, CSS, and JavaScript.

## Run The Local Server

Install the server dependencies if needed:

```powershell
python -m pip install fastapi uvicorn pymongo
```

The backend connects to MongoDB using this default URI:

```text
mongodb://localhost:27017/
```

You can override it if needed:

```powershell
$env:MONGODB_URI="mongodb://localhost:27017/"
$env:MONGODB_DATABASE="markpresent"
```

Start the development server on port `8000`:

```powershell
python run_server.py
```

Then open:

```text
http://127.0.0.1:8000/
```

The FastAPI backend serves the static `webui/` folder and exposes:

```text
POST http://127.0.0.1:8000/compile
```

The `/compile` endpoint accepts raw MarkPresent markdown in the request body and returns JSON containing `html`, `css`, and `js`.
Successful and failed compile attempts are saved in MongoDB under the `markpresent.compilations` collection.

Check MongoDB connectivity:

```text
GET http://127.0.0.1:8000/health/db
```

## CLI Compile

```powershell
python main.py compile examples\demo1.mdp -o output
```

# ResponZa: Report and SOS module

This copy of the project holds the Report section only: the SOS trigger (tap, voice, silent) and the media attachment feature (up to 3 photos or 1 short video per incident report, with slow-connection compression, upload progress, and a responder view).

## Folder map

```text
├── app.py                  # Start the app: python app.py
├── config.py               # App settings
├── requirements.txt        # Python packages
├── app/
│   ├── __init__.py         # App factory
│   ├── routes/
│   │   ├── report.py       # /report, /report/sos, /report/media
│   │   ├── incidents.py    # /incidents responder view
│   │   └── pages.py        # placeholder pages for the other sidebar items
│   ├── templates/          # Jinja2 pages
│   ├── static/css/style.css
│   ├── static/js/media.js  # upload progress + compression
│   └── static/uploads/     # uploaded photos and videos (not committed)
│   └── utils/
│       ├── sos_data.py     # SOS alerts, in memory
│       └── media_data.py   # incident reports with media, in memory
```

## Run it

```bash
python -m venv venv
venv\Scripts\activate        # Windows (macOS/Linux: source venv/bin/activate)
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000/report.

## Pages

- `/report`: hub with the SOS card and the media attachment card side by side.
- `/report/sos`: SOS by tap, voice command or silent mode.
- `/report/media`: attach up to 3 photos or 1 short video to an incident report. On a slow connection (2G/3G or data saver) photos are resized and re-encoded in the browser before upload, and the progress bar is shown during upload.
- `/report/media/sent/<ref>`: confirmation with the attached media.
- `/incidents`: responder view: list of reports; open one to see the photos or play the video.
- Dashboard, Map, Alerts, Admin and Security are placeholders for the rest of the team.

Alerts and reports live in memory, so they reset when the server restarts. Uploaded files stay in `app/static/uploads/`.

# How to upload these files to GitHub

Repository: https://github.com/AlexeiHaikonenuser/Boat-Dashboard-

You do not need git on your computer, and you do not need to log in on any other machine.

1. Open the repository on GitHub and click **Add file > Upload files**.
2. Unzip this package. Open the folder `Boat-Dashboard-1.1.0-changed`.
3. Drag the files and folders *inside* that folder into the browser window — `README.md`, `README.fi.md` and the other language files, `CHANGELOG.md`, `VERSION`, `.gitignore`, `boat_dashboard/`, and `docs/`. GitHub keeps the folder paths when you drag a folder in, so `boat_dashboard/blueprints.py` and `docs/screenshots/` land in the right places.

   Do not drag the outer `Boat-Dashboard-1.1.0-changed` folder itself, or GitHub would create an extra directory with that name in the repository.
4. You can leave `UPLOAD.md` out of the commit; it is only this upload guide.
5. Use this commit message:

```
Add Blueprints feature and release 1.1.0
```

A longer description you can paste under the message:

```
Add named drawings per boat, points with notes and photos, private upload
storage, and a safe migration for existing installs.
```

6. Click **Commit changes** (commit directly to `main`, unless you prefer a branch and a pull request).

This package contains only the new and changed files for 1.1.0. There is also a full-tree zip (`Boat-Dashboard-1.1.0-full.zip`) if you want a complete copy of the project without the `.git` folder.

After the files are on GitHub, upgrade an existing install from the app folder (`boat_dashboard/` in this repository): copy the new files, run `python migrate_blueprints.py`, and restart the app. New installs can use `fresh_start.py` as before. See the Blueprints section in README.md for details, including the optional `poppler-utils` package for PDF uploads.

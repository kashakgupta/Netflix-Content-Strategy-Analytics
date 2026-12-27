# Streamlit Community Cloud deployment

**[Public dashboard](https://kashakgupta-netflix-content-strategy-analyt-dashboardapp-z2azie.streamlit.app/)** · [GitHub repository](https://github.com/kashakgupta/Netflix-Content-Strategy-Analytics)

All nine pages displayed processed catalogue data in a signed-out Edge session on 27 December 2026. The hosted app does not use the local PostgreSQL server.

## Run from a clean checkout

From the repository root in Windows PowerShell, use Python 3.12. Create a separate environment outside the checkout. This path reads the included CSVs and needs no database credentials.

```powershell
$venv = Join-Path $env:TEMP ("netflix-demo-" + [guid]::NewGuid().ToString("N"))
python -m venv $venv
$python = Join-Path $venv 'Scripts\python.exe'
& $python -m pip install -r dashboard/requirements.txt
& $python -m pip check
$env:DATA_SOURCE = 'csv'
& $python -m streamlit run dashboard/app.py --server.address localhost --server.port 8518
```

Open the local URL printed by Streamlit. Expect the **Processed CSV** indicator, 8,807 titles, 6,131 movies and 2,676 TV shows. The app displays a load failure if any required extract is absent. Use the [full project setup](../README.md#new-machine) to rebuild the extracts or run the notebooks.

## Repository contents

- [Application](../dashboard/app.py) and [app dependencies](../dashboard/requirements.txt). Community Cloud searches the entry point's directory first. The [root requirements](../requirements.txt) also support local notebooks and tests.
- Five UTF-8 CSV files under `data/processed`. The cleaned titles and four sets of credits are required together. Review the [notices](../THIRD_PARTY_NOTICES.md) before publication.
- [Country codes](../src/country_codes.csv) and [map boundaries](../results/graphs/world_50m.json) for the Global Content Analysis page.
- [Theme](../.streamlit/config.toml), [styles](../dashboard/assets/styles.css), [views](../dashboard/views/) and [shared modules](../src/). Keep the same directory structure and filename case.

Do not upload the raw source, workstation credentials, local exports or an environment directory. The public app allows filtered CSV downloads. Anyone with access to a public repository can also read the five processed files.

## Hosted settings

After approval, connect the GitHub account to [Community Cloud](https://share.streamlit.io/) and select the published repository. Use the following settings.

| Field | Value |
|---|---|
| Suggested repository name | `Netflix-Content-Strategy-Analytics` |
| Branch | `main` |
| Main file path | `dashboard/app.py` |
| Python | `3.12` for local reproduction or `3.14` for the current Cloud build |
| Access | Public only with owner approval |

The Cloud build uses Python 3.14. The app requirements select NumPy 2.3.5 for Python 3.14 to use its prebuilt Linux wheel. The local Python 3.12 environment retains NumPy 2.2.6.

The app selects CSV automatically when the project is checked out under `/mount/src/`, the path observed in this Community Cloud deployment. Other locations default to PostgreSQL. This is a hosting convention and may change. An explicit source argument takes priority over the environment, then the project `.env`, then the location default. A failed PostgreSQL connection never triggers a fallback.

To override an incorrect setting or handle a different hosting path, open the deployed app as its owner, select **Manage app → ⋮ → Settings → Secrets**, and set the following once at the top level, before any section headers. Replace an existing `DATA_SOURCE` line instead of duplicating it. Keep unrelated settings intact. Select **Save changes** and wait for the app to restart. The overview should show **Processed CSV**.

```toml
DATA_SOURCE = "csv"
```

Keep the local PostgreSQL password off the service. CSV loading never opens a database connection. Cloud cannot reach a database on the developer's localhost. The hosting service sets its own server address and port at launch.

## Local deployment rehearsal

A separate Windows environment installed only the seven direct requirements in the dashboard file. The package consistency check passed. A checkout from the Git index started with the CSV setting above and no raw dataset. All nine pages rendered at 1,440 and 390 pixels in Edge. India plus Dramas returned 662 titles. An actor search for Kher narrowed those results to 55. Empty results and reset worked. The browser downloaded one matching record with eleven columns for *Dick Johnson Is Dead*.

The local rehearsal used Windows. The hosted deployment uses Linux and Python 3.14.11. Repeat the following checks after changing deployment settings.

## Public acceptance check

1. Visit the deployed URL in a signed-out browser. Verify that the app renders without GitHub or Streamlit login.
2. Confirm the source indicator, the three overview counts and all nine navigation links. Open the map and confirm country shading.
3. Select India and Dramas, verify 662 distinct titles, navigate to Explorer and confirm that the selection persists. Reset.
4. Search for *Dick Johnson Is Dead* and open the downloaded CSV. Expect one matching record and eleven columns. Verify that clearing the search restores the catalogue.
5. Check a phone-width view, refresh the page, and confirm there are no credential prompts or application exceptions. Record the public URL and date only after these checks pass.

If setup fails, inspect the Community Cloud build logs for missing packages, wrong case in filenames, missing map assets or a missing source setting. Never include credentials in a shared log.

## Platform references

[Deployment steps](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) · [Dependency resolution](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies) · [Root-level settings and environment variables](https://docs.streamlit.io/develop/concepts/connections/secrets-management)

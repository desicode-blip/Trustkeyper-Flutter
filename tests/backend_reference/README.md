# Regression reference only

These are the staging d2f7212 JavaScript modules retained solely to run the original characterization and Firebase rules tests alongside the Python port. They are excluded from Firebase uploads. Production services are in `../../functions/backend` and registered by `../../functions/main.py`. Never deploy this directory. `npm run test:reference` runs the original 265 cases; `npm run test:backend` runs the Python implementation.

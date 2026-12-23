# Systems Policy Lab

An interactive tool for understanding "Systems Thinking" in environmental modeling and policy-making.

An interactive teaching platform for systems thinking, environmental management and sustainability.

## Atmospheric carbon bathtub

The first module introduces stock–flow relationships, carbon accumulation, balancing feedback, intervention timing, equilibrium and sensitivity to shared system assumptions. It adapts the conceptual one-stock structure of the atmospheric bathtub in James Houghton's PySD Cookbook.

The model uses illustrative, uncalibrated carbon units. It is not a climate prediction model.

## Deploy on GitHub Pages (no local installation)

1. Create a public GitHub repository, using `main` as its default branch.
2. Upload the contents of this project, including the `.github/workflows/deploy.yml` file, to the repository root.
3. Open repository **Settings → Pages** and select **GitHub Actions** as the publishing source.
4. Open the **Actions** tab, select **Build and deploy Systems Policy Lab**, and run the workflow on `main` if it has not already run successfully.
5. Once the deployment job succeeds, open the website link displayed in the Pages settings.

The workflow installs the build dependencies on GitHub's runner, runs the numerical model tests, exports the application with Shinylive, and publishes the generated static files. Users access the application in their browsers. They do not need to install Python or any packages. Future commits to `main` trigger automatic rebuilds.

## Optional development and testing

For contributors who want to run the model or dashboard locally:

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m shiny run --reload app.py
```

## Explore

- Define a mitigation policy: implementation year, target reduction and transition period.
- Save the policy with a unique name. Up to eight saved policies can be compared.
- Adjust shared system assumptions and choose the displayed variable.
- Inspect the rates and stock in a chosen year.
- Export all scenario results and their parameters to CSV.

Saved policies are stored for the current browser session only. System assumptions and the simulation horizon apply to all scenarios. Clearing saved scenarios restores the baseline and current policy display, without changing policy inputs.

## Model

The independent model implementation is in `models/carbon_bathtub.py`. It uses one-year Euler integration. Rates at a particular year are evaluated at the start of that year, and cumulative totals cover the time elapsed since the start of 2025.

The numerical tests cover equilibrium, accumulation without removal, gradual and immediate policy transitions, mass balance, scenario comparison and invalid input handling.

## Deployment

GitHub Actions automates the Shinylive export and GitHub Pages deployment. The first public deployment should be checked by opening the published URL and testing scenario creation, graph selection and CSV export.

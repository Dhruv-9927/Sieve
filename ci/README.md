# Continuous verification

verify.yml is the GitHub Actions workflow source. GitHub requires workflow permission to install it at .github/workflows/verify.yml. A copy here is inert until that installation. It runs on synthetic fixtures and has read-only repository permissions. The full clinical dataset is never used by CI.

Run the same stages locally with Python 3.12 or 3.14, Node 22.12+ and Docker. From a clean checkout run the commands in verify.yml. Set SIEVE_BROWSER_TEST=1 for Chromium coverage. The Docker test skips browser-only checks because the runtime image intentionally omits Chromium.

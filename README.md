# incidentReportingCapstone
Fall 2026 NGR Capstone
**FOR CAPSTONE INSTRUCTOR, SEE THE RELEASE NOTES SECTION FOR CODE MILESTONE UPDATES**

## Prerequisites

Before running the application, create the local environment file and install the dependencies.

Mac/Linux:

```bash
cp .env.example .env
./setup.sh
```

Windows:

```bat
copy .env.example .env
setup.bat
```

Update `.env` with the required database configuration and generate a strong session secret before starting the application:

```bash
openssl rand -hex 32
```

Add the generated value to `.env`:

```dotenv
DATABASE_URL=your_database_connection_string
SESSION_SECRET=your_generated_secret
```

On Windows PowerShell, if OpenSSL is unavailable, generate one with:

```powershell
$bytes = New-Object byte[] 32
[Security.Cryptography.RandomNumberGenerator]::Fill($bytes)
[Convert]::ToHexString($bytes).ToLower()
```

Never commit `.env`; it contains database credentials and the session-signing secret.

## FastAPI-only testing

Use the regular `start` script when testing the FastAPI application without Kafka messaging.

Mac/Linux:

```bash
./start.sh
```

Windows:

```bat
start.bat
```

## Kafka messaging testing

Use the Docker startup script when Kafka messaging is required. Make sure Docker is running and the root `.env` file has been configured.

Mac/Linux:

```bash
./docker-start.sh
```

Windows:

```bat
docker-start.bat
```

The Docker startup script runs FastAPI and Kafka together, creates the `incident-events` topic if needed, and displays container logs.

To stop the Docker containers:

Mac/Linux:

```bash
./docker-stop.sh
```

Windows:

```bat
docker-stop.bat
```

The stop scripts remove the containers without deleting the persistent Kafka volume.
main is master branch, raise PR's here intermittently. 
Create feature/ branches off of develop and raise PR's to merge feature/ branches to develop, not main.

## Backend endpoint tests

The backend test suite uses FastAPI's `TestClient` for authentication, incident,
and assignment endpoint coverage. It does not start Kafka or require Docker.

Run the tests from the project root:

```bat
.venv\Scripts\activate.bat
python -m pytest
```

Run one test file or one test while developing:

```bat
python -m pytest backend\tests\test_authentication_endpoints.py
python -m pytest backend\tests\test_incident_endpoints.py
python -m pytest backend\tests\test_incident_endpoints.py::test_assignment_conflict_returns_clear_message
```

Mac/Linux:

```bash
python -m pytest backend/tests/test_authentication_endpoints.py
python -m pytest backend/tests/test_incident_endpoints.py
python -m pytest backend/tests/test_incident_endpoints.py::test_assignment_conflict_returns_clear_message
```

## Local coverage report

Install the dependencies first so `pytest-cov` is available:

Mac/Linux:

```bash
./setup.sh
source .venv/bin/activate
```

Windows:

```bat
setup.bat
.venv\Scripts\activate.bat
```

Run the full test suite with terminal, XML, and HTML coverage reports:

Mac/Linux:

```bash
python -m pytest --cov=backend --cov-report=term-missing --cov-report=xml:coverage.xml --cov-report=html:htmlcov
```

Windows:

```bat
python -m pytest --cov=backend --cov-report=term-missing --cov-report=xml:coverage.xml --cov-report=html:htmlcov
```

Open `htmlcov/index.html` in a browser to view the file-by-file report. The generated
`coverage.xml`, `.coverage`, and `htmlcov/` files are ignored by Git.

## Release Notes (10-25-2026)
To run the app, you must follow the instructions in this README.

This application is designed to streamline disaster recovery efforts. Its main use case is for natural disaster scenarios, where multiple organizations in the relief effort are to be coordinated appropriately to tend to the needs of people (Reporters).

The features that are currently working are up to Milestone 3 as describe in the Project Plan (minimum UIs and base level functionality for each role).
Account creation by both the Admin user role and self creation for reporters is implemented. Incident related logic is not yet implemented, all data is dummy data used to see how UIs would look once real data is being used.

Please use the **main** branch to view the working version of the project up until this point.

## Release Notes (11-10-2026)
As of this point, the real time updates and kafka messaging has been setup and is working. 
This means that the ./start.sh script is now obsolete and the application must be run with the docker-start script.
Setup steps are the same sitll, but you now must install and sign into Docker Desktop to run the application.

The features that are currently working are up to Milestone 4 in the project plan (kafka messaging, real time updates).

Please use the **main** branch to view the working version of the project up until this point

## Release Notes (11-25-2026)
As of this point, all CORE features of the app are implemented. Anything else that would be added is just for quality of life and optional. The focus will primarliy be shifted to the documentation portion of the capstone, and prepping for the poster presentation.

The app is deployed on Azure, but will be shut off until demo day to prevent unneeded charges on compute. Please use the setup steps described in the 11-10 release notes to local test.

Please use the **main** branch to view the working version of the project up until this point.

## Release Notes (12-5-2026)
No updates to functionality, everything is the same as the release notes for 11-25-2026.

Please use the **main** branch to view the working version of the project up until this point.

## Release Notes (12-18-2026)
No updates to functionality, everything is the same as the release notes for 11-25-2026. We did however add the documentation using Doxygen for the backend and JSDoc for the frontend. This can be accessed through the **Deployments** tab on the landing page for the repo. From there look for the latest deployment link. Alternatively, you can try this link as well https://guzman2468.github.io/incidentReportingCapstone/

Please use the **main** branch to view the final state of the project.